import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, CurrentWorkspace, get_db, get_member, require_role
from app.core.exceptions import bad_request, conflict, forbidden, not_found
from app.core.redis import cache_delete, flag_state_key, publish_flag_update
from app.models import (
    AuditAction, AuditEntity, AuditLog, Environment, FeatureFlag,
    FlagEnvironment, FlagRule, FlagStatus, MemberRole,
)
from app.schemas import (
    CreateFlagRequest, CreateRuleRequest, FlagEnvironmentResponse,
    FlagResponse, KillSwitchRequest, MessageResponse, RuleResponse,
    ToggleFlagRequest, UpdateFlagRequest, UpdateRolloutRequest,
)

router = APIRouter(prefix="/{workspace_slug}/flags", tags=["flags"])


def _flag_env_response(fe: FlagEnvironment) -> FlagEnvironmentResponse:
    return FlagEnvironmentResponse(
        id=fe.id,
        environment_id=fe.environment_id,
        environment_name=fe.environment.name if fe.environment else "",
        environment_slug=fe.environment.slug if fe.environment else "",
        enabled=fe.enabled,
        kill_switch=fe.kill_switch,
        default_value=fe.default_value,
        rollout_percentage=fe.rollout_percentage,
        updated_at=fe.updated_at,
    )


def _flag_response(flag: FeatureFlag) -> FlagResponse:
    return FlagResponse(
        id=flag.id,
        workspace_id=flag.workspace_id,
        key=flag.key,
        name=flag.name,
        description=flag.description,
        flag_type=flag.flag_type,
        status=flag.status,
        tags=flag.tags or [],
        permanent=flag.permanent,
        created_by=flag.created_by,
        created_at=flag.created_at,
        updated_at=flag.updated_at,
        environments=[_flag_env_response(fe) for fe in (flag.flag_environments or [])],
    )


async def _get_flag(workspace_id: uuid.UUID, flag_key: str, db: AsyncSession) -> FeatureFlag:
    result = await db.execute(
        select(FeatureFlag)
        .options(selectinload(FeatureFlag.flag_environments).selectinload(FlagEnvironment.environment))
        .where(FeatureFlag.workspace_id == workspace_id, FeatureFlag.key == flag_key)
    )
    flag = result.scalar_one_or_none()
    if not flag:
        raise not_found(f"Flag '{flag_key}' not found")
    return flag


async def _add_audit(db, workspace_id, actor, entity_id, entity_name, action, prev=None, new=None):
    log = AuditLog(
        workspace_id=workspace_id,
        actor_id=actor.id,
        actor_email=actor.email,
        entity_type=AuditEntity.FEATURE_FLAG,
        entity_id=entity_id,
        entity_name=entity_name,
        action=action,
        previous_value=prev,
        new_value=new,
    )
    db.add(log)


@router.get("", response_model=list[FlagResponse])
async def list_flags(
    workspace: CurrentWorkspace,
    db: AsyncSession = Depends(get_db),
    status: str | None = Query(None),
    search: str | None = Query(None),
):
    stmt = (
        select(FeatureFlag)
        .options(selectinload(FeatureFlag.flag_environments).selectinload(FlagEnvironment.environment))
        .where(FeatureFlag.workspace_id == workspace.id)
    )
    if status:
        stmt = stmt.where(FeatureFlag.status == status)
    if search:
        stmt = stmt.where(FeatureFlag.key.ilike(f"%{search}%") | FeatureFlag.name.ilike(f"%{search}%"))
    result = await db.execute(stmt)
    return [_flag_response(f) for f in result.scalars().all()]


@router.post("", response_model=FlagResponse, status_code=201)
async def create_flag(
    workspace_slug: str,
    body: CreateFlagRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN, MemberRole.EDITOR)),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(FeatureFlag).where(FeatureFlag.workspace_id == workspace.id, FeatureFlag.key == body.key)
    )
    if existing.scalar_one_or_none():
        raise conflict(f"Flag key '{body.key}' already exists")

    flag = FeatureFlag(
        workspace_id=workspace.id,
        key=body.key,
        name=body.name,
        description=body.description,
        flag_type=body.flag_type,
        tags=body.tags,
        created_by=current_user.id,
    )
    db.add(flag)
    await db.flush()

    envs_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id)
    )
    for env in envs_result.scalars().all():
        fe = FlagEnvironment(flag_id=flag.id, environment_id=env.id)
        db.add(fe)

    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, AuditAction.CREATED, new={"key": flag.key, "name": flag.name})
    await db.commit()

    return await _get_flag_response(flag.id, db)


async def _get_flag_response(flag_id: uuid.UUID, db: AsyncSession) -> FlagResponse:
    result = await db.execute(
        select(FeatureFlag)
        .options(selectinload(FeatureFlag.flag_environments).selectinload(FlagEnvironment.environment))
        .where(FeatureFlag.id == flag_id)
    )
    flag = result.scalar_one()
    return _flag_response(flag)


@router.get("/{flag_key}", response_model=FlagResponse)
async def get_flag(flag_key: str, workspace: CurrentWorkspace, db: AsyncSession = Depends(get_db)):
    flag = await _get_flag(workspace.id, flag_key, db)
    return _flag_response(flag)


