from __future__ import annotations

_UNITS = ["B", "KB", "MB", "GB", "TB", "PB"]


def human_bytes(num: float | int | None) -> str:
    """Convert a byte count to a human-readable string."""
    if num is None:
        return "0 B"
    value = float(num)
    sign = "-" if value < 0 else ""
    value = abs(value)
    for unit in _UNITS:
        if value < 1024 or unit == _UNITS[-1]:
            if unit == "B":
                return f"{sign}{int(value)} {unit}"
            return f"{sign}{value:.2f} {unit}"
        value /= 1024
    return f"{sign}{value:.2f} PB"


def usage_percent(used: int | None, limit: int | None) -> float | None:
    """Return usage percentage, or None when the user is unlimited."""
    if not limit or limit <= 0:
        return None
    if not used or used < 0:
        used = 0
    return round(min(used / limit * 100, 100.0), 2)


def remaining_traffic(used: int | None, limit: int | None) -> int | None:
    """Remaining bytes, or None when unlimited."""
    if not limit or limit <= 0:
        return None
    return max(limit - (used or 0), 0)


def is_unlimited(limit: int | None) -> bool:
    return not limit or limit <= 0
