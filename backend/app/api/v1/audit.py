from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentWorkspace, get_db
from app.models import AuditLog
from app.schemas import AuditLogResponse, PaginatedResponse

router = APIRouter(prefix="/{workspace_slug}/audit", tags=["audit"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    workspace: CurrentWorkspace,
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    entity_type: str | None = Query(None),
    action: str | None = Query(None),
):
    base_stmt = select(AuditLog).where(AuditLog.workspace_id == workspace.id)
    if entity_type:
        base_stmt = base_stmt.where(AuditLog.entity_type == entity_type)
    if action:
        base_stmt = base_stmt.where(AuditLog.action == action)

    # Efficient COUNT subquery
    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # Paginated data
    data_stmt = base_stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(data_stmt)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[AuditLogResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        has_next=(page * page_size) < total,
    )
