import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, CurrentWorkspace, get_db, require_role
from app.core.exceptions import conflict, not_found
from app.core.security import generate_api_key
from app.models import (
    ApiKey, AuditAction, AuditEntity, AuditLog,
    Environment, FeatureFlag, FlagEnvironment, KeyStatus, KeyType, MemberRole,
)
from app.schemas import (
    ApiKeyCreatedResponse, ApiKeyResponse, CreateApiKeyRequest,
    CreateEnvironmentRequest, EnvironmentResponse, MessageResponse,
)

router = APIRouter(prefix="/{workspace_slug}/environments", tags=["environments"])


@router.get("", response_model=list[EnvironmentResponse])
async def list_environments(workspace: CurrentWorkspace, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Environment)
        .where(Environment.workspace_id == workspace.id)
        .order_by(Environment.sort_order)
    )
    return result.scalars().all()


@router.post("", response_model=EnvironmentResponse, status_code=201)
async def create_environment(
    body: CreateEnvironmentRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(Environment).where(
            Environment.workspace_id == workspace.id,
            Environment.slug == body.slug,
        )
    )
    if existing.scalar_one_or_none():
        raise conflict("Environment slug already exists in this workspace")

    count_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id)
    )
    sort_order = len(count_result.scalars().all())

    env = Environment(
        workspace_id=workspace.id,
        name=body.name,
        slug=body.slug,
        color=body.color,
        description=body.description,
        is_production=body.is_production,
        sort_order=sort_order,
    )
    db.add(env)
    await db.flush()

    # Scaffold FlagEnvironment rows for all existing flags
    flags_result = await db.execute(
        select(FeatureFlag).where(FeatureFlag.workspace_id == workspace.id)
    )
    for flag in flags_result.scalars().all():
        fe = FlagEnvironment(flag_id=flag.id, environment_id=env.id)
        db.add(fe)

    await db.commit()
    await db.refresh(env)
    return env


@router.delete("/{env_slug}", response_model=MessageResponse)
async def delete_environment(
    env_slug: str,
    workspace: CurrentWorkspace,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Environment).where(
            Environment.workspace_id == workspace.id,
            Environment.slug == env_slug,
        )
    )
    env = result.scalar_one_or_none()
    if not env:
        raise not_found("Environment not found")
    if env.is_production:
        from app.core.exceptions import forbidden
        raise forbidden("Cannot delete production environment")
    await db.delete(env)
    await db.commit()
    return MessageResponse(message="Environment deleted")


# ── API Keys ──────────────────────────────────────────────────────────────────

@router.get("/api-keys", response_model=list[ApiKeyResponse])
async def list_api_keys(workspace: CurrentWorkspace, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ApiKey).where(ApiKey.workspace_id == workspace.id)
    )
    return result.scalars().all()


@router.post("/api-keys", response_model=ApiKeyCreatedResponse, status_code=201)
async def create_api_key(
    body: CreateApiKeyRequest,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    env = await db.get(Environment, body.environment_id)
    if not env or env.workspace_id != workspace.id:
        raise not_found("Environment not found")

    full_key, display_prefix = generate_api_key(prefix=f"ff_{env.slug}")
    import hashlib
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()

    api_key = ApiKey(
        workspace_id=workspace.id,
        environment_id=env.id,
        name=body.name,
        key_prefix=display_prefix,
        key_hash=key_hash,
        key_type=body.key_type,
        created_by=current_user.id,
    )
    db.add(api_key)

    log = AuditLog(
        workspace_id=workspace.id,
        actor_id=current_user.id,
        actor_email=current_user.email,
        entity_type=AuditEntity.API_KEY,
        entity_id=api_key.id,
        entity_name=body.name,
        action=AuditAction.API_KEY_CREATED,
    )
    db.add(log)
    await db.commit()
    await db.refresh(api_key)

    return ApiKeyCreatedResponse(
        id=api_key.id,
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        key_type=api_key.key_type,
        status=api_key.status,
        environment_id=api_key.environment_id,
        last_used_at=api_key.last_used_at,
        created_at=api_key.created_at,
        full_key=full_key,
    )


@router.delete("/api-keys/{key_id}", response_model=MessageResponse)
async def revoke_api_key(
    key_id: uuid.UUID,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    member=Depends(require_role(MemberRole.OWNER, MemberRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    key = await db.get(ApiKey, key_id)
    if not key or key.workspace_id != workspace.id:
        raise not_found("API key not found")
    key.status = KeyStatus.REVOKED
    await db.commit()
    return MessageResponse(message="API key revoked")
