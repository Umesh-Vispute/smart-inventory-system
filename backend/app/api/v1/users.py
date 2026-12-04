import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.v1.auth import _to_user_read
from app.core.database import get_db
from app.core.deps import require_roles
from app.core.security import hash_password
from app.models.identity import Role, User
from app.schemas.auth import UserCreateRequest, UserRead, UserUpdateRequest
from app.services.audit import record_audit

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserRead])
def list_users(
    _admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> list[UserRead]:
    users = db.scalars(
        select(User).options(joinedload(User.role)).order_by(User.created_at.desc())
    ).all()
    return [_to_user_read(u) for u in users]


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> UserRead:
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    role = db.scalar(select(Role).where(Role.name == payload.role))
    if role is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")

    user = User(
        role_id=role.id,
        full_name=payload.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit(
        db,
        actor_id=admin.id,
        action="USER_CREATED",
        entity_type="USER",
        entity_id=user.id,
        metadata={"email": user.email, "role": role.name},
        request=request,
    )
    db.commit()
    db.refresh(user)
    user.role = role
    return _to_user_read(user)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> UserRead:
    user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.id == admin.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account",
        )

    changes: dict[str, object] = {}
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changes["full_name"] = user.full_name
    if payload.role is not None:
        role = db.scalar(select(Role).where(Role.name == payload.role))
        if role is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
        user.role_id = role.id
        user.role = role
        changes["role"] = role.name
    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not user.is_active:
            user.token_version += 1
        changes["is_active"] = user.is_active
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
        user.token_version += 1
        changes["password_reset"] = True

    if changes:
        record_audit(
            db,
            actor_id=admin.id,
            action="USER_UPDATED",
            entity_type="USER",
            entity_id=user.id,
            metadata=changes,
            request=request,
        )
        db.commit()
        db.refresh(user)

    return _to_user_read(user)
