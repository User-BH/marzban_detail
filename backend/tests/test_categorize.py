from app.utils import categorize


def _user(**kw):
    base = {
        "username": "1.svc",
        "status": "active",
        "data_limit": 0,
        "used_traffic": 0,
        "online_count": 0,
        "proxies": {},
        "inbounds": {},
    }
    base.update(kw)
    return base


def test_unlimited_vs_volume_limited():
    assert categorize.is_unlimited_volume(_user(data_limit=0)) is True
    assert categorize.is_unlimited_volume(_user(data_limit=None)) is True
    assert categorize.is_unlimited_volume(_user(data_limit=100)) is False


def test_summarize_counts_statuses_and_volume():
    users = [
        _user(status="active", data_limit=0, online_count=2),
        _user(status="active", data_limit=1000, online_count=0),
        _user(status="disabled", data_limit=1000),
        _user(status="limited", data_limit=1000),
        _user(status="expired", data_limit=0),
        _user(status="on_hold", data_limit=0),
    ]
    s = categorize.summarize_users(users)
    assert s.total_users == 6
    assert s.active == 2
    assert s.disabled == 1
    assert s.limited == 1
    assert s.expired == 1
    assert s.on_hold == 1
    assert s.unlimited_volume == 3
    assert s.volume_limited == 3
    # one active user has online_count>0 -> real_online; the other active is offline
    assert s.real_online == 1
    assert s.offline_inactive == 1


def test_configured_connections_counts_inbounds():
    u = _user(inbounds={"vless": ["a", "b"], "vmess": ["c"]})
    assert categorize.configured_connections_for(u) == 3


def test_configured_connections_falls_back_to_proxies():
    u = _user(proxies={"vless": {}, "trojan": {}}, inbounds={})
    assert categorize.configured_connections_for(u) == 2
