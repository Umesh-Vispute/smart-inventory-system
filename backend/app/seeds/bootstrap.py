"""Idempotent bootstrap seeder for default roles and initial admin account."""

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.identity import Role, User

DEFAULT_ROLES = [
    ("ADMIN", "Full system administration, master data, stock adjustments, and audit logs."),
    ("STAFF", "Day-to-day purchases, sales, and inventory viewing."),
]


def seed_roles_and_admin(db: Session) -> None:
    roles_by_name: dict[str, Role] = {}
    for role_name, description in DEFAULT_ROLES:
        role = db.scalar(select(Role).where(Role.name == role_name))
        if role is None:
            role = Role(name=role_name, description=description)
            db.add(role)
            db.flush()
        roles_by_name[role_name] = role

    admin_email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "admin@smartstock.local").strip().lower()
    admin_password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "Admin@12345")
    admin_name = os.getenv("BOOTSTRAP_ADMIN_NAME", "System Administrator")

    existing_admin = db.scalar(select(User).where(User.email == admin_email))
    if existing_admin is None:
        db.add(
            User(
                role_id=roles_by_name["ADMIN"].id,
                full_name=admin_name,
                email=admin_email,
                password_hash=hash_password(admin_password),
                is_active=True,
            )
        )
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_roles_and_admin(session)
    print("Bootstrap roles and initial admin seeded successfully.")
