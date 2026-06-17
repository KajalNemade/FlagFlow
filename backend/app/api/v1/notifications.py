from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

from app.api.deps import CurrentUser, CurrentWorkspace, get_db
from app.core.exceptions import not_found
from app.models import Notification
from app.schemas import MessageResponse, NotificationResponse

router = APIRouter(prefix="/{workspace_slug}/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Notification)
        .where(
            Notification.workspace_id == workspace.id,
            Notification.user_id == current_user.id,
        )
        .order_by(Notification.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: str,
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    import uuid as _uuid
    notification = await db.get(Notification, _uuid.UUID(notification_id))
    if not notification or notification.user_id != current_user.id:
        raise not_found("Notification not found")
    notification.read = True
    notification.read_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(notification)
    return notification


@router.post("/mark-all-read", response_model=MessageResponse)
async def mark_all_read(
    workspace: CurrentWorkspace,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Notification).where(
            Notification.workspace_id == workspace.id,
            Notification.user_id == current_user.id,
            Notification.read == False,
        )
    )
    for notification in result.scalars().all():
        notification.read = True
        notification.read_at = datetime.now(timezone.utc)
    await db.commit()
    return MessageResponse(message="All notifications marked as read")