@router.patch("/{flag_key}", response_model=FlagResponse)
async def update_flag(
    flag_key: str,
    body: UpdateFlagRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN, MemberRole.EDITOR)),
    db: AsyncSession = Depends(get_db),
):
    flag = await _get_flag(workspace.id, flag_key, db)
    prev = {"name": flag.name, "description": flag.description}
    if body.name is not None:
        flag.name = body.name
    if body.description is not None:
        flag.description = body.description
    if body.tags is not None:
        flag.tags = body.tags
    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, AuditAction.UPDATED, prev=prev)
    await db.commit()
    return await _get_flag_response(flag.id, db)


@router.delete("/{flag_key}", response_model=MessageResponse)
async def delete_flag(
    flag_key: str,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    flag = await _get_flag(workspace.id, flag_key, db)
    if flag.permanent:
        raise forbidden("Cannot delete a permanent flag")
    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, AuditAction.DELETED)
    await db.delete(flag)
    await db.commit()
    return MessageResponse(message="Flag deleted")


@router.patch("/{flag_key}/environments/{env_slug}/toggle", response_model=FlagEnvironmentResponse)
async def toggle_flag(
    flag_key: str,
    env_slug: str,
    body: ToggleFlagRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN, MemberRole.EDITOR)),
    db: AsyncSession = Depends(get_db),
):
    flag = await _get_flag(workspace.id, flag_key, db)

    env_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id, Environment.slug == env_slug)
    )
    env = env_result.scalar_one_or_none()
    if not env:
        raise not_found("Environment not found")

    fe_result = await db.execute(
        select(FlagEnvironment)
        .options(selectinload(FlagEnvironment.environment))
        .where(FlagEnvironment.flag_id == flag.id, FlagEnvironment.environment_id == env.id)
    )
    fe = fe_result.scalar_one_or_none()
    if not fe:
        raise not_found("Flag environment configuration not found")

    prev = fe.enabled
    fe.enabled = body.enabled
    fe.updated_by = current_user.id

    action = AuditAction.ENABLED if body.enabled else AuditAction.DISABLED
    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, action,
                     prev={"enabled": prev}, new={"enabled": body.enabled})

    await cache_delete(flag_state_key(workspace.slug, env_slug, flag_key))
    await publish_flag_update(workspace.slug, env_slug, {
        "type": "flag_updated",
        "flag_key": flag_key,
        "enabled": body.enabled,
        "version": 1,
    })

    await db.commit()
    await db.refresh(fe)
    return _flag_env_response(fe)


@router.patch("/{flag_key}/environments/{env_slug}/kill-switch", response_model=FlagEnvironmentResponse)
async def kill_switch(
    flag_key: str,
    env_slug: str,
    body: KillSwitchRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    flag = await _get_flag(workspace.id, flag_key, db)
    env_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id, Environment.slug == env_slug)
    )
    env = env_result.scalar_one_or_none()
    if not env:
        raise not_found("Environment not found")

    fe_result = await db.execute(
        select(FlagEnvironment)
        .options(selectinload(FlagEnvironment.environment))
        .where(FlagEnvironment.flag_id == flag.id, FlagEnvironment.environment_id == env.id)
    )
    fe = fe_result.scalar_one_or_none()
    if not fe:
        raise not_found("Flag environment configuration not found")

    fe.kill_switch = body.active
    fe.updated_by = current_user.id
    action = AuditAction.KILL_SWITCH_ACTIVATED if body.active else AuditAction.KILL_SWITCH_DEACTIVATED
    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, action)
    await cache_delete(flag_state_key(workspace.slug, env_slug, flag_key))
    await db.commit()
    await db.refresh(fe)
    return _flag_env_response(fe)


@router.patch("/{flag_key}/environments/{env_slug}/rollout", response_model=FlagEnvironmentResponse)
async def update_rollout(
    flag_key: str,
    env_slug: str,
    body: UpdateRolloutRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN, MemberRole.EDITOR)),
    db: AsyncSession = Depends(get_db),
):
    flag = await _get_flag(workspace.id, flag_key, db)
    env_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id, Environment.slug == env_slug)
    )
    env = env_result.scalar_one_or_none()
    if not env:
        raise not_found("Environment not found")

    fe_result = await db.execute(
        select(FlagEnvironment)
        .options(selectinload(FlagEnvironment.environment))
        .where(FlagEnvironment.flag_id == flag.id, FlagEnvironment.environment_id == env.id)
    )
    fe = fe_result.scalar_one_or_none()
    if not fe:
        raise not_found("Flag environment not found")

    prev = fe.rollout_percentage
    fe.rollout_percentage = body.rollout_percentage
    fe.updated_by = current_user.id
    await _add_audit(db, workspace.id, current_user, flag.id, flag.key, AuditAction.UPDATED,
                     prev={"rollout_percentage": prev}, new={"rollout_percentage": body.rollout_percentage})
    await cache_delete(flag_state_key(workspace.slug, env_slug, flag_key))
    await db.commit()
    await db.refresh(fe)
    return _flag_env_response(fe)
