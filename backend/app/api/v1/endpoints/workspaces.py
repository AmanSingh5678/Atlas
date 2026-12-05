from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_workspace_with_role, verify_org_membership
from app.core.database import get_db
from app.models.user import OrganizationMember, Role, User
from app.models.workspace import Workspace
from app.schemas.workspace import WorkspaceCreate, WorkspaceRead, WorkspaceUpdate
from app.services.auth_service import slugify

router = APIRouter()


async def _unique_workspace_slug(db: AsyncSession, org_id: uuid.UUID, raw_name_or_slug: str) -> str:
    base_slug = slugify(raw_name_or_slug)
    candidate = base_slug
    suffix = 1
    while (
        await db.scalar(
            select(Workspace.id).where(
                Workspace.organization_id == org_id,
                Workspace.slug == candidate,
            )
        )
        is not None
    ):
        suffix += 1
        candidate = f"{base_slug}-{suffix}"
    return candidate


@router.get("", response_model=list[WorkspaceRead])
async def list_workspaces(
    organization_id: Optional[uuid.UUID] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WorkspaceRead]:
    if organization_id is not None:
        await verify_org_membership(
            db,
            organization_id=organization_id,
            user_id=current_user.id,
            min_role=Role.VIEWER,
        )
        stmt = (
            select(Workspace)
            .where(Workspace.organization_id == organization_id)
            .order_by(Workspace.created_at.asc())
        )
    else:
        stmt = (
            select(Workspace)
            .join(OrganizationMember, OrganizationMember.organization_id == Workspace.organization_id)
            .where(OrganizationMember.user_id == current_user.id)
            .order_by(Workspace.created_at.asc())
        )
    workspaces = (await db.scalars(stmt)).all()
    return list(workspaces)


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceRead:
    await verify_org_membership(
        db,
        organization_id=payload.organization_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )
    slug = await _unique_workspace_slug(db, payload.organization_id, payload.slug or payload.name)
    workspace = Workspace(
        organization_id=payload.organization_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
    )
    db.add(workspace)
    await db.commit()
    await db.refresh(workspace)
    return workspace


@router.get("/{workspace_id}", response_model=WorkspaceRead)
async def get_workspace(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceRead:
    return await get_workspace_with_role(
        db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )


@router.patch("/{workspace_id}", response_model=WorkspaceRead)
async def update_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceRead:
    workspace = await get_workspace_with_role(
        db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )
    if payload.name is not None:
        workspace.name = payload.name.strip()
    if payload.description is not None:
        workspace.description = payload.description
    await db.commit()
    await db.refresh(workspace)
    return workspace


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    workspace = await get_workspace_with_role(
        db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        min_role=Role.ADMIN,
    )
    await db.delete(workspace)
    await db.commit()
