"""Fetch and enrich Marzban users with computed + IP-limit + online fields."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import IpLimitService
from app.services.log_parser import parse_note, service_name_from_email
from app.services.runtime import runtime
from app.utils import categorize, formatting


def _protocols(user: dict) -> list[str]:
    proxies = user.get("proxies") or {}
    return list(proxies.keys())


def _inbounds(user: dict) -> list[str]:
    inbounds = user.get("inbounds") or {}
    out: list[str] = []
    for items in inbounds.values():
        if isinstance(items, list):
            out.extend(items)
    return out


async def enrich_users(db: AsyncSession, users: list[dict]) -> list[dict]:
    """Return users decorated with computed + ip-limit + online-IP fields."""
    ip_rows = {
        r.marzban_username: r
        for r in (await db.execute(select(IpLimitService))).scalars().all()
    }
    ip_snapshot = await runtime.online_tracker.snapshot()

    enriched: list[dict] = []
    for u in users:
        username = u.get("username", "")
        note = parse_note(u.get("note"))
        service_name = note.name or service_name_from_email(username) or username
        active_ips = ip_snapshot.get(service_name, [])
        row = ip_rows.get(username)
        used = u.get("used_traffic") or 0
        limit = u.get("data_limit") or 0
        expire = u.get("expire")

        enriched.append(
            {
                "username": username,
                "service_name": service_name,
                "status": u.get("status"),
                "online_count": categorize.online_count_for(u),
                "active_ip_count": len(active_ips),
                "active_ips": active_ips,
                "protocols": _protocols(u),
                "inbounds": _inbounds(u),
                "configured_connections": categorize.configured_connections_for(u),
                "used_traffic": used,
                "used_traffic_h": formatting.human_bytes(used),
                "lifetime_used_traffic": u.get("lifetime_used_traffic"),
                "lifetime_used_traffic_h": formatting.human_bytes(
                    u.get("lifetime_used_traffic")
                ),
                "data_limit": limit,
                "data_limit_h": "Unlimited" if formatting.is_unlimited(limit)
                else formatting.human_bytes(limit),
                "is_unlimited": formatting.is_unlimited(limit),
                "remaining_traffic": formatting.remaining_traffic(used, limit),
                "remaining_traffic_h": "Unlimited" if formatting.is_unlimited(limit)
                else formatting.human_bytes(formatting.remaining_traffic(used, limit)),
                "usage_percent": formatting.usage_percent(used, limit),
                "expire": expire,
                "days_left": categorize.days_left(expire),
                "online_at": u.get("online_at"),
                "admin": (u.get("admin") or {}).get("username"),
                "subscription_url": u.get("subscription_url"),
                "telegram_id": note.telegram_id,
                "note_valid": note.valid,
                "ip_limit_enabled": bool(row.enabled) if row else False,
                "ip_limit_value": (row.effective_allowed_users if row else note.allowed_users),
                "ip_limit_violation_count": row.violation_count if row else 0,
                "ip_limit_blocked_until": row.blocked_until.isoformat()
                if row and row.blocked_until else None,
                "whitelisted": bool(row.whitelisted) if row else False,
            }
        )
    return enriched


def filter_for_tab(users: list[dict], tab: str) -> list[dict]:
    tab = (tab or "all").lower()
    if tab in ("all", "overview"):
        return users
    if tab == "real_online":
        return [u for u in users if u["online_count"] > 0]
    if tab == "offline":
        return [u for u in users if u["status"] == "active" and u["online_count"] == 0]
    if tab == "active":
        return [u for u in users if u["status"] == "active"]
    if tab == "disabled":
        return [u for u in users if u["status"] == "disabled"]
    if tab == "limited_expired_onhold":
        return [u for u in users if u["status"] in ("limited", "expired", "on_hold")]
    if tab == "unlimited":
        return [u for u in users if u["is_unlimited"]]
    if tab == "volume_limited":
        return [u for u in users if not u["is_unlimited"]]
    return users
