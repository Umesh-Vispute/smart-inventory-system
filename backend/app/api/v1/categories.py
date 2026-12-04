import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.catalog import Category, Product
from app.models.identity import User
from app.schemas.master import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryRead])
def list_categories(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CategoryRead]:
    stmt = (
        select(Category, func.count(Product.id).label("product_count"))
        .outerjoin(Product, Product.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name.asc())
    )
    if is_active is not None:
        stmt = stmt.where(Category.is_active == is_active)
    if search:
        stmt = stmt.where(Category.name.ilike(f"%{search.strip()}%"))

    rows = db.execute(stmt).all()
    return [
        CategoryRead(
            id=cat.id,
            name=cat.name,
            description=cat.description,
            is_active=cat.is_active,
            product_count=int(count),
            created_at=cat.created_at,
            updated_at=cat.updated_at,
        )
        for cat, count in rows
    ]


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> CategoryRead:
    name = payload.name.strip()
    existing = db.scalar(select(Category).where(func.lower(Category.name) == name.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists",
        )

    cat = Category(
        name=name,
        description=payload.description.strip() if payload.description else None,
        is_active=True,
    )
    db.add(cat)
    db.flush()

    record_audit(
        db,
        actor_id=admin.id,
        action="CATEGORY_CREATED",
        entity_type="CATEGORY",
        entity_id=cat.id,
        metadata={"name": cat.name},
        request=request,
    )
    db.commit()
    db.refresh(cat)
    return CategoryRead(
        id=cat.id,
        name=cat.name,
        description=cat.description,
        is_active=cat.is_active,
        product_count=0,
        created_at=cat.created_at,
        updated_at=cat.updated_at,
    )


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    request: Request,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> CategoryRead:
    cat = db.get(Category, category_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    changes: dict[str, object] = {}
    if payload.name is not None:
        new_name = payload.name.strip()
        dup = db.scalar(
            select(Category).where(
                func.lower(Category.name) == new_name.lower(),
                Category.id != cat.id,
            )
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another category with this name already exists",
            )
        cat.name = new_name
        changes["name"] = new_name

    if "description" in payload.model_fields_set:
        cat.description = payload.description.strip() if payload.description else None
        if cat.description == "":
            cat.description = None
        changes["description"] = cat.description

    if payload.is_active is not None:
        cat.is_active = payload.is_active
        changes["is_active"] = cat.is_active

    if changes:
        record_audit(
            db,
            actor_id=admin.id,
            action="CATEGORY_UPDATED",
            entity_type="CATEGORY",
            entity_id=cat.id,
            metadata=changes,
            request=request,
        )
        db.commit()
        db.refresh(cat)

    product_count = db.scalar(
        select(func.count(Product.id)).where(Product.category_id == cat.id)
    ) or 0
    return CategoryRead(
        id=cat.id,
        name=cat.name,
        description=cat.description,
        is_active=cat.is_active,
        product_count=int(product_count),
        created_at=cat.created_at,
        updated_at=cat.updated_at,
    )
