import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.identity import User
from app.models.parties import Customer
from app.models.transactions import Sale
from app.schemas.common import PaginatedResponse
from app.schemas.master import (
    CustomerCreate,
    CustomerDetailRead,
    CustomerRead,
    CustomerUpdate,
    PartyTransactionSummary,
)
from app.services.audit import record_audit

router = APIRouter(prefix="/customers", tags=["Customers"])


def _to_customer_read(c: Customer) -> CustomerRead:
    return CustomerRead(
        id=c.id,
        name=c.name,
        phone=c.phone,
        email=c.email,
        billing_address=c.billing_address,
        gstin=c.gstin,
        is_active=c.is_active,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


@router.get("", response_model=PaginatedResponse[CustomerRead])
def list_customers(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CustomerRead]:
    filters = []
    if is_active is not None:
        filters.append(Customer.is_active == is_active)
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Customer.name.ilike(term),
                Customer.phone.ilike(term),
                Customer.email.ilike(term),
                Customer.gstin.ilike(term),
            )
        )

    total = db.scalar(select(func.count(Customer.id)).where(*filters)) or 0
    items = db.scalars(
        select(Customer)
        .where(*filters)
        .order_by(Customer.name.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return PaginatedResponse[CustomerRead](
        items=[_to_customer_read(c) for c in items],
        total=int(total),
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "STAFF")),
    db: Session = Depends(get_db),
) -> CustomerRead:
    customer = Customer(
        name=payload.name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        email=payload.email.strip().lower() if payload.email else None,
        billing_address=payload.billing_address.strip() if payload.billing_address else None,
        gstin=payload.gstin.strip().upper() if payload.gstin else None,
        is_active=True,
    )
    db.add(customer)
    db.flush()

    record_audit(
        db,
        actor_id=current_user.id,
        action="CUSTOMER_CREATED",
        entity_type="CUSTOMER",
        entity_id=customer.id,
        metadata={"name": customer.name},
        request=request,
    )
    db.commit()
    db.refresh(customer)
    return _to_customer_read(customer)


@router.get("/{customer_id}", response_model=CustomerDetailRead)
def get_customer(
    customer_id: uuid.UUID,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerDetailRead:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    agg = db.execute(
        select(
            func.count(Sale.id),
            func.coalesce(func.sum(Sale.total_amount), Decimal("0.00")),
        ).where(Sale.customer_id == customer.id, Sale.status == "POSTED")
    ).one()

    recent = db.scalars(
        select(Sale)
        .where(Sale.customer_id == customer.id)
        .order_by(Sale.sale_date.desc(), Sale.created_at.desc())
        .limit(10)
    ).all()

    base = _to_customer_read(customer)
    return CustomerDetailRead(
        **base.model_dump(),
        total_sales_count=int(agg[0]),
        total_revenue=agg[1],
        recent_sales=[
            PartyTransactionSummary(
                id=s.id,
                reference_no=s.reference_no,
                txn_date=s.sale_date,
                status=s.status,
                total_amount=s.total_amount,
            )
            for s in recent
        ],
    )


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> CustomerRead:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    changes: dict[str, object] = {}
    if payload.name is not None:
        customer.name = payload.name.strip()
        changes["name"] = customer.name
    if "phone" in payload.model_fields_set:
        customer.phone = (payload.phone.strip() or None) if payload.phone else None
        changes["phone"] = customer.phone
    if "email" in payload.model_fields_set:
        customer.email = payload.email.strip().lower() if payload.email else None
        changes["email"] = customer.email
    if "billing_address" in payload.model_fields_set:
        customer.billing_address = (
            (payload.billing_address.strip() or None) if payload.billing_address else None
        )
        changes["billing_address"] = customer.billing_address
    if "gstin" in payload.model_fields_set:
        customer.gstin = (payload.gstin.strip().upper() or None) if payload.gstin else None
        changes["gstin"] = customer.gstin
    if payload.is_active is not None:
        customer.is_active = payload.is_active
        changes["is_active"] = customer.is_active

    if changes:
        record_audit(
            db,
            actor_id=admin.id,
            action="CUSTOMER_UPDATED",
            entity_type="CUSTOMER",
            entity_id=customer.id,
            metadata=changes,
            request=request,
        )
        db.commit()
        db.refresh(customer)

    return _to_customer_read(customer)
