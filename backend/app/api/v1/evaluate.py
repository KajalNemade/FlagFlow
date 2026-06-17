"""
Flag evaluation engine — consistent hashing, rule resolution, Redis cache.
"""

import json
import struct
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.core.redis import cache_get, cache_set, flag_state_key
from app.models import Environment, FeatureFlag, FlagEnvironment, FlagRule, Workspace, RuleType
from app.schemas import BatchEvaluateRequest, BatchEvaluateResponse, EvaluateRequest, EvaluateResponse

router = APIRouter(prefix="/evaluate", tags=["evaluate"])

BUCKET_SPACE = 10_000


def _mmh3_32(data: bytes) -> int:
    h = 0xDEADBEEF
    length = len(data)
    nblocks = length // 4
    for i in range(nblocks):
        k = struct.unpack_from("<I", data, i * 4)[0]
        k = (k * 0xCC9E2D51) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * 0x1B873593) & 0xFFFFFFFF
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xE6546B64) & 0xFFFFFFFF
    return (h ^ length ^ (h >> 16)) % BUCKET_SPACE


def hash_bucket(flag_key: str, user_key: str) -> int:
    return _mmh3_32(f"{flag_key}:{user_key}".encode())


OPERATORS = {
    "equals":       lambda a, b: str(a) == str(b[0]),
    "not_equals":   lambda a, b: str(a) != str(b[0]),
    "contains":     lambda a, b: b[0] in str(a),
    "in":           lambda a, b: str(a) in [str(x) for x in b],
    "not_in":       lambda a, b: str(a) not in [str(x) for x in b],
    "greater_than": lambda a, b: float(a) > float(b[0]),
    "less_than":    lambda a, b: float(a) < float(b[0]),
    "starts_with":  lambda a, b: str(a).startswith(b[0]),
    "ends_with":    lambda a, b: str(a).endswith(b[0]),
}


def _evaluate_rules(rules: list[FlagRule], user_key: str, flag_key: str, context: dict) -> tuple[Any, str] | None:
    for rule in sorted(rules, key=lambda r: r.priority):
        if not rule.enabled:
            continue

        if rule.rule_type == RuleType.PERCENTAGE_ROLLOUT:
            attr_val = context.get(rule.rollout_attribute, user_key)
            bucket = hash_bucket(flag_key, str(attr_val))
            threshold = int((rule.rollout_percentage or 0) * 100)
            if bucket < threshold:
                return rule.serve_value, "ROLLOUT"

        elif rule.rule_type == RuleType.TARGETING:
            if not rule.attribute or not rule.operator:
                continue
            actual = context.get(rule.attribute)
            if actual is None:
                continue
            fn = OPERATORS.get(rule.operator)
            if fn and rule.values:
                try:
                    if fn(actual, rule.values if isinstance(rule.values, list) else [rule.values]):
                        return rule.serve_value, "TARGETING_MATCH"
                except (ValueError, TypeError):
                    continue

    return None


