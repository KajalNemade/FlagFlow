"""
FlagFlow — Pydantic v2 schemas (request + response models).
"""

import uuid
from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import MemberRole, FlagType, FlagStatus, KeyType, NotificationType

T = TypeVar("T")


# ── Common ────────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    has_next: bool


class MessageResponse(BaseModel):
    message: str


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str


class RefreshRequest(BaseModel):
    refresh_token: str


# ── User ──────────────────────────────────────────────────────────────────────

class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    avatar_url: str | None
    provider: str
    email_verified: bool
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateProfileRequest(BaseModel):
    full_name: str | None = Field(None, min_length=1, max_length=120)
    avatar_url: str | None = None


# ── Workspace ─────────────────────────────────────────────────────────────────

class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    slug: str = Field(min_length=1, max_length=60, pattern=r"^[a-z0-9-]+$")

    @field_validator("slug")
    @classmethod
    def slug_lowercase(cls, v: str) -> str:
        return v.lower()


class UpdateWorkspaceRequest(BaseModel):
    name: str | None = None
    slug: str | None = Field(None, pattern=r"^[a-z0-9-]+$")


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    plan: str
    owner_id: uuid.UUID
    max_members: int
    max_flags: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Workspace members ─────────────────────────────────────────────────────────

class InviteMemberRequest(BaseModel):
    email: EmailStr
    role: MemberRole = MemberRole.VIEWER


class UpdateMemberRoleRequest(BaseModel):
    role: MemberRole


class MemberResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    avatar_url: str | None
    role: MemberRole
    joined_at: datetime

    model_config = {"from_attributes": True}


# ── Environment ───────────────────────────────────────────────────────────────

class CreateEnvironmentRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    slug: str = Field(min_length=1, max_length=60, pattern=r"^[a-z0-9-]+$")
    color: str = "#6366f1"
    description: str | None = None
    is_production: bool = False


class EnvironmentResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    slug: str
    color: str
    description: str | None
    is_production: bool
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── API Key ───────────────────────────────────────────────────────────────────

class CreateApiKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    environment_id: uuid.UUID
    key_type: KeyType = KeyType.SERVER


class ApiKeyResponse(BaseModel):
    id: uuid.UUID
    name: str
    key_prefix: str
    key_type: str
    status: str
    environment_id: uuid.UUID
    last_used_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiKeyCreatedResponse(ApiKeyResponse):
    full_key: str   # Only returned once at creation


# ── Feature Flag ──────────────────────────────────────────────────────────────

class CreateFlagRequest(BaseModel):
    key: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    flag_type: FlagType = FlagType.BOOLEAN
    tags: list[str] = []

    @field_validator("key")
    @classmethod
    def key_lowercase(cls, v: str) -> str:
        return v.lower()


class UpdateFlagRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    tags: list[str] | None = None


class FlagEnvironmentResponse(BaseModel):
    id: uuid.UUID
    environment_id: uuid.UUID
    environment_name: str
    environment_slug: str
    enabled: bool
    kill_switch: bool
    default_value: Any
    rollout_percentage: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class FlagResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    key: str
    name: str
    description: str | None
    flag_type: FlagType
    status: FlagStatus
    tags: list[str]
    permanent: bool
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    environments: list[FlagEnvironmentResponse] = []

    model_config = {"from_attributes": True}


class ToggleFlagRequest(BaseModel):
    enabled: bool


class KillSwitchRequest(BaseModel):
    active: bool


class UpdateRolloutRequest(BaseModel):
    rollout_percentage: int = Field(ge=0, le=100)


# ── Flag Rule ─────────────────────────────────────────────────────────────────

class CreateRuleRequest(BaseModel):
    rule_type: str = "targeting"
    name: str | None = None
    priority: int = 0
    attribute: str | None = None
    operator: str | None = None
    values: Any = None
    rollout_percentage: int | None = Field(None, ge=0, le=100)
    rollout_attribute: str = "user_key"
    serve_value: Any = True


class RuleResponse(BaseModel):
    id: uuid.UUID
    flag_env_id: uuid.UUID
    rule_type: str
    name: str | None
    priority: int
    enabled: bool
    attribute: str | None
    operator: str | None
    values: Any
    rollout_percentage: int | None
    rollout_attribute: str
    serve_value: Any
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Evaluate ──────────────────────────────────────────────────────────────────

class EvaluateRequest(BaseModel):
    flag_key: str
    environment: str
    context: dict[str, Any] = {}


class EvaluateResponse(BaseModel):
    flag_key: str
    value: Any
    reason: str
    enabled: bool


class BatchEvaluateRequest(BaseModel):
    flag_keys: list[str]
    environment: str
    context: dict[str, Any] = {}


class BatchEvaluateResponse(BaseModel):
    results: dict[str, EvaluateResponse]


# ── Audit Log ─────────────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    actor_id: uuid.UUID | None
    actor_email: str | None
    entity_type: str
    entity_id: uuid.UUID
    entity_name: str | None
    action: str
    previous_value: Any
    new_value: Any
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Analytics ─────────────────────────────────────────────────────────────────

class MetricResponse(BaseModel):
    label: str
    value: str
    change: str | None = None
    change_type: str | None = None


class ChartPoint(BaseModel):
    label: str
    value: float


class AnalyticsOverviewResponse(BaseModel):
    metrics: list[MetricResponse]
    chart_data: list[ChartPoint]


class FlagEvaluationStatsResponse(BaseModel):
    flag_key: str
    total_evaluations: int
    true_count: int
    false_count: int
    true_pct: float


# ── Notification ──────────────────────────────────────────────────────────────

class NotificationResponse(BaseModel):
    id: uuid.UUID
    type: NotificationType
    title: str
    body: str
    data: dict
    read: bool
    read_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
