from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import Category, InventoryBalance, Product
from app.seeds.bootstrap import seed_roles_and_admin

EXPECTED_TABLES = {
    "roles",
    "users",
    "categories",
    "products",
    "suppliers",
    "customers",
    "purchases",
    "purchase_items",
    "sales",
    "sales_items",
    "inventory_balances",
    "stock_movements",
    "stock_adjustments",
    "audit_logs",
}


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"


def test_all_14_tables_exist(db_session: Session) -> None:
    inspector = inspect(db_session.get_bind())
    actual_tables = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(actual_tables)


def test_case_insensitive_unique_sku_enforced(db_session: Session) -> None:
    cat = Category(name="Electronics")
    db_session.add(cat)
    db_session.flush()

    p1 = Product(category_id=cat.id, name="Mouse A", sku="SKU-100")
    p2 = Product(category_id=cat.id, name="Mouse B", sku="sku-100")
    db_session.add(p1)
    db_session.flush()

    db_session.add(p2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_negative_stock_blocked_by_check_constraint(db_session: Session) -> None:
    cat = Category(name="Hardware")
    db_session.add(cat)
    db_session.flush()

    prod = Product(category_id=cat.id, name="Cable", sku="SKU-200")
    db_session.add(prod)
    db_session.flush()

    bal = InventoryBalance(
        product_id=prod.id,
        quantity_on_hand=Decimal("-1.000"),
        weighted_avg_cost=Decimal("10.0000"),
        inventory_value=Decimal("0.00"),
    )
    db_session.add(bal)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_security_hashing_and_jwt_tokens() -> None:
    hashed = hash_password("StrongPass@2026")
    assert hashed != "StrongPass@2026"
    assert verify_password("StrongPass@2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False

    access = create_access_token(user_id="user-123", role="ADMIN")
    decoded = decode_token(access)
    assert decoded["sub"] == "user-123"
    assert decoded["role"] == "ADMIN"
    assert decoded["type"] == "access"

    refresh = create_refresh_token(user_id="user-123")
    decoded_refresh = decode_token(refresh)
    assert decoded_refresh["sub"] == "user-123"
    assert decoded_refresh["type"] == "refresh"


def test_bootstrap_seeder_is_idempotent(db_session: Session) -> None:
    seed_roles_and_admin(db_session)
    seed_roles_and_admin(db_session)
