import re
import uuid
from typing import Optional

from fastapi import HTTPException, status
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.organization import Organization
from app.models.user import OrganizationMember, Role, User
from app.schemas.auth import AuthResponse, TokenResponse


def slugify(value: str) -> str:
    """Convert an arbitrary name into a URL-safe lowercase slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "org"


async def _unique_org_slug(db: AsyncSession, base_name: str) -> str:
    base_slug = slugify(base_name)
    candidate = base_slug
    suffix = 1
    while True:
        existing = await db.scalar(select(Organization.id).where(Organization.slug == candidate))
        if existing is None:
            return candidate
        suffix += 1
        candidate = f"{base_slug}-{suffix}"


async def register_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    full_name: str,
    organization_name: Optional[str] = None,
) -> AuthResponse:
    """
    Register a new user, create a default Organization, and assign OWNER role
    within a single atomic transaction.
    """
    normalized_email = email.strip().lower()
    existing_user = await db.scalar(select(User).where(User.email == normalized_email))
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    org_title = (organization_name or f"{full_name.strip()}'s Organization").strip()
    org_slug = await _unique_org_slug(db, org_title)

    user = User(
        email=normalized_email,
        hashed_password=hash_password(password),
        full_name=full_name.strip(),
        is_active=True,
    )
    organization = Organization(
        name=org_title,
        slug=org_slug,
    )
    db.add(user)
    db.add(organization)
    await db.flush()

    membership = OrganizationMember(
        organization_id=organization.id,
        user_id=user.id,
        role=Role.OWNER,
    )
    db.add(membership)
    await db.commit()
    await db.refresh(user)
    await db.refresh(organization)

    tokens = issue_tokens(user.id)
    return AuthResponse(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        default_organization_id=organization.id,
        tokens=tokens,
    )


async def authenticate_user(db: AsyncSession, *, email: str, password: str) -> TokenResponse:
    """Validate credentials and return a fresh access + refresh token pair."""
    normalized_email = email.strip().lower()
    user = await db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not user.hashed_password or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )
    return issue_tokens(user.id)


async def refresh_access_token(db: AsyncSession, *, refresh_token: str) -> TokenResponse:
    """Verify a refresh token and issue a rotated token pair."""
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id = uuid.UUID(str(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return issue_tokens(user.id)


def issue_tokens(user_id: uuid.UUID) -> TokenResponse:
    subject = str(user_id)
    return TokenResponse(
        access_token=create_access_token(subject),
        refresh_token=create_refresh_token(subject),
    )
