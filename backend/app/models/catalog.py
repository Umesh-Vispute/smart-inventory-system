import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.inventory import InventoryBalance


class Category(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "categories"
    __table_args__ = (Index("uq_categories_name_lower", text("LOWER(name)"), unique=True),)

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("uq_products_sku_lower", text("LOWER(sku)"), unique=True),
        Index("uq_products_barcode_non_null", "barcode", unique=True, postgresql_where=text("barcode IS NOT NULL")),
        Index("idx_products_category_id", "category_id"),
        Index("idx_products_name", "name"),
        Index("idx_products_is_active", "is_active"),
        CheckConstraint("purchase_price >= 0", name="ck_products_purchase_price_non_neg"),
        CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_neg"),
        CheckConstraint("reorder_level >= 0", name="ck_products_reorder_level_non_neg"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    barcode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    unit_of_measure: Mapped[str] = mapped_column(String(24), nullable=False, server_default="PCS")
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    selling_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    reorder_level: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False, server_default="0")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    category: Mapped[Category] = relationship(back_populates="products")
    inventory_balance: Mapped["InventoryBalance | None"] = relationship(
        back_populates="product",
        uselist=False,
    )
