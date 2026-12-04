import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.identity import User
from app.models.parties import Supplier
from app.models.transactions import Purchase
from app.schemas.common import PaginatedResponse
from app.schemas.master import (
    PartyTransactionSummary,
    SupplierCreate,
    SupplierDetailRead,
    SupplierRead,
    SupplierUpdate,
)
from app.services.audit import record_audit

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


def _to_supplier_read(s: Supplier) -> SupplierRead:
    return SupplierRead(
        id=s.id,
        name=s.name,
        contact_person=s.contact_person,
        phone=s.phone,
        email=s.email,
        address=s.address,
        gstin=s.gstin,
        is_active=s.is_active,
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


@router.get("", response_model=PaginatedResponse[SupplierRead])
def list_suppliers(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SupplierRead]:
    filters = []
    if is_active is not None:
        filters.append(Supplier.is_active == is_active)
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Supplier.name.ilike(term),
                Supplier.contact_person.ilike(term),
                Supplier.phone.ilike(term),
                Supplier.email.ilike(term),
                Supplier.gstin.ilike(term),
            )
        )

    total = db.scalar(select(func.count(Supplier.id)).where(*filters)) or 0
    items = db.scalars(
        select(Supplier)
        .where(*filters)
        .order_by(Supplier.name.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PaginatedResponse[SupplierRead](
        items=[_to_supplier_read(s) for s in items],
        total=int(total),
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=SupplierRead, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> SupplierRead:
    supplier = Supplier(
        name=payload.name.strip(),
        contact_person=payload.contact_person.strip() if payload.contact_person else None,
        phone=payload.phone.strip() if payload.phone else None,
        email=payload.email.strip().lower() if payload.email else None,
        address=payload.address.strip() if payload.address else None,
        gstin=payload.gstin.strip().upper() if payload.gstin else None,
        is_active=True,
    )
    db.add(supplier)
    db.flush()

    record_audit(
        db,
        actor_id=admin.id,
        action="SUPPLIER_CREATED",
        entity_type="SUPPLIER",
        entity_id=supplier.id,
        metadata={"name": supplier.name},
        request=request,
    )
    db.commit()
    db.refresh(supplier)
    return _to_supplier_read(supplier)


@router.get("/{supplier_id}", response_model=SupplierDetailRead)
def get_supplier(
    supplier_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupplierDetailRead:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")

    agg = db.execute(
        select(
            func.count(Purchase.id),
            func.coalesce(func.sum(Purchase.total_amount), Decimal("0.00")),
        ).where(Purchase.supplier_id == supplier.id, Purchase.status == "POSTED")
    ).one()

    recent = db.scalars(
        select(Purchase)
        .where(Purchase.supplier_id == supplier.id)
        .order_by(Purchase.purchase_date.desc(), Purchase.created_at.desc())
        .limit(10)
    ).all()

    base = _to_supplier_read(supplier)
    return SupplierDetailRead(
        **base.model_dump(),
        total_purchases_count=int(agg[0]),
        total_spend=agg[1],
        recent_purchases=[
            PartyTransactionSummary(
                id=p.id,
                reference_no=p.reference_no,
                txn_date=p.purchase_date,
                status=p.status,
                total_amount=p.total_amount,
            )
            for p in recent
        ],
    )


@router.patch("/{supplier_id}", response_model=SupplierRead)
def update_supplier(
    supplier_id: uuid.UUID,
    payload: SupplierUpdate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> SupplierRead:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")

    changes: dict[str, object] = {}
    if payload.name is not None:
        supplier.name = payload.name.strip()
        changes["name"] = supplier.name
    if "contact_person" in payload.model_fields_set:
        supplier.contact_person = (
            (payload.contact_person.strip() or None) if payload.contact_person else None
        )
        changes["contact_person"] = supplier.contact_person
    if "phone" in payload.model_fields_set:
        supplier.phone = (payload.phone.strip() or None) if payload.phone else None
        changes["phone"] = supplier.phone
    if "email" in payload.model_fields_set:
        supplier.email = payload.email.strip().lower() if payload.email else None
        changes["email"] = supplier.email
    if "address" in payload.model_fields_set:
        supplier.address = (payload.address.strip() or None) if payload.address else None
        changes["address"] = supplier.address
    if "gstin" in payload.model_fields_set:
        supplier.gstin = (payload.gstin.strip().upper() or None) if payload.gstin else None
        changes["gstin"] = supplier.gstin
    if payload.is_active is not None:
        supplier.is_active = payload.is_active
        changes["is_active"] = supplier.is_active

    if changes:
        record_audit(
            db,
            actor_id=admin.id,
            action="SUPPLIER_UPDATED",
            entity_type="SUPPLIER",
            entity_id=supplier.id,
            metadata=changes,
            request=request,
        )
        db.commit()
        db.refresh(supplier)

    return _to_supplier_read(supplier)
