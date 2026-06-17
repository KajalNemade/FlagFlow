"""
FastAPI Depends() — current_user, workspace guard, role enforcement.
"""

import uuid
from typing import Annotated

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import forbidden, not_found, unauthorized
from app.core.security import decode_token
from app.models import MemberRole, User, Workspace, WorkspaceMember
from jose import JWTError

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials:
        raise unauthorized("Authentication required")
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise unauthorized("Invalid token type")
        user_id = payload.get("sub")
        if not user_id:
            raise unauthorized("Invalid token")
    except JWTError:
        raise unauthorized("Invalid or expired token")

    user = await db.get(User, uuid.UUID(user_id))
    if not user or not user.is_active:
        raise unauthorized("User not found or inactive")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_workspace(
    workspace_slug: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> Workspace:
    result = await db.execute(
        select(Workspace).where(Workspace.slug == workspace_slug, Workspace.is_active == True)
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise not_found("Workspace not found")

    member = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace.id,
            WorkspaceMember.user_id == current_user.id,
        )
    )
    if not member.scalar_one_or_none():
        raise forbidden("Not a member of this workspace")
    return workspace


CurrentWorkspace = Annotated[Workspace, Depends(get_workspace)]


async def get_member(
    workspace_slug: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> WorkspaceMember:
    result = await db.execute(
        select(Workspace).where(Workspace.slug == workspace_slug)
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise not_found("Workspace not found")

    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace.id,
            WorkspaceMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise forbidden("Not a member of this workspace")
    return member


def require_role(*roles: MemberRole):
    """Usage: Depends(require_role(MemberRole.ADMIN, MemberRole.OWNER))"""
    async def _guard(
        member: WorkspaceMember = Depends(get_member),
    ) -> WorkspaceMember:
        if member.role not in roles:
            raise forbidden(f"Requires role: {', '.join(r.value for r in roles)}")
        return member
    return _guard
