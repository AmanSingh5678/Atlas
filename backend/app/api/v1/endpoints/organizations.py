import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.core.database import get_db
from app.models.organization import Organization
from app.models.user import OrganizationMember, Role, User
from app.schemas.organization import (
    MemberAddRequest,
    MemberRoleUpdateRequest,
    OrganizationCreate,
    OrganizationMemberRead,
    OrganizationRead,
    OrganizationUpdate,
)
from app.services.auth_service import slugify

router = APIRouter()


async def _unique_slug(db: AsyncSession, raw_name_or_slug: str) -> str:
    base_slug = slugify(raw_name_or_slug)
    candidate = base_slug
    suffix = 1
    while await db.scalar(select(Organization.id).where(Organization.slug == candidate)) is not None:
        suffix += 1
        candidate = f"{base_slug}-{suffix}"
    return candidate


@router.get("", response_model=list[OrganizationRead])
async def list_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationRead]:
    stmt = (
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        OrganizationRead(
            id=org.id,
            name=org.name,
            slug=org.slug,
            created_at=org.created_at,
            updated_at=org.updated_at,
            role=role,
        )
        for org, role in rows
    ]


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationRead:
    slug = await _unique_slug(db, payload.slug or payload.name)
    org = Organization(name=payload.name.strip(), slug=slug)
    db.add(org)
    await db.flush()

    membership = OrganizationMember(
        organization_id=org.id,
        user_id=current_user.id,
        role=Role.OWNER,
    )
    db.add(membership)
    await db.commit()
    await db.refresh(org)

    return OrganizationRead(
        id=org.id,
        name=org.name,
        slug=org.slug,
        created_at=org.created_at,
        updated_at=org.updated_at,
        role=Role.OWNER,
    )


@router.get("/{organization_id}", response_model=OrganizationRead)
async def get_organization(
    organization_id: uuid.UUID,
    membership: OrganizationMember = Depends(require_role(Role.VIEWER)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationRead:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    return OrganizationRead(
        id=org.id,
        name=org.name,
        slug=org.slug,
        created_at=org.created_at,
        updated_at=org.updated_at,
        role=membership.role,
    )


@router.patch("/{organization_id}", response_model=OrganizationRead)
async def update_organization(
    organization_id: uuid.UUID,
    payload: OrganizationUpdate,
    membership: OrganizationMember = Depends(require_role(Role.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationRead:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    if payload.name is not None:
        org.name = payload.name.strip()
    await db.commit()
    await db.refresh(org)
    return OrganizationRead(
        id=org.id,
        name=org.name,
        slug=org.slug,
        created_at=org.created_at,
        updated_at=org.updated_at,
        role=membership.role,
    )


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(
    organization_id: uuid.UUID,
    _: OrganizationMember = Depends(require_role(Role.OWNER)),
    db: AsyncSession = Depends(get_db),
) -> None:
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found.")
    await db.delete(org)
    await db.commit()


@router.get("/{organization_id}/members", response_model=list[OrganizationMemberRead])
async def list_members(
    organization_id: uuid.UUID,
    _: OrganizationMember = Depends(require_role(Role.VIEWER)),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationMemberRead]:
    stmt = (
        select(OrganizationMember, User)
        .join(User, OrganizationMember.user_id == User.id)
        .where(OrganizationMember.organization_id == organization_id)
        .order_by(OrganizationMember.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        OrganizationMemberRead(
            id=member.id,
            organization_id=member.organization_id,
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=member.role,
            created_at=member.created_at,
        )
        for member, user in rows
    ]


@router.post("/{organization_id}/members", response_model=OrganizationMemberRead, status_code=status.HTTP_201_CREATED)
async def add_member(
    organization_id: uuid.UUID,
    payload: MemberAddRequest,
    _: OrganizationMember = Depends(require_role(Role.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMemberRead:
    target_user = await db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User with this email not found.")

    existing = await db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == target_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a member.")

    member = OrganizationMember(
        organization_id=organization_id,
        user_id=target_user.id,
        role=payload.role,
    )
    db.add(member)
    await db.commit()
    await db.refresh(member)

    return OrganizationMemberRead(
        id=member.id,
        organization_id=member.organization_id,
        user_id=target_user.id,
        email=target_user.email,
        full_name=target_user.full_name,
        role=member.role,
        created_at=member.created_at,
    )


@router.patch("/{organization_id}/members/{user_id}", response_model=OrganizationMemberRead)
async def update_member_role(
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: MemberRoleUpdateRequest,
    _: OrganizationMember = Depends(require_role(Role.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMemberRead:
    stmt = (
        select(OrganizationMember, User)
        .join(User, OrganizationMember.user_id == User.id)
        .where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found.")

    member, user = row
    member.role = payload.role
    await db.commit()
    await db.refresh(member)

    return OrganizationMemberRead(
        id=member.id,
        organization_id=member.organization_id,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=member.role,
        created_at=member.created_at,
    )


@router.delete("/{organization_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    _: OrganizationMember = Depends(require_role(Role.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> None:
    member = await db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
    )
    if member is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found.")
    await db.delete(member)
    await db.commit()
