import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Purchase(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "purchases"
    __table_args__ = (
        Index("idx_purchases_supplier_date", "supplier_id", "purchase_date"),
        Index("idx_purchases_status", "status"),
        CheckConstraint("status IN ('DRAFT', 'POSTED', 'CANCELLED')", name="ck_purchases_status"),
        CheckConstraint("subtotal >= 0", name="ck_purchases_subtotal_non_neg"),
        CheckConstraint("discount_amount >= 0", name="ck_purchases_discount_non_neg"),
        CheckConstraint("tax_rate >= 0", name="ck_purchases_tax_rate_non_neg"),
        CheckConstraint("tax_amount >= 0", name="ck_purchases_tax_amount_non_neg"),
        CheckConstraint("total_amount >= 0", name="ck_purchases_total_non_neg"),
    )

    reference_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="DRAFT")
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    posted_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    items: Mapped[list["PurchaseItem"]] = relationship(
        back_populates="purchase",
        cascade="all, delete-orphan",
    )


class PurchaseItem(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "purchase_items"
    __table_args__ = (
        Index("idx_purchase_items_purchase_id", "purchase_id"),
        Index("idx_purchase_items_product_id", "product_id"),
        CheckConstraint("quantity > 0", name="ck_purchase_items_qty_pos"),
        CheckConstraint("unit_cost >= 0", name="ck_purchase_items_unit_cost_non_neg"),
        CheckConstraint("discount_percent >= 0 AND discount_percent <= 100", name="ck_purchase_items_disc_range"),
        CheckConstraint("line_total >= 0", name="ck_purchase_items_line_total_non_neg"),
    )

    purchase_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("purchases.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    line_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    purchase: Mapped[Purchase] = relationship(back_populates="items")


class Sale(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sales"
    __table_args__ = (
        Index("idx_sales_customer_date", "customer_id", "sale_date"),
        Index("idx_sales_status", "status"),
        CheckConstraint("status IN ('DRAFT', 'POSTED', 'CANCELLED')", name="ck_sales_status"),
        CheckConstraint("subtotal >= 0", name="ck_sales_subtotal_non_neg"),
        CheckConstraint("discount_amount >= 0", name="ck_sales_discount_non_neg"),
        CheckConstraint("tax_rate >= 0", name="ck_sales_tax_rate_non_neg"),
        CheckConstraint("tax_amount >= 0", name="ck_sales_tax_amount_non_neg"),
        CheckConstraint("total_amount >= 0", name="ck_sales_total_non_neg"),
    )

    reference_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="DRAFT")
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    posted_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
    )
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale",
        cascade="all, delete-orphan",
    )


class SaleItem(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "sales_items"
    __table_args__ = (
        Index("idx_sales_items_sale_id", "sale_id"),
        Index("idx_sales_items_product_id", "product_id"),
        CheckConstraint("quantity > 0", name="ck_sales_items_qty_pos"),
        CheckConstraint("unit_price >= 0", name="ck_sales_items_unit_price_non_neg"),
        CheckConstraint("discount_percent >= 0 AND discount_percent <= 100", name="ck_sales_items_disc_range"),
        CheckConstraint("line_total >= 0", name="ck_sales_items_line_total_non_neg"),
    )

    sale_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sales.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, server_default="0")
    unit_cost_at_sale: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    line_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    sale: Mapped[Sale] = relationship(back_populates="items")
