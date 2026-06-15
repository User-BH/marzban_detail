"""User categorization helpers.

Definitions follow the project spec:
  - Unlimited volume: data_limit == 0 / null
  - Volume limited:   data_limit > 0
  - active / disabled / limited / expired / on_hold map to Marzban status
  - Real online:      xray online_count > 0
  - Offline/inactive: status active but online_count == 0
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class StatsSummary:
    total_users: int = 0
    active: int = 0
    disabled: int = 0
    limited: int = 0
    expired: int = 0
    on_hold: int = 0
    unlimited_volume: int = 0
    volume_limited: int = 0
    real_online: int = 0
    offline_inactive: int = 0
    total_used_traffic: int = 0
    configured_connections: int = 0
    real_active_connections: int = 0
    by_status: dict[str, int] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "total_users": self.total_users,
            "active": self.active,
            "disabled": self.disabled,
            "limited": self.limited,
            "expired": self.expired,
            "on_hold": self.on_hold,
            "unlimited_volume": self.unlimited_volume,
            "volume_limited": self.volume_limited,
            "real_online": self.real_online,
            "offline_inactive": self.offline_inactive,
            "total_used_traffic": self.total_used_traffic,
            "configured_connections": self.configured_connections,
            "real_active_connections": self.real_active_connections,
            "by_status": self.by_status,
        }


def is_unlimited_volume(user: dict) -> bool:
    dl = user.get("data_limit")
    return dl is None or dl == 0


def configured_connections_for(user: dict) -> int:
    """Count of profiles/connections defined for a user.

    Combines declared proxies (protocols) and the inbounds attached to them.
    """
    proxies = user.get("proxies") or {}
    inbounds = user.get("inbounds") or {}
    count = 0
    for proto, inbound_list in inbounds.items():
        if isinstance(inbound_list, list):
            count += len(inbound_list)
    # Fall back to proxy count when inbounds map is empty.
    if count == 0:
        count = len(proxies)
    return count


def online_count_for(user: dict) -> int:
    """Real online connection count, preferring explicit xray-derived value."""
    val = user.get("online_count")
    if val is None:
        return 0
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


def summarize_users(users: list[dict]) -> StatsSummary:
    s = StatsSummary()
    s.total_users = len(users)
    for u in users:
        status = (u.get("status") or "").lower()
        s.by_status[status] = s.by_status.get(status, 0) + 1

        if status == "active":
            s.active += 1
        elif status == "disabled":
            s.disabled += 1
        elif status == "limited":
            s.limited += 1
        elif status == "expired":
            s.expired += 1
        elif status == "on_hold":
            s.on_hold += 1

        if is_unlimited_volume(u):
            s.unlimited_volume += 1
        else:
            s.volume_limited += 1

        s.total_used_traffic += int(u.get("used_traffic") or 0)

        oc = online_count_for(u)
        s.configured_connections += configured_connections_for(u)
        s.real_active_connections += oc

        if oc > 0:
            s.real_online += 1
        elif status == "active":
            s.offline_inactive += 1

    return s


def days_left(expire: int | None) -> int | None:
    """Days until expiry given a unix timestamp; None when no expiry."""
    if not expire:
        return None
    now = datetime.now(timezone.utc).timestamp()
    delta = (expire - now) / 86400
    return int(delta // 1) if delta >= 0 else int(delta)
