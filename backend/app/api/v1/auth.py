import time
import uuid
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import bearer_scheme, get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.identity import RevokedRefreshToken, User
from app.schemas.auth import LoginRequest, ProfileUpdateRequest, TokenResponse, UserRead
from app.services.audit import get_client_ip, record_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "smartstock_refresh_token"
LOGIN_RATE_LIMIT_MAX_ATTEMPTS = 10
LOGIN_IP_RATE_LIMIT_MAX_ATTEMPTS = 25
LOGIN_RATE_LIMIT_WINDOW_SECONDS = 300
LOGIN_RATE_LIMIT_MAX_KEYS = 2000

_failed_login_attempts: dict[str, list[float]] = {}


def reset_login_rate_limiter() -> None:
    _failed_login_attempts.clear()


def _prune_expired_rate_limits(now: float) -> None:
    cutoff = now - LOGIN_RATE_LIMIT_WINDOW_SECONDS
    expired = [k for k, ts_list in _failed_login_attempts.items() if not ts_list or ts_list[-1] <= cutoff]
    for k in expired:
        _failed_login_attempts.pop(k, None)


def _check_rate_bucket(key: str, max_attempts: int) -> None:
    now = time.monotonic()
    cutoff = now - LOGIN_RATE_LIMIT_WINDOW_SECONDS
    attempts = _failed_login_attempts.get(key)
    if not attempts:
        return
    recent = [ts for ts in attempts if ts > cutoff]
    if not recent:
        _failed_login_attempts.pop(key, None)
        return
    _failed_login_attempts[key] = recent
    if len(recent) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Please try again in a few minutes.",
        )


def _record_rate_bucket(key: str) -> None:
    now = time.monotonic()
    if key not in _failed_login_attempts and len(_failed_login_attempts) >= LOGIN_RATE_LIMIT_MAX_KEYS:
        _prune_expired_rate_limits(now)
        if len(_failed_login_attempts) >= LOGIN_RATE_LIMIT_MAX_KEYS:
            # Never evict active sign-in blocks; fail closed until expired entries clear.
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed sign-in attempts. Please try again in a few minutes.",
            )
    cutoff = now - LOGIN_RATE_LIMIT_WINDOW_SECONDS
    recent = [ts for ts in _failed_login_attempts.get(key, []) if ts > cutoff]
    recent.append(now)
    _failed_login_attempts[key] = recent


def _decode_token_subject_allow_expired(raw_token: str) -> uuid.UUID | None:
    settings = get_settings()
    try:
        payload = jwt.decode(
            raw_token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False},
        )
        return uuid.UUID(str(payload.get("sub")))
    except (jwt.PyJWTError, ValueError):
        return None


