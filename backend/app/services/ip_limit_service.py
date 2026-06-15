"""Sync IpLimitService rows from Marzban users and apply engine decisions."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import IpLimitService, TelegramSettings
from app.services import audit
from app.services.ip_limit_engine import (
    Decision,
    PolicyConfig,
    ServiceState,
    block_until,
    decide,
)
from app.services.log_parser import parse_note
from app.services.telegram_service import TelegramNotifier
from app.services.templates import format_ip_list


async def sync_services(db: AsyncSession, users: list[dict]) -> None:
    """Create/update Ip-limit rows by reading each user's note JSON."""
    existing = {
        row.marzban_username: row
        for row in (await db.execute(select(IpLimitService))).scalars().all()
    }
    for u in users:
        username = u.get("username")
        if not username:
            continue
        note = parse_note(u.get("note"))
        row = existing.get(username)
        if row is None:
            row = IpLimitService(marzban_username=username)
            db.add(row)
        row.note_valid = note.valid
        if note.valid:
            row.service_name = note.name or row.service_name or username
            row.telegram_id = note.telegram_id
            if note.allowed_users is not None:
                row.allowed_users = note.allowed_users
        else:
            if not row.service_name:
                row.service_name = username
            await audit.log_ip_event(
                db,
                event_type="invalid_note_json",
                service_name=row.service_name,
                marzban_username=username,
                message=note.error,
                success=False,
                error_message=note.error,
                commit=False,
            )
        if note.valid and note.telegram_id is None:
            await audit.log_ip_event(
                db,
                event_type="missing_telegram_id",
                service_name=row.service_name,
                marzban_username=username,
                success=False,
                commit=False,
            )
    await db.commit()


def state_from_row(row: IpLimitService, unique_ip_count: int) -> ServiceState:
    return ServiceState(
        unique_ip_count=unique_ip_count,
        allowed_users=row.effective_allowed_users,
        enabled=row.enabled,
        whitelisted=row.whitelisted,
        warning_sent_at=row.warning_sent_at,
        blocked_until=row.blocked_until,
        violation_count=row.violation_count,
    )


def config_from_dict(d: dict) -> PolicyConfig:
    return PolicyConfig(
        enabled=d.get("enabled", False),
        warning_grace_minutes=d.get("warning_grace_minutes", 5),
        temporary_block_minutes=d.get("temporary_block_minutes", 30),
        max_violations_before_permanent_block=d.get(
            "max_violations_before_permanent_block", 10
        ),
        action_on_violation=d.get("action_on_violation", "warn_then_block"),
        unblock_automatically=d.get("unblock_automatically", True),
    )


async def apply_decision(
    db: AsyncSession,
    client,
    row: IpLimitService,
    decision: Decision,
    cfg: PolicyConfig,
    connected_ips: list[str],
    notifier: TelegramNotifier | None,
    *,
    admin_username: str | None = None,
) -> None:
    """Execute the side effects implied by a decision and persist them."""
    now = datetime.now(timezone.utc)
    ips_text = format_ip_list(connected_ips)
    sname = row.service_name or row.marzban_username

    if decision == Decision.NONE:
        return

    if decision == Decision.WARN:
        row.warning_sent_at = now
        row.current_action = "warning"
        msg = notifier.render_warning(
            service_name=sname,
            grace_minutes=cfg.warning_grace_minutes,
            connected_ips=ips_text,
        ) if notifier else ""
        ok, err = await _notify(notifier, row, msg)
        await audit.log_ip_event(
            db, event_type="warning_sent" if ok else "warning_failed",
            service_name=sname, marzban_username=row.marzban_username,
            telegram_id=row.telegram_id, connected_ips=connected_ips,
            allowed_users=row.effective_allowed_users, message=msg,
            success=ok, error_message=err, commit=False,
        )
        await db.commit()
        return

    if decision in (Decision.BLOCK, Decision.PERMANENT_BLOCK):
        permanent = decision == Decision.PERMANENT_BLOCK
        # Preserve current status to restore on unblock.
        try:
            current = await client.get_user(row.marzban_username)
            row.previous_status = current.get("status", "active")
        except Exception:
            row.previous_status = row.previous_status or "active"

        block_ok, block_err = await _block_user(client, row.marzban_username)
        if block_ok and not permanent:
            row.blocked_until = block_until(cfg, now)
            row.violation_count += 1
            row.current_action = "blocked"
        elif block_ok and permanent:
            row.blocked_until = None
            row.current_action = "permanent_block"
        row.warning_sent_at = None

        msg = ""
        if notifier and not permanent:
            msg = notifier.render_block(
                service_name=sname,
                block_minutes=cfg.temporary_block_minutes,
                connected_ips=ips_text,
            )
            await _notify(notifier, row, msg)

        await audit.log_ip_event(
            db,
            event_type="blocked_user" if block_ok else "block_failed",
            service_name=sname, marzban_username=row.marzban_username,
            telegram_id=row.telegram_id, connected_ips=connected_ips,
            allowed_users=row.effective_allowed_users, message=msg,
            success=block_ok, error_message=block_err, commit=False,
        )
        await db.commit()
        return

    if decision == Decision.UNBLOCK:
        restore = row.previous_status or "active"
        ok, err = await _set_status(client, row.marzban_username, restore)
        row.blocked_until = None
        row.warning_sent_at = None
        row.current_action = None
        msg = ""
        if notifier:
            msg = notifier.render_unblock(
                service_name=sname,
                max_violations=cfg.max_violations_before_permanent_block,
                violation_count=row.violation_count,
            )
            await _notify(notifier, row, msg)
        await audit.log_ip_event(
            db, event_type="unblocked_user" if ok else "unblock_failed",
            service_name=sname, marzban_username=row.marzban_username,
            telegram_id=row.telegram_id, allowed_users=row.effective_allowed_users,
            message=msg, success=ok, error_message=err, commit=False,
        )
        await db.commit()
        return


async def _notify(notifier: TelegramNotifier | None, row: IpLimitService, msg: str):
    if notifier is None or not msg:
        return True, None
    # Always copy to control channel; send to user only when allowed.
    err = None
    if notifier.ts.send_to_channel_enabled:
        ch = await notifier.send_to_channel(msg)
        if not ch.ok:
            err = ch.error
    if row.telegram_id and not notifier.ts.test_mode_enabled and notifier.ts.send_to_user_enabled:
        ur = await notifier.send_to_user(row.telegram_id, msg)
        if not ur.ok:
            err = ur.error
    return err is None, err


async def _block_user(client, username: str):
    return await _set_status(client, username, "disabled")


async def _set_status(client, username: str, status: str):
    import asyncio

    last_err = None
    for attempt in range(4):
        try:
            await client.set_user_status(username, status)
            return True, None
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)
            await asyncio.sleep(2 ** attempt)
    return False, last_err


async def get_notifier(db: AsyncSession) -> TelegramNotifier | None:
    ts = (await db.execute(select(TelegramSettings).limit(1))).scalars().first()
    if ts is None:
        return None
    return TelegramNotifier(ts)
