from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.organization import Organization
from app.models.user import OrganizationMember, User
from app.schemas.user import OrganizationMembershipSummary, UserMeResponse

router = APIRouter()


@router.get("/me", response_model=UserMeResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserMeResponse:
    stmt = (
        select(OrganizationMember.role, Organization)
        .join(Organization, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()
    memberships = [
        OrganizationMembershipSummary(
            organization_id=org.id,
            organization_name=org.name,
            organization_slug=org.slug,
            role=role,
        )
        for role, org in rows
    ]
    return UserMeResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        github_username=current_user.github_username,
        created_at=current_user.created_at,
        memberships=memberships,
    )
