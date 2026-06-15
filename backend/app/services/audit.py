"""Helpers to persist audit logs and IP-limit events."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, IpLimitEvent


async def log_action(
    db: AsyncSession,
    *,
    action: str,
    target: str | None = None,
    detail: dict | None = None,
    success: bool = True,
    error_message: str | None = None,
    admin_id: int | None = None,
    admin_username: str | None = None,
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        action=action,
        target=target,
        detail=detail,
        success=success,
        error_message=error_message,
        admin_id=admin_id,
        admin_username=admin_username,
    )
    db.add(entry)
    if commit:
        await db.commit()
    return entry


async def log_ip_event(
    db: AsyncSession,
    *,
    event_type: str,
    service_name: str | None = None,
    marzban_username: str | None = None,
    telegram_id: int | None = None,
    node_id: int | None = None,
    connected_ips: list[str] | None = None,
    allowed_users: int | None = None,
    message: str | None = None,
    success: bool = True,
    error_message: str | None = None,
    commit: bool = True,
) -> IpLimitEvent:
    event = IpLimitEvent(
        event_type=event_type,
        service_name=service_name,
        marzban_username=marzban_username,
        telegram_id=telegram_id,
        node_id=node_id,
        connected_ips_json=connected_ips,
        allowed_users=allowed_users,
        message=message,
        success=success,
        error_message=error_message,
    )
    db.add(event)
    if commit:
        await db.commit()
    return event
