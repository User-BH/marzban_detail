from app.utils import formatting


def test_human_bytes():
    assert formatting.human_bytes(0) == "0 B"
    assert formatting.human_bytes(512) == "512 B"
    assert formatting.human_bytes(1024) == "1.00 KB"
    assert formatting.human_bytes(1024 ** 3) == "1.00 GB"


def test_usage_percent_unlimited_returns_none():
    assert formatting.usage_percent(500, 0) is None
    assert formatting.usage_percent(500, None) is None


def test_usage_percent_value_and_cap():
    assert formatting.usage_percent(50, 100) == 50.0
    assert formatting.usage_percent(150, 100) == 100.0


def test_remaining_traffic():
    assert formatting.remaining_traffic(30, 100) == 70
    assert formatting.remaining_traffic(150, 100) == 0
    assert formatting.remaining_traffic(30, 0) is None


def test_is_unlimited():
    assert formatting.is_unlimited(0) is True
    assert formatting.is_unlimited(None) is True
    assert formatting.is_unlimited(10) is False
