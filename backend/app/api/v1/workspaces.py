import re
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, CurrentWorkspace, get_db, get_member, require_role
from app.core.exceptions import bad_request, conflict, forbidden, not_found
from app.core.security import generate_invite_token
from app.models import (
    Environment, FeatureFlag, FlagEnvironment, MemberRole, User,
    Workspace, WorkspaceMember, WorkspaceInvitation,
    AuditLog, AuditAction, AuditEntity,
)
from app.schemas import (
    CreateWorkspaceRequest, InviteMemberRequest, MemberResponse,
    MessageResponse, UpdateMemberRoleRequest, UpdateWorkspaceRequest,
    WorkspaceResponse,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


# ── Workspace CRUD ────────────────────────────────────────────────────────────

@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == current_user.id, Workspace.is_active == True)
    )
    return result.scalars().all()


@router.post("", response_model=WorkspaceResponse, status_code=201)
async def create_workspace(
    body: CreateWorkspaceRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Workspace).where(Workspace.slug == body.slug))
    if existing.scalar_one_or_none():
        raise conflict("Slug already in use")

    workspace = Workspace(name=body.name, slug=body.slug, owner_id=current_user.id)
    db.add(workspace)
    await db.flush()

    member = WorkspaceMember(workspace_id=workspace.id, user_id=current_user.id, role=MemberRole.OWNER)
    db.add(member)

    for env_data in [
        {"name": "Development", "slug": "development", "color": "#3b82f6", "sort_order": 0},
        {"name": "Staging", "slug": "staging", "color": "#f59e0b", "sort_order": 1},
        {"name": "Production", "slug": "production", "color": "#10b981", "is_production": True, "sort_order": 2},
    ]:
        env = Environment(workspace_id=workspace.id, **env_data)
        db.add(env)

    await db.commit()
    await db.refresh(workspace)
    return workspace


@router.get("/{workspace_slug}", response_model=WorkspaceResponse)
async def get_workspace(workspace: CurrentWorkspace):
    return workspace


@router.patch("/{workspace_slug}", response_model=WorkspaceResponse)
async def update_workspace(
    body: UpdateWorkspaceRequest,
    workspace: CurrentWorkspace,
    member: WorkspaceMember = Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    if body.name:
        workspace.name = body.name
    if body.slug:
        existing = await db.execute(
            select(Workspace).where(Workspace.slug == body.slug, Workspace.id != workspace.id)
        )
        if existing.scalar_one_or_none():
            raise conflict("Slug already in use")
        workspace.slug = body.slug
    await db.commit()
    await db.refresh(workspace)
    return workspace


# ── Members ───────────────────────────────────────────────────────────────────

@router.get("/{workspace_slug}/members", response_model=list[MemberResponse])
async def list_members(workspace: CurrentWorkspace, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WorkspaceMember, User)
        .join(User, User.id == WorkspaceMember.user_id)
        .where(WorkspaceMember.workspace_id == workspace.id)
    )
    rows = result.all()
    return [
        MemberResponse(
            id=m.id,
            user_id=m.user_id,
            email=u.email,
            full_name=u.full_name,
            avatar_url=u.avatar_url,
            role=m.role,
            joined_at=m.joined_at,
        )
        for m, u in rows
    ]


@router.patch("/{workspace_slug}/members/{member_id}/role", response_model=MessageResponse)
async def update_member_role(
    member_id: uuid.UUID,
    body: UpdateMemberRoleRequest,
    workspace: CurrentWorkspace,
    actor: WorkspaceMember = Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    member = await db.get(WorkspaceMember, member_id)
    if not member or member.workspace_id != workspace.id:
        raise not_found("Member not found")
    if member.role == MemberRole.OWNER:
        raise forbidden("Cannot change owner role")
    member.role = body.role
    await db.commit()
    return MessageResponse(message="Role updated")


@router.delete("/{workspace_slug}/members/{member_id}", response_model=MessageResponse)
async def remove_member(
    member_id: uuid.UUID,
    workspace: CurrentWorkspace,
    actor: WorkspaceMember = Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    member = await db.get(WorkspaceMember, member_id)
    if not member or member.workspace_id != workspace.id:
        raise not_found("Member not found")
    if member.role == MemberRole.OWNER:
        raise forbidden("Cannot remove the owner")
    await db.delete(member)
    await db.commit()
    return MessageResponse(message="Member removed")


# ── Invitations ───────────────────────────────────────────────────────────────

@router.post("/{workspace_slug}/invitations", response_model=MessageResponse, status_code=201)
async def invite_member(
    body: InviteMemberRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    actor: WorkspaceMember = Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    existing_user = await db.execute(select(User).where(User.email == body.email.lower()))
    user = existing_user.scalar_one_or_none()
    if user:
        existing_member = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace.id,
                WorkspaceMember.user_id == user.id,
            )
        )
        if existing_member.scalar_one_or_none():
            raise conflict("User is already a member")

    token = generate_invite_token()
    invitation = WorkspaceInvitation(
        workspace_id=workspace.id,
        email=body.email.lower(),
        role=body.role,
        token=token,
        invited_by=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(invitation)
    await db.commit()
    return MessageResponse(message=f"Invitation sent to {body.email}")
