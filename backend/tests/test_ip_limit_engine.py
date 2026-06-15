from datetime import datetime, timedelta, timezone

from app.services.ip_limit_engine import (
    Decision,
    PolicyConfig,
    ServiceState,
    decide,
    is_violating,
)


def _state(**kw):
    base = dict(
        unique_ip_count=0, allowed_users=1, enabled=True, whitelisted=False,
        warning_sent_at=None, blocked_until=None, violation_count=0,
    )
    base.update(kw)
    return ServiceState(**base)


def test_no_violation_when_within_limit():
    assert is_violating(_state(unique_ip_count=1, allowed_users=1)) is False
    assert decide(_state(unique_ip_count=1), PolicyConfig(enabled=True)) == Decision.NONE


def test_violation_when_over_limit():
    assert is_violating(_state(unique_ip_count=3, allowed_users=2)) is True


def test_warn_then_block_flow():
    cfg = PolicyConfig(enabled=True, warning_grace_minutes=5, action_on_violation="warn_then_block")
    now = datetime(2026, 5, 28, 0, 0, tzinfo=timezone.utc)
    # First time over limit -> warn
    st = _state(unique_ip_count=3, allowed_users=1)
    assert decide(st, cfg, now) == Decision.WARN
    # Warning sent recently, still in grace -> none
    st = _state(unique_ip_count=3, allowed_users=1, warning_sent_at=now - timedelta(minutes=2))
    assert decide(st, cfg, now) == Decision.NONE
    # Grace elapsed, still violating -> block
    st = _state(unique_ip_count=3, allowed_users=1, warning_sent_at=now - timedelta(minutes=6))
    assert decide(st, cfg, now) == Decision.BLOCK


def test_block_immediately():
    cfg = PolicyConfig(enabled=True, action_on_violation="block_immediately")
    st = _state(unique_ip_count=5, allowed_users=1)
    assert decide(st, cfg) == Decision.BLOCK


def test_alert_only_warns_once():
    cfg = PolicyConfig(enabled=True, action_on_violation="alert_only")
    st = _state(unique_ip_count=5, allowed_users=1)
    assert decide(st, cfg) == Decision.WARN
    st = _state(unique_ip_count=5, allowed_users=1, warning_sent_at=datetime.now(timezone.utc))
    assert decide(st, cfg) == Decision.NONE


def test_auto_unblock_after_block_window():
    cfg = PolicyConfig(enabled=True, unblock_automatically=True)
    now = datetime(2026, 5, 28, 1, 0, tzinfo=timezone.utc)
    st = _state(unique_ip_count=5, allowed_users=1, blocked_until=now - timedelta(minutes=1))
    assert decide(st, cfg, now) == Decision.UNBLOCK


def test_no_unblock_when_disabled():
    cfg = PolicyConfig(enabled=True, unblock_automatically=False)
    now = datetime(2026, 5, 28, 1, 0, tzinfo=timezone.utc)
    st = _state(unique_ip_count=5, allowed_users=1, blocked_until=now - timedelta(minutes=1))
    assert decide(st, cfg, now) == Decision.NONE


def test_still_blocked_within_window():
    cfg = PolicyConfig(enabled=True)
    now = datetime(2026, 5, 28, 1, 0, tzinfo=timezone.utc)
    st = _state(unique_ip_count=5, allowed_users=1, blocked_until=now + timedelta(minutes=10))
    assert decide(st, cfg, now) == Decision.NONE


def test_permanent_block_threshold():
    cfg = PolicyConfig(enabled=True, max_violations_before_permanent_block=10)
    st = _state(unique_ip_count=5, allowed_users=1, violation_count=10)
    assert decide(st, cfg) == Decision.PERMANENT_BLOCK


def test_whitelisted_never_violates():
    cfg = PolicyConfig(enabled=True)
    st = _state(unique_ip_count=5, allowed_users=1, whitelisted=True)
    assert decide(st, cfg) == Decision.NONE


def test_disabled_policy_noop():
    cfg = PolicyConfig(enabled=False)
    st = _state(unique_ip_count=5, allowed_users=1)
    assert decide(st, cfg) == Decision.NONE
