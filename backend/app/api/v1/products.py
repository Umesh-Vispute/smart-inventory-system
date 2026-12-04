import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.catalog import Category, Product
from app.models.identity import User
from app.models.inventory import InventoryBalance
from app.schemas.common import PaginatedResponse
from app.schemas.master import ProductCreate, ProductRead, ProductUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/products", tags=["Products"])


def _compute_stock_status(qty: Decimal, reorder_level: Decimal) -> str:
    if qty <= 0:
        return "OUT_OF_STOCK"
    if qty <= reorder_level:
        return "LOW_STOCK"
    return "IN_STOCK"


def _to_product_read(product: Product) -> ProductRead:
    bal = product.inventory_balance
    qty = bal.quantity_on_hand if bal else Decimal("0.000")
    wac = bal.weighted_avg_cost if bal else Decimal("0.0000")
    val = bal.inventory_value if bal else Decimal("0.00")
    return ProductRead(
        id=product.id,
        category_id=product.category_id,
        category_name=product.category.name if product.category else "",
        name=product.name,
        sku=product.sku,
        barcode=product.barcode,
        unit_of_measure=product.unit_of_measure,
        purchase_price=product.purchase_price,
        selling_price=product.selling_price,
        reorder_level=product.reorder_level,
        description=product.description,
        is_active=product.is_active,
        quantity_on_hand=qty,
        weighted_avg_cost=wac,
        inventory_value=val,
        stock_status=_compute_stock_status(qty, product.reorder_level),
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


@router.get("", response_model=PaginatedResponse[ProductRead])
def list_products(
    search: str | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductRead]:
    filters = []
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if is_active is not None:
        filters.append(Product.is_active == is_active)
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Product.name.ilike(term),
                Product.sku.ilike(term),
                Product.barcode.ilike(term),
            )
        )

    total = db.scalar(select(func.count(Product.id)).where(*filters)) or 0
    products = db.scalars(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory_balance))
        .where(*filters)
        .order_by(Product.name.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PaginatedResponse[ProductRead](
        items=[_to_product_read(p) for p in products],
        total=int(total),
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> ProductRead:
    category = db.get(Category, payload.category_id)
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    normalized_sku = payload.sku.strip().upper()
    dup_sku = db.scalar(select(Product).where(func.lower(Product.sku) == normalized_sku.lower()))
    if dup_sku is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"SKU '{normalized_sku}' already exists",
        )

    barcode = payload.barcode.strip() if payload.barcode and payload.barcode.strip() else None
    if barcode:
        dup_barcode = db.scalar(select(Product).where(Product.barcode == barcode))
        if dup_barcode is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Barcode '{barcode}' already exists",
            )

    product = Product(
        category_id=category.id,
        name=payload.name.strip(),
        sku=normalized_sku,
        barcode=barcode,
        unit_of_measure=payload.unit_of_measure.strip().upper(),
        purchase_price=payload.purchase_price,
        selling_price=payload.selling_price,
        reorder_level=payload.reorder_level,
        description=payload.description.strip() if payload.description else None,
        is_active=True,
    )
    db.add(product)
    db.flush()

    balance = InventoryBalance(
        product_id=product.id,
        quantity_on_hand=Decimal("0.000"),
        weighted_avg_cost=Decimal("0.0000"),
        inventory_value=Decimal("0.00"),
    )
    db.add(balance)

    record_audit(
        db,
        actor_id=admin.id,
        action="PRODUCT_CREATED",
        entity_type="PRODUCT",
        entity_id=product.id,
        metadata={"sku": product.sku, "name": product.name},
        request=request,
    )
    db.commit()

    created = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory_balance))
        .where(Product.id == product.id)
    )
    assert created is not None
    return _to_product_read(created)


@router.get("/{product_id}", response_model=ProductRead)
def get_product(
    product_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductRead:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory_balance))
        .where(Product.id == product_id)
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return _to_product_read(product)


@router.patch("/{product_id}", response_model=ProductRead)
def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> ProductRead:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory_balance))
        .where(Product.id == product_id)
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    changes: dict[str, object] = {}
    if payload.category_id is not None:
        category = db.get(Category, payload.category_id)
        if category is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        product.category_id = category.id
        product.category = category
        changes["category_id"] = str(category.id)

    if payload.sku is not None:
        new_sku = payload.sku.strip().upper()
        dup = db.scalar(
            select(Product).where(func.lower(Product.sku) == new_sku.lower(), Product.id != product.id)
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"SKU '{new_sku}' already exists",
            )
        product.sku = new_sku
        changes["sku"] = new_sku

    if "barcode" in payload.model_fields_set:
        new_barcode = (payload.barcode.strip() or None) if payload.barcode else None
        if new_barcode:
            dup_b = db.scalar(
                select(Product).where(Product.barcode == new_barcode, Product.id != product.id)
            )
            if dup_b is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Barcode '{new_barcode}' already exists",
                )
        product.barcode = new_barcode
        changes["barcode"] = new_barcode

    if payload.name is not None:
        product.name = payload.name.strip()
        changes["name"] = product.name
    if payload.unit_of_measure is not None:
        product.unit_of_measure = payload.unit_of_measure.strip().upper()
        changes["unit_of_measure"] = product.unit_of_measure
    if payload.purchase_price is not None:
        product.purchase_price = payload.purchase_price
        changes["purchase_price"] = str(payload.purchase_price)
    if payload.selling_price is not None:
        product.selling_price = payload.selling_price
        changes["selling_price"] = str(payload.selling_price)
    if payload.reorder_level is not None:
        product.reorder_level = payload.reorder_level
        changes["reorder_level"] = str(payload.reorder_level)
    if "description" in payload.model_fields_set:
        product.description = (payload.description.strip() or None) if payload.description else None
        changes["description"] = product.description
    if payload.is_active is not None:
        product.is_active = payload.is_active
        changes["is_active"] = product.is_active

    if changes:
        record_audit(
            db,
            actor_id=admin.id,
            action="PRODUCT_UPDATED",
            entity_type="PRODUCT",
            entity_id=product.id,
            metadata=changes,
            request=request,
        )
        db.commit()
        db.refresh(product)

    return _to_product_read(product)
