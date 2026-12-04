import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Product


class InventoryBalance(Base):
    __tablename__ = "inventory_balances"
    __table_args__ = (
        Index("idx_inv_bal_qty", "quantity_on_hand"),
        CheckConstraint("quantity_on_hand >= 0", name="ck_inv_bal_qty_non_neg"),
        CheckConstraint("weighted_avg_cost >= 0", name="ck_inv_bal_wac_non_neg"),
        CheckConstraint("inventory_value >= 0", name="ck_inv_bal_val_non_neg"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    quantity_on_hand: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, server_default="0")
    weighted_avg_cost: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False, server_default="0")
    inventory_value: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    product: Mapped["Product"] = relationship(back_populates="inventory_balance")


class StockMovement(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        Index("idx_sm_product_created", "product_id", "created_at"),
        Index("idx_sm_ref", "reference_type", "reference_id"),
        Index("idx_sm_created", "created_at"),
        CheckConstraint("quantity_change <> 0", name="ck_sm_qty_nonzero"),
        CheckConstraint("balance_after >= 0", name="ck_sm_balance_non_neg"),
        CheckConstraint(
            "movement_type IN ('PURCHASE_IN', 'SALE_OUT', 'ADJ_IN', 'ADJ_OUT', 'OPENING', 'REVERSAL')",
            name="ck_sm_movement_type",
        ),
        CheckConstraint(
            "reference_type IN ('PURCHASE', 'SALE', 'ADJUSTMENT')",
            name="ck_sm_reference_type",
        ),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    movement_type: Mapped[str] = mapped_column(String(24), nullable=False)
    reference_type: Mapped[str] = mapped_column(String(24), nullable=False)
    reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    reference_no: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity_change: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    wac_after: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class StockAdjustment(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "stock_adjustments"
    __table_args__ = (
        Index("idx_adj_product_created", "product_id", "created_at"),
        CheckConstraint("quantity > 0", name="ck_adj_qty_pos"),
        CheckConstraint(
            "adjustment_type IN ('OPENING', 'INCREASE', 'DECREASE')",
            name="ck_adj_type",
        ),
    )

    reference_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    adjustment_type: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class AuditLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_created", "created_at"),
        Index("idx_audit_entity", "entity_type", "entity_id"),
        Index("idx_audit_actor", "actor_id"),
    )

    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
