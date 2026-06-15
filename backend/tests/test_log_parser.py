from app.services.log_parser import (
    LogParser,
    is_private_ip,
    parse_note,
    service_name_from_email,
)

SAMPLE = (
    "2026/05/28 00:09:17.622686 from 10.100.100.1:47758 accepted "
    "tcp:149.154.167.223:443 [Netherlands >> DIRECT] email: 1752.hfZQWq"
)
PUBLIC_SAMPLE = (
    "2026/05/28 00:09:17.622686 from 2.180.29.76:47758 accepted "
    "tcp:149.154.167.223:443 [Netherlands >> DIRECT] email: 1752.hfZQWq"
)


def test_parse_basic_fields():
    p = LogParser().parse(SAMPLE)
    assert p.source_ip == "10.100.100.1"
    assert p.source_port == 47758
    assert p.destination_host == "149.154.167.223"
    assert p.destination_port == 443
    assert p.route == "Netherlands >> DIRECT"
    assert p.email == "1752.hfZQWq"
    assert p.service_name == "hfZQWq"
    assert p.timestamp.startswith("2026/05/28")


def test_service_name_from_email_variants():
    assert service_name_from_email("1752.hfZQWq") == "hfZQWq"
    assert service_name_from_email("plainname") == "plainname"
    assert service_name_from_email(None) is None


def test_private_ip_detection():
    assert is_private_ip("10.100.100.1") is True
    assert is_private_ip("192.168.1.5") is True
    assert is_private_ip("127.0.0.1") is True
    assert is_private_ip("2.180.29.76") is False
    assert is_private_ip("garbage") is True


def test_parser_does_not_crash_on_garbage():
    p = LogParser().parse("totally unrelated line with no fields")
    assert p.source_ip is None
    assert p.email is None


def test_bad_custom_pattern_falls_back():
    p = LogParser({"email": "([unclosed"}).parse(SAMPLE)
    assert p.email == "1752.hfZQWq"


def test_parse_note_valid():
    note = parse_note('{"name": "hfZQWq", "id": 5080363169, "user": 1}')
    assert note.valid is True
    assert note.name == "hfZQWq"
    assert note.telegram_id == 5080363169
    assert note.allowed_users == 1


def test_parse_note_with_surrounding_text():
    note = parse_note('service info {"name": "x", "id": 5, "user": 2} extra')
    assert note.valid is True
    assert note.name == "x"
    assert note.allowed_users == 2


def test_parse_note_invalid_does_not_crash():
    note = parse_note("not json at all")
    assert note.valid is False
    assert note.error is not None


def test_parse_note_empty():
    assert parse_note("").valid is False
    assert parse_note(None).valid is False
