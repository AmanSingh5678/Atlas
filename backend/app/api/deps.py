import uuid
from typing import Callable

from fastapi import Depends, HTTPException, Path, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.project import Project
from app.models.user import OrganizationMember, Role, User
from app.models.workspace import Workspace

bearer_scheme = HTTPBearer(auto_error=False)

_ROLE_RANK: dict[Role, int] = {
    Role.VIEWER: 1,
    Role.MEMBER: 2,
    Role.ADMIN: 3,
    Role.OWNER: 4,
}


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate the Bearer JWT and return the active authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = uuid.UUID(str(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def verify_org_membership(
    db: AsyncSession,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    min_role: Role = Role.VIEWER,
) -> OrganizationMember:
    """Ensure the user belongs to the organization and meets the minimum role rank."""
    membership = await db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this organization.",
        )
    if _ROLE_RANK[membership.role] < _ROLE_RANK[min_role]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Requires at least '{min_role.value}' role.",
        )
    return membership


async def get_workspace_with_role(
    db: AsyncSession,
    *,
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    min_role: Role = Role.VIEWER,
) -> Workspace:
    """Load a Workspace and verify the user's organization role."""
    workspace = await db.get(Workspace, workspace_id)
    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")
    await verify_org_membership(
        db,
        organization_id=workspace.organization_id,
        user_id=user_id,
        min_role=min_role,
    )
    return workspace


async def get_project_with_role(
    db: AsyncSession,
    *,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    min_role: Role = Role.VIEWER,
) -> Project:
    """Load a Project and verify the user's organization role via its Workspace."""
    stmt = (
        select(Project, Workspace.organization_id)
        .join(Workspace, Project.workspace_id == Workspace.id)
        .where(Project.id == project_id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    project, organization_id = row
    await verify_org_membership(
        db,
        organization_id=organization_id,
        user_id=user_id,
        min_role=min_role,
    )
    return project


def require_role(min_role: Role) -> Callable[..., OrganizationMember]:
    """Dependency factory enforcing `min_role` on routes with `{organization_id}`."""

    async def _dependency(
        organization_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> OrganizationMember:
        return await verify_org_membership(
            db,
            organization_id=organization_id,
            user_id=current_user.id,
            min_role=min_role,
        )

    return _dependency
