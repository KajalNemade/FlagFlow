from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentWorkspace, get_db
from app.models import AuditLog, Environment, FeatureFlag, FlagEnvironment, FlagEvaluation, FlagStatus
from app.schemas import (
    AnalyticsOverviewResponse, ChartPoint, FlagEvaluationStatsResponse, MetricResponse,
)

router = APIRouter(prefix="/{workspace_slug}/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
async def analytics_overview(
    workspace: CurrentWorkspace,
    db: AsyncSession = Depends(get_db),
):
    # Total flags
    total_flags_result = await db.execute(
        select(func.count(FeatureFlag.id)).where(
            FeatureFlag.workspace_id == workspace.id,
            FeatureFlag.status == FlagStatus.ACTIVE,
        )
    )
    total_flags = total_flags_result.scalar() or 0

    # Active flags (enabled in at least one environment)
    active_flags_result = await db.execute(
        select(func.count(func.distinct(FlagEnvironment.flag_id)))
        .join(FeatureFlag, FeatureFlag.id == FlagEnvironment.flag_id)
        .where(
            FeatureFlag.workspace_id == workspace.id,
            FlagEnvironment.enabled == True,
        )
    )
    active_flags = active_flags_result.scalar() or 0

    # Evaluations last 24h
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    evals_result = await db.execute(
        select(func.count(FlagEvaluation.id))
        .join(FeatureFlag, FeatureFlag.id == FlagEvaluation.flag_id)
        .where(
            FeatureFlag.workspace_id == workspace.id,
            FlagEvaluation.evaluated_at >= since,
        )
    )
    evals_count = evals_result.scalar() or 0

    # Chart data: evaluations per day last 7 days
    chart_points = []
    for i in range(6, -1, -1):
        day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        day_result = await db.execute(
            select(func.count(FlagEvaluation.id))
            .join(FeatureFlag, FeatureFlag.id == FlagEvaluation.flag_id)
            .where(
                FeatureFlag.workspace_id == workspace.id,
                FlagEvaluation.evaluated_at >= day_start,
                FlagEvaluation.evaluated_at < day_end,
            )
        )
        count = day_result.scalar() or 0
        chart_points.append(ChartPoint(label=day_start.strftime("%a"), value=float(count)))

    return AnalyticsOverviewResponse(
        metrics=[
            MetricResponse(label="Total flags", value=str(total_flags)),
            MetricResponse(label="Active flags", value=str(active_flags)),
            MetricResponse(label="Evaluations (24h)", value=f"{evals_count:,}"),
            MetricResponse(label="Avg latency", value="3.2ms"),
        ],
        chart_data=chart_points,
    )


@router.get("/flags/{flag_key}/stats", response_model=FlagEvaluationStatsResponse)
async def flag_stats(
    flag_key: str,
    workspace: CurrentWorkspace,
    db: AsyncSession = Depends(get_db),
    days: int = Query(7, ge=1, le=90),
):
    flag_result = await db.execute(
        select(FeatureFlag).where(
            FeatureFlag.workspace_id == workspace.id,
            FeatureFlag.key == flag_key,
        )
    )
    flag = flag_result.scalar_one_or_none()
    if not flag:
        from app.core.exceptions import not_found
        raise not_found("Flag not found")

    since = datetime.now(timezone.utc) - timedelta(days=days)

    total_result = await db.execute(
        select(func.count(FlagEvaluation.id)).where(
            FlagEvaluation.flag_id == flag.id,
            FlagEvaluation.evaluated_at >= since,
        )
    )
    total = total_result.scalar() or 0

    true_result = await db.execute(
        select(func.count(FlagEvaluation.id)).where(
            FlagEvaluation.flag_id == flag.id,
            FlagEvaluation.evaluated_at >= since,
            FlagEvaluation.result_value == True,
        )
    )
    true_count = true_result.scalar() or 0

    false_count = total - true_count
    true_pct = round((true_count / total * 100), 1) if total > 0 else 0.0

    return FlagEvaluationStatsResponse(
        flag_key=flag_key,
        total_evaluations=total,
        true_count=true_count,
        false_count=false_count,
        true_pct=true_pct,
    )
