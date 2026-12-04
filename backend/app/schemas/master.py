import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


# --- Categories ---
class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    is_active: bool | None = None


class CategoryRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_active: bool
    product_count: int = 0
    created_at: datetime
    updated_at: datetime


# --- Products ---
class ProductCreate(BaseModel):
    category_id: uuid.UUID
    name: str = Field(min_length=2, max_length=180)
    sku: str = Field(min_length=2, max_length=64)
    barcode: str | None = Field(default=None, max_length=64)
    unit_of_measure: str = Field(default="PCS", min_length=1, max_length=24)
    purchase_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    reorder_level: Decimal = Field(default=Decimal("0.000"), ge=0)
    description: str | None = Field(default=None, max_length=2000)


class ProductUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=2, max_length=180)
    sku: str | None = Field(default=None, min_length=2, max_length=64)
    barcode: str | None = Field(default=None, max_length=64)
    unit_of_measure: str | None = Field(default=None, min_length=1, max_length=24)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    selling_price: Decimal | None = Field(default=None, ge=0)
    reorder_level: Decimal | None = Field(default=None, ge=0)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None


class ProductRead(BaseModel):
    id: uuid.UUID
    category_id: uuid.UUID
    category_name: str
    name: str
    sku: str
    barcode: str | None
    unit_of_measure: str
    purchase_price: Decimal
    selling_price: Decimal
    reorder_level: Decimal
    description: str | None
    is_active: bool
    quantity_on_hand: Decimal
    weighted_avg_cost: Decimal
    inventory_value: Decimal
    stock_status: str
    created_at: datetime
    updated_at: datetime


# --- Suppliers ---
class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    contact_person: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=1000)
    gstin: str | None = Field(default=None, max_length=20)


class SupplierUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    contact_person: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=1000)
    gstin: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class SupplierRead(BaseModel):
    id: uuid.UUID
    name: str
    contact_person: str | None
    phone: str | None
    email: str | None
    address: str | None
    gstin: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PartyTransactionSummary(BaseModel):
    id: uuid.UUID
    reference_no: str
    txn_date: date
    status: str
    total_amount: Decimal


class SupplierDetailRead(SupplierRead):
    total_purchases_count: int = 0
    total_spend: Decimal = Decimal("0.00")
    recent_purchases: list[PartyTransactionSummary] = []


# --- Customers ---
class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    billing_address: str | None = Field(default=None, max_length=1000)
    gstin: str | None = Field(default=None, max_length=20)


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    billing_address: str | None = Field(default=None, max_length=1000)
    gstin: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None


class CustomerRead(BaseModel):
    id: uuid.UUID
    name: str
    phone: str | None
    email: str | None
    billing_address: str | None
    gstin: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CustomerDetailRead(CustomerRead):
    total_sales_count: int = 0
    total_revenue: Decimal = Decimal("0.00")
    recent_sales: list[PartyTransactionSummary] = []