def _to_user_read(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role.name,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=f"{settings.api_v1_prefix}/auth",
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    client_ip = get_client_ip(request) or "unknown"
    ip_key = f"ip:{client_ip}"
    account_key = f"acct:{client_ip}:{normalized_email}"
    _check_rate_bucket(ip_key, LOGIN_IP_RATE_LIMIT_MAX_ATTEMPTS)
    _check_rate_bucket(account_key, LOGIN_RATE_LIMIT_MAX_ATTEMPTS)

    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(func.lower(User.email) == normalized_email)
    )

    if user is None or not verify_password(payload.password, user.password_hash):
        _record_rate_bucket(ip_key)
        # Only track per-account buckets for existing users so nonexistent-email sprays cannot fill capacity.
        if user is not None:
            _record_rate_bucket(account_key)
        record_audit(
            db,
            actor_id=user.id if user else None,
            action="LOGIN_FAILED",
            entity_type="USER",
            entity_id=user.id if user else None,
            metadata={"email": normalized_email},
            request=request,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact your administrator.",
        )

    _failed_login_attempts.pop(account_key, None)
    user.last_login_at = datetime.now(timezone.utc)
    record_audit(
        db,
        actor_id=user.id,
        action="LOGIN_SUCCESS",
        entity_type="USER",
        entity_id=user.id,
        request=request,
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(str(user.id), user.role.name, user.token_version)
    refresh_token = create_refresh_token(str(user.id), user.token_version)
    _set_refresh_cookie(response, refresh_token)

    return TokenResponse(access_token=access_token, user=_to_user_read(user))


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> TokenResponse:
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )

    try:
        payload = decode_token(refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from exc

    jti = payload.get("jti")
    if payload.get("type") != "refresh" or not payload.get("sub") or not jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    # Lock the user row so concurrent logout or password reset cannot race with refresh validation.
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None or not user.is_active or payload.get("tv") != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked or account is inactive",
        )

    now_utc = datetime.now(timezone.utc)
    expires_at = datetime.fromtimestamp(float(payload.get("exp", time.time() + 60)), tz=timezone.utc)

    # Atomically consume the refresh token jti in PostgreSQL (persists across restarts and workers).
    inserted = db.execute(
        pg_insert(RevokedRefreshToken)
        .values(jti=str(jti), expires_at=expires_at)
        .on_conflict_do_nothing(index_elements=["jti"])
        .returning(RevokedRefreshToken.jti)
    ).scalar_one_or_none()
    if inserted is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has already been used",
        )
    db.execute(delete(RevokedRefreshToken).where(RevokedRefreshToken.expires_at <= now_utc))

    role_name = user.role.name
    token_version = user.token_version
    user_read = _to_user_read(user)
    db.commit()

    new_access = create_access_token(str(user_id), role_name, token_version)
    new_refresh = create_refresh_token(str(user_id), token_version)
    _set_refresh_cookie(response, new_refresh)
    return TokenResponse(access_token=new_access, user=user_read)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> None:
    settings = get_settings()

    # If a Bearer token is supplied, bind logout strictly to its subject so a stale tab
    # cannot accidentally revoke or delete the refresh cookie of a different account signed in elsewhere.
    expected_uid: uuid.UUID | None = None
    if credentials and credentials.credentials:
        expected_uid = _decode_token_subject_allow_expired(credentials.credentials)

    cookie_uid = _decode_token_subject_allow_expired(refresh_token) if refresh_token else None
    if expected_uid is None or cookie_uid is None or cookie_uid == expected_uid:
        response.delete_cookie(
            key=REFRESH_COOKIE_NAME,
            path=f"{settings.api_v1_prefix}/auth",
        )

    actor: User | None = None
    for raw_token in (credentials.credentials if credentials else None, refresh_token):
        if not raw_token:
            continue
        try:
            payload = decode_token(raw_token)
            uid = uuid.UUID(str(payload.get("sub")))
        except (jwt.PyJWTError, ValueError):
            continue
        if expected_uid is not None and uid != expected_uid:
            continue
        candidate = db.scalar(select(User).where(User.id == uid).with_for_update())
        if candidate is not None and payload.get("tv") == candidate.token_version:
            actor = candidate
            break

    if actor is not None:
        actor.token_version += 1
        record_audit(
            db,
            actor_id=actor.id,
            action="LOGOUT",
            entity_type="USER",
            entity_id=actor.id,
            request=request,
        )
        db.commit()


@router.get("/me", response_model=UserRead)
def get_me(current_user: User = Depends(get_current_user)) -> UserRead:
    return _to_user_read(current_user)


@router.patch("/me", response_model=UserRead)
def update_me(
    payload: ProfileUpdateRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    changed_fields: list[str] = []
    password_changed = False
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
        changed_fields.append("full_name")

    if payload.new_password is not None:
        if not payload.current_password or not verify_password(
            payload.current_password, current_user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        current_user.password_hash = hash_password(payload.new_password)
        current_user.token_version += 1
        password_changed = True
        changed_fields.append("password")

    if changed_fields:
        record_audit(
            db,
            actor_id=current_user.id,
            action="PROFILE_UPDATED",
            entity_type="USER",
            entity_id=current_user.id,
            metadata={"fields": changed_fields},
            request=request,
        )
        db.commit()
        db.refresh(current_user)
        if password_changed:
            _set_refresh_cookie(
                response, create_refresh_token(str(current_user.id), current_user.token_version)
            )

    return _to_user_read(current_user)
