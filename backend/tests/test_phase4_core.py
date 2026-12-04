import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.auth import REFRESH_COOKIE_NAME, reset_login_rate_limiter
from app.core.config import Settings
from app.models.inventory import AuditLog, InventoryBalance
from app.seeds.bootstrap import seed_roles_and_admin


@pytest.fixture(autouse=True)
def _clear_rate_limiter() -> None:
    reset_login_rate_limiter()


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_auth_login_refresh_profile_and_logout(client: TestClient, db_session: Session) -> None:
    seed_roles_and_admin(db_session)

    # Wrong password rejected
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstock.app", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    # Valid login sets refresh cookie and returns access token
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstock.app", "password": "Admin@12345"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"] == "ADMIN"
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    # /auth/me works
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "admin@smartstock.app"

    # /auth/refresh rotates token using cookie, rejects old refresh token, and keeps other sessions alive
    old_refresh_cookie = client.cookies.get(REFRESH_COOKIE_NAME)
    assert old_refresh_cookie
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]
    # Existing access token from another tab/device still works after refresh
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    headers = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}

    # Reusing the previous refresh token is rejected
    stale_refresh = client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: old_refresh_cookie},
    )
    assert stale_refresh.status_code == 401

    # Update profile name & password
    upd = client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={
            "full_name": "Umesh Admin",
            "current_password": "Admin@12345",
            "new_password": "NewPassword@2026",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Umesh Admin"

    # Logout works even without a valid Bearer token (e.g. expired access token) and revokes refresh token
    pre_logout_cookie = client.cookies.get(REFRESH_COOKIE_NAME)
    assert pre_logout_cookie
    out = client.post("/api/v1/auth/logout")
    assert out.status_code == 204
    assert (
        client.post(
            "/api/v1/auth/refresh",
            cookies={REFRESH_COOKIE_NAME: pre_logout_cookie},
        ).status_code
        == 401
    )

    # Re-login with new password; calling logout with the revoked pre-logout token must NOT kill the new session
    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstock.app", "password": "NewPassword@2026"},
    )
    assert relogin.status_code == 200
    fresh_headers = {"Authorization": f"Bearer {relogin.json()['access_token']}"}
    client.post("/api/v1/auth/logout", headers=headers, cookies={REFRESH_COOKIE_NAME: pre_logout_cookie})
    assert client.get("/api/v1/auth/me", headers=fresh_headers).status_code == 200

    # Audit logs recorded
    audit_count = db_session.scalar(select(func.count(AuditLog.id))) or 0
    assert audit_count >= 3


def test_security_hardening_secret_rate_limit_and_ip(
    client: TestClient, db_session: Session
) -> None:
    seed_roles_and_admin(db_session)

    # Production refuses default fallback secret key
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(app_env="production")

    # Spoofed X-Forwarded-For is ignored when trust_proxy_headers is False
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstock.app", "password": "wrong-password"},
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert bad.status_code == 401
    last_audit = db_session.scalar(
        select(AuditLog).where(AuditLog.action == "LOGIN_FAILED").order_by(AuditLog.created_at.desc())
    )
    assert last_audit is not None
    assert last_audit.ip_address != "203.0.113.99"

    # Repeated failed logins hit rate limit (429)
    for _ in range(9):
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@smartstock.app", "password": "wrong-password"},
        )
        assert r.status_code == 401
    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@smartstock.app", "password": "wrong-password"},
    )
    assert limited.status_code == 429


