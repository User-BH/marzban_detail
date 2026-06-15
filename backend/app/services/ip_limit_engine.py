"""IP-limit detection state machine.

The decision logic is split into a pure function (`decide`) so it can be unit
tested without a database, Marzban, or Telegram. The orchestrator applies the
decision's side effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum


class Decision(str, Enum):
    NONE = "none"
    WARN = "warn"
    BLOCK = "block"
    UNBLOCK = "unblock"
    PERMANENT_BLOCK = "permanent_block"


@dataclass
class ServiceState:
    unique_ip_count: int
    allowed_users: int | None
    enabled: bool
    whitelisted: bool
    warning_sent_at: datetime | None
    blocked_until: datetime | None
    violation_count: int


@dataclass
class PolicyConfig:
    enabled: bool = False
    warning_grace_minutes: int = 5
    temporary_block_minutes: int = 30
    max_violations_before_permanent_block: int = 10
    action_on_violation: str = "warn_then_block"
    unblock_automatically: bool = True


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def is_violating(state: ServiceState) -> bool:
    """True when current unique IPs exceed the allowed count."""
    if state.allowed_users is None or state.allowed_users <= 0:
        return False
    return state.unique_ip_count > state.allowed_users


def decide(state: ServiceState, cfg: PolicyConfig, now: datetime | None = None) -> Decision:
    """Pure decision: given current state + config, what should happen now?"""
    now = now or datetime.now(timezone.utc)
    blocked_until = _aware(state.blocked_until)
    warning_sent_at = _aware(state.warning_sent_at)

    # --- Handle existing block first ---
    if blocked_until is not None:
        if now >= blocked_until:
            if cfg.unblock_automatically:
                return Decision.UNBLOCK
            return Decision.NONE
        # Still inside block window: nothing to do.
        return Decision.NONE

    if not cfg.enabled or not state.enabled or state.whitelisted:
        return Decision.NONE

    violating = is_violating(state)
    if not violating:
        return Decision.NONE

    # Permanent-block threshold.
    if state.violation_count >= cfg.max_violations_before_permanent_block:
        return Decision.PERMANENT_BLOCK

    action = cfg.action_on_violation
    if action == "alert_only":
        # Only warn once per grace cycle.
        if warning_sent_at is None:
            return Decision.WARN
        return Decision.NONE

    if action == "block_immediately":
        return Decision.BLOCK

    # warn_then_block (default)
    if warning_sent_at is None:
        return Decision.WARN
    grace = timedelta(minutes=cfg.warning_grace_minutes)
    if now - warning_sent_at >= grace:
        return Decision.BLOCK
    return Decision.NONE


def block_until(cfg: PolicyConfig, now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now + timedelta(minutes=cfg.temporary_block_minutes)
