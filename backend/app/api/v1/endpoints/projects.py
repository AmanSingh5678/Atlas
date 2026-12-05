from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_project_with_role, get_workspace_with_role
from app.core.database import get_db
from app.models.project import Project
from app.models.user import OrganizationMember, Role, User
from app.models.workspace import Workspace
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services.auth_service import slugify

router = APIRouter()


async def _unique_project_slug(db: AsyncSession, workspace_id: uuid.UUID, raw_name_or_slug: str) -> str:
    base_slug = slugify(raw_name_or_slug)
    candidate = base_slug
    suffix = 1
    while (
        await db.scalar(
            select(Project.id).where(
                Project.workspace_id == workspace_id,
                Project.slug == candidate,
            )
        )
        is not None
    ):
        suffix += 1
        candidate = f"{base_slug}-{suffix}"
    return candidate


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    workspace_id: Optional[uuid.UUID] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectRead]:
    if workspace_id is not None:
        await get_workspace_with_role(
            db,
            workspace_id=workspace_id,
            user_id=current_user.id,
            min_role=Role.VIEWER,
        )
        stmt = (
            select(Project)
            .where(Project.workspace_id == workspace_id)
            .order_by(Project.created_at.asc())
        )
    else:
        stmt = (
            select(Project)
            .join(Workspace, Project.workspace_id == Workspace.id)
            .join(OrganizationMember, OrganizationMember.organization_id == Workspace.organization_id)
            .where(OrganizationMember.user_id == current_user.id)
            .order_by(Project.created_at.asc())
        )
    projects = (await db.scalars(stmt)).all()
    return list(projects)


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    await get_workspace_with_role(
        db,
        workspace_id=payload.workspace_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )
    slug = await _unique_project_slug(db, payload.workspace_id, payload.slug or payload.name)
    project = Project(
        workspace_id=payload.workspace_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    return await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.VIEWER,
    )


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    project = await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.MEMBER,
    )
    if payload.name is not None:
        project.name = payload.name.strip()
    if payload.description is not None:
        project.description = payload.description
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    project = await get_project_with_role(
        db,
        project_id=project_id,
        user_id=current_user.id,
        min_role=Role.ADMIN,
    )
    await db.delete(project)
    await db.commit()