def test_rbac_user_management_and_staff_restrictions(
    client: TestClient, db_session: Session
) -> None:
    seed_roles_and_admin(db_session)
    admin_headers = _login(client, "admin@smartstock.app", "Admin@12345")

    # Admin creates a Staff user
    created = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "full_name": "Store Clerk",
            "email": "staff@smartstock.app",
            "password": "StaffUser@123",
            "role": "STAFF",
        },
    )
    assert created.status_code == 201
    staff_id = created.json()["id"]

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "full_name": "Duplicate",
            "email": "STAFF@smartstock.app",
            "password": "StaffUser@123",
            "role": "STAFF",
        },
    )
    assert dup.status_code == 409

    # Staff logs in and is blocked from admin-only endpoints
    staff_headers = _login(client, "staff@smartstock.app", "StaffUser@123")
    assert client.get("/api/v1/users", headers=staff_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/categories", headers=staff_headers, json={"name": "Forbidden Cat"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/suppliers", headers=staff_headers, json={"name": "Forbidden Supplier"}
        ).status_code
        == 403
    )

    # Staff IS allowed to create a customer and read catalog
    cust = client.post(
        "/api/v1/customers", headers=staff_headers, json={"name": "Walk-in Buyer"}
    )
    assert cust.status_code == 201
    assert client.get("/api/v1/products", headers=staff_headers).status_code == 200

    # Admin deactivates staff user -> staff can no longer access API
    deact = client.patch(
        f"/api/v1/users/{staff_id}", headers=admin_headers, json={"is_active": False}
    )
    assert deact.status_code == 200
    assert client.get("/api/v1/auth/me", headers=staff_headers).status_code == 401


def test_categories_products_unique_sku_and_inventory_balance(
    client: TestClient, db_session: Session
) -> None:
    seed_roles_and_admin(db_session)
    admin_headers = _login(client, "admin@smartstock.app", "Admin@12345")

    # Create category
    cat_resp = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Peripherals", "description": "Keyboards and mice"},
    )
    assert cat_resp.status_code == 201
    cat_id = cat_resp.json()["id"]

    # Duplicate category rejected
    assert (
        client.post(
            "/api/v1/categories", headers=admin_headers, json={"name": "peripherals"}
        ).status_code
        == 409
    )

    # Create product
    prod_resp = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={
            "category_id": cat_id,
            "name": "Mechanical Keyboard",
            "sku": "kb-pro-01",
            "barcode": "8901234567890",
            "unit_of_measure": "pcs",
            "purchase_price": "45.00",
            "selling_price": "79.99",
            "reorder_level": "10",
        },
    )
    assert prod_resp.status_code == 201
    prod = prod_resp.json()
    assert prod["sku"] == "KB-PRO-01"
    assert prod["stock_status"] == "OUT_OF_STOCK"

    # InventoryBalance auto-created
    bal = db_session.get(InventoryBalance, prod["id"])
    assert bal is not None
    assert bal.quantity_on_hand == 0

    # Case-insensitive duplicate SKU rejected
    dup_sku = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={
            "category_id": cat_id,
            "name": "Another Keyboard",
            "sku": "KB-PRO-01",
            "purchase_price": "40.00",
            "selling_price": "70.00",
        },
    )
    assert dup_sku.status_code == 409

    # Update, clear optional barcode, & deactivate product
    patched = client.patch(
        f"/api/v1/products/{prod['id']}",
        headers=admin_headers,
        json={"selling_price": "84.99", "barcode": None, "is_active": False},
    )
    assert patched.status_code == 200
    assert patched.json()["is_active"] is False
    assert patched.json()["selling_price"] == "84.99"
    assert patched.json()["barcode"] is None


def test_suppliers_and_customers_crud_with_details(
    client: TestClient, db_session: Session
) -> None:
    seed_roles_and_admin(db_session)
    admin_headers = _login(client, "admin@smartstock.app", "Admin@12345")

    sup = client.post(
        "/api/v1/suppliers",
        headers=admin_headers,
        json={
            "name": "Apex Electronics Wholesale",
            "contact_person": "Ravi Kumar",
            "phone": "+1-555-0101",
            "email": "orders@apex.example",
            "gstin": "27AABCU9603R1ZM",
        },
    )
    assert sup.status_code == 201
    sup_id = sup.json()["id"]

    sup_detail = client.get(f"/api/v1/suppliers/{sup_id}", headers=admin_headers)
    assert sup_detail.status_code == 200
    assert sup_detail.json()["total_purchases_count"] == 0

    cust = client.post(
        "/api/v1/customers",
        headers=admin_headers,
        json={
            "name": "Metro Office Solutions",
            "phone": "+1-555-0202",
            "email": "ap@metro.example",
            "billing_address": "100 Market St",
        },
    )
    assert cust.status_code == 201
    cust_id = cust.json()["id"]

    cust_detail = client.get(f"/api/v1/customers/{cust_id}", headers=admin_headers)
    assert cust_detail.status_code == 200
    assert cust_detail.json()["total_sales_count"] == 0