async def _resolve_flag(
    flag_key: str,
    env_slug: str,
    workspace_slug: str,
    user_key: str,
    context: dict,
    db: AsyncSession,
) -> EvaluateResponse:
    cache_key = flag_state_key(workspace_slug, env_slug, flag_key)
    cached = await cache_get(cache_key)

    if cached:
        fe_data = cached
        if fe_data.get("kill_switch"):
            return EvaluateResponse(flag_key=flag_key, value=fe_data["default_value"], reason="KILL_SWITCH", enabled=False)
        if not fe_data.get("enabled"):
            return EvaluateResponse(flag_key=flag_key, value=fe_data["default_value"], reason="DISABLED", enabled=False)

        rule_result = None
        for rule in fe_data.get("rules", []):
            if not rule.get("enabled"):
                continue
            if rule["rule_type"] == "percentage_rollout":
                attr_val = context.get(rule.get("rollout_attribute", "user_key"), user_key)
                bucket = hash_bucket(flag_key, str(attr_val))
                threshold = int((rule.get("rollout_percentage") or 0) * 100)
                if bucket < threshold:
                    rule_result = (rule["serve_value"], "ROLLOUT")
                    break
            elif rule["rule_type"] == "targeting":
                actual = context.get(rule.get("attribute"))
                if actual is None:
                    continue
                fn = OPERATORS.get(rule.get("operator", ""))
                vals = rule.get("values", [])
                if fn and vals:
                    try:
                        if fn(actual, vals if isinstance(vals, list) else [vals]):
                            rule_result = (rule["serve_value"], "TARGETING_MATCH")
                            break
                    except (ValueError, TypeError):
                        continue

        if rule_result:
            value, reason = rule_result
            return EvaluateResponse(flag_key=flag_key, value=value, reason=reason, enabled=True)
        return EvaluateResponse(flag_key=flag_key, value=fe_data["default_value"], reason="DEFAULT", enabled=fe_data.get("enabled", False))

    # Cache miss — load from DB
    ws_result = await db.execute(select(Workspace).where(Workspace.slug == workspace_slug))
    workspace = ws_result.scalar_one_or_none()
    if not workspace:
        return EvaluateResponse(flag_key=flag_key, value=False, reason="WORKSPACE_NOT_FOUND", enabled=False)

    env_result = await db.execute(
        select(Environment).where(Environment.workspace_id == workspace.id, Environment.slug == env_slug)
    )
    env = env_result.scalar_one_or_none()
    if not env:
        return EvaluateResponse(flag_key=flag_key, value=False, reason="ENV_NOT_FOUND", enabled=False)

    flag_result = await db.execute(
        select(FeatureFlag).where(FeatureFlag.workspace_id == workspace.id, FeatureFlag.key == flag_key)
    )
    flag = flag_result.scalar_one_or_none()
    if not flag:
        return EvaluateResponse(flag_key=flag_key, value=False, reason="FLAG_NOT_FOUND", enabled=False)

    fe_result = await db.execute(
        select(FlagEnvironment)
        .options(selectinload(FlagEnvironment.rules))
        .where(FlagEnvironment.flag_id == flag.id, FlagEnvironment.environment_id == env.id)
    )
    fe = fe_result.scalar_one_or_none()
    if not fe:
        return EvaluateResponse(flag_key=flag_key, value=False, reason="NOT_CONFIGURED", enabled=False)

    state_data = {
        "enabled": fe.enabled,
        "kill_switch": fe.kill_switch,
        "default_value": fe.default_value,
        "rollout_percentage": fe.rollout_percentage,
        "rules": [
            {
                "rule_type": r.rule_type.value,
                "priority": r.priority,
                "enabled": r.enabled,
                "attribute": r.attribute,
                "operator": r.operator,
                "values": r.values,
                "rollout_percentage": r.rollout_percentage,
                "rollout_attribute": r.rollout_attribute,
                "serve_value": r.serve_value,
            }
            for r in fe.rules
        ],
    }
    await cache_set(cache_key, state_data, ttl=60)

    if fe.kill_switch:
        return EvaluateResponse(flag_key=flag_key, value=fe.default_value, reason="KILL_SWITCH", enabled=False)
    if not fe.enabled:
        return EvaluateResponse(flag_key=flag_key, value=fe.default_value, reason="DISABLED", enabled=False)

    rule_result = _evaluate_rules(fe.rules, user_key, flag_key, context)
    if rule_result:
        value, reason = rule_result
        return EvaluateResponse(flag_key=flag_key, value=value, reason=reason, enabled=True)

    # Percentage rollout at flag-env level
    bucket = hash_bucket(flag_key, user_key)
    threshold = int(fe.rollout_percentage * 100)
    if bucket < threshold:
        return EvaluateResponse(flag_key=flag_key, value=True, reason="ROLLOUT", enabled=True)

    return EvaluateResponse(flag_key=flag_key, value=fe.default_value, reason="DEFAULT", enabled=fe.enabled)


@router.post("", response_model=EvaluateResponse)
async def evaluate_flag(
    body: EvaluateRequest,
    db: AsyncSession = Depends(get_db),
    x_sdk_key: str | None = Header(None),
):
    user_key = body.context.get("user_key", "anonymous")
    workspace_slug = "default"
    if x_sdk_key:
        parts = x_sdk_key.split("_")
        if len(parts) >= 2:
            workspace_slug = parts[1] if parts[0] in ("prod", "stg", "dev") else workspace_slug

    return await _resolve_flag(
        flag_key=body.flag_key,
        env_slug=body.environment,
        workspace_slug=workspace_slug,
        user_key=user_key,
        context=body.context,
        db=db,
    )


@router.post("/batch", response_model=BatchEvaluateResponse)
async def evaluate_batch(
    body: BatchEvaluateRequest,
    db: AsyncSession = Depends(get_db),
    x_sdk_key: str | None = Header(None),
):
    user_key = body.context.get("user_key", "anonymous")
    workspace_slug = "default"

    results = {}
    for flag_key in body.flag_keys:
        results[flag_key] = await _resolve_flag(
            flag_key=flag_key,
            env_slug=body.environment,
            workspace_slug=workspace_slug,
            user_key=user_key,
            context=body.context,
            db=db,
        )
    return BatchEvaluateResponse(results=results)
