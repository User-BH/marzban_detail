"""Read/write panel settings stored as JSON rows in the `settings` table."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppSetting

# Setting keys
IP_LIMIT_KEY = "ip_limit"
LOG_KEY = "log"
REFRESH_KEY = "refresh"

DEFAULT_IP_LIMIT = {
    "enabled": False,
    "detection_window_seconds": 120,
    "warning_grace_minutes": 5,
    "temporary_block_minutes": 30,
    "max_violations_before_permanent_block": 10,
    "action_on_violation": "warn_then_block",  # alert_only|warn_then_block|block_immediately
    "unblock_automatically": True,
    "send_user_telegram_warning": True,
    "send_control_channel_log": True,
    "test_mode": True,
    "count_private_ips": False,
    "ignored_ips": [],
    "whitelisted_services": [],
}

DEFAULT_LOG = {
    "mask_tokens": True,
    "mask_uuids": True,
    "mask_subscription_links": True,
    # Optional custom regex overrides for the log parser.
    "patterns": {},
}

DEFAULT_REFRESH = {
    "overview_seconds": 3,
    "online_seconds": 8,
}

_DEFAULTS = {
    IP_LIMIT_KEY: DEFAULT_IP_LIMIT,
    LOG_KEY: DEFAULT_LOG,
    REFRESH_KEY: DEFAULT_REFRESH,
}


async def get_setting(db: AsyncSession, key: str) -> dict[str, Any]:
    row = await db.get(AppSetting, key)
    base = dict(_DEFAULTS.get(key, {}))
    if row and isinstance(row.value, dict):
        base.update(row.value)
    return base


async def set_setting(db: AsyncSession, key: str, value: dict) -> dict:
    row = await db.get(AppSetting, key)
    merged = dict(_DEFAULTS.get(key, {}))
    if row and isinstance(row.value, dict):
        merged.update(row.value)
    merged.update(value)
    if row is None:
        row = AppSetting(key=key, value=merged)
        db.add(row)
    else:
        row.value = merged
    await db.commit()
    return merged


async def get_ip_limit_config(db: AsyncSession) -> dict:
    return await get_setting(db, IP_LIMIT_KEY)


async def get_log_config(db: AsyncSession) -> dict:
    return await get_setting(db, LOG_KEY)
