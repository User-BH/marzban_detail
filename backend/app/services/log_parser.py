"""Parse Xray/Marzban access log lines and Marzban user `note` metadata.

Example log line:
  2026/05/28 00:09:17.622686 from 10.100.100.1:47758 accepted \
      tcp:149.154.167.223:443 [Netherlands >> DIRECT] email: 1752.hfZQWq
"""

from __future__ import annotations

import ipaddress
import json
import re
from dataclasses import dataclass

# Default, overridable patterns. Each is compiled lazily by LogParser.
DEFAULT_PATTERNS = {
    # source ip:port after "from "
    "source": r"from\s+(?P<ip>[\d\.a-fA-F:]+):(?P<port>\d+)",
    # destination after "accepted proto:host:port"
    "destination": r"accepted\s+(?P<proto>\w+):(?P<dhost>[^\s:]+):(?P<dport>\d+)",
    # route info inside [A >> B]
    "route": r"\[(?P<route>[^\]]+)\]",
    # email: VALUE  (value runs until whitespace or end of line)
    "email": r"email:\s*(?P<email>\S+)",
    # leading timestamp
    "timestamp": r"^(?P<ts>\d{4}/\d{2}/\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?)",
}


@dataclass
class ParsedLogLine:
    raw: str
    source_ip: str | None = None
    source_port: int | None = None
    destination_host: str | None = None
    destination_port: int | None = None
    route: str | None = None
    email: str | None = None
    service_name: str | None = None
    timestamp: str | None = None

    def as_dict(self) -> dict:
        return {
            "source_ip": self.source_ip,
            "source_port": self.source_port,
            "destination_host": self.destination_host,
            "destination_port": self.destination_port,
            "route": self.route,
            "email": self.email,
            "service_name": self.service_name,
            "timestamp": self.timestamp,
        }


def service_name_from_email(email: str | None) -> str | None:
    """Marzban xray email is typically `<id>.<name>`; return the name part.

    Falls back to the whole email when it does not match the prefixed pattern,
    so a different email scheme does not crash the parser.
    """
    if not email:
        return None
    # Pattern: numeric prefix + dot + remainder -> remainder is the service name.
    m = re.match(r"^\d+\.(?P<name>.+)$", email)
    if m:
        return m.group("name")
    return email


class LogParser:
    def __init__(self, patterns: dict[str, str] | None = None) -> None:
        merged = dict(DEFAULT_PATTERNS)
        if patterns:
            merged.update({k: v for k, v in patterns.items() if v})
        self._compiled: dict[str, re.Pattern] = {}
        for key, pat in merged.items():
            try:
                self._compiled[key] = re.compile(pat)
            except re.error:
                # Bad custom pattern: fall back to default to avoid crashing.
                self._compiled[key] = re.compile(DEFAULT_PATTERNS[key])

    def parse(self, line: str) -> ParsedLogLine:
        result = ParsedLogLine(raw=line)
        try:
            if m := self._compiled["source"].search(line):
                result.source_ip = m.group("ip")
                result.source_port = int(m.group("port"))
            if m := self._compiled["destination"].search(line):
                result.destination_host = m.group("dhost")
                result.destination_port = int(m.group("dport"))
            if m := self._compiled["route"].search(line):
                result.route = m.group("route")
            if m := self._compiled["email"].search(line):
                result.email = m.group("email")
                result.service_name = service_name_from_email(result.email)
            if m := self._compiled["timestamp"].search(line):
                result.timestamp = m.group("ts")
        except Exception:
            # Never let a single malformed line break the stream.
            pass
        return result


def is_private_ip(ip: str | None) -> bool:
    """True for private/internal addresses that should not count as user IPs."""
    if not ip:
        return True
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
    )


@dataclass
class ServiceNote:
    name: str | None = None
    telegram_id: int | None = None
    allowed_users: int | None = None
    valid: bool = False
    error: str | None = None


def parse_note(note: str | None) -> ServiceNote:
    """Parse the JSON embedded in a Marzban user `note`.

    Expected shape: {"name": "hfZQWq", "id": 5080363169, "user": 1}
    Tolerant of surrounding text and invalid JSON.
    """
    if not note or not note.strip():
        return ServiceNote(error="empty_note")

    candidate = note.strip()
    # Extract first {...} block if note has extra surrounding text.
    if not candidate.startswith("{"):
        m = re.search(r"\{.*\}", candidate, re.DOTALL)
        if m:
            candidate = m.group(0)

    try:
        data = json.loads(candidate)
    except (json.JSONDecodeError, ValueError) as exc:
        return ServiceNote(error=f"invalid_json: {exc}")

    if not isinstance(data, dict):
        return ServiceNote(error="note_not_object")

    name = data.get("name")
    telegram_id = data.get("id")
    allowed = data.get("user")

    note_obj = ServiceNote(
        name=str(name) if name is not None else None,
        telegram_id=int(telegram_id) if isinstance(telegram_id, (int, float)) else None,
        allowed_users=int(allowed) if isinstance(allowed, (int, float)) else None,
        valid=True,
    )
    return note_obj
