from datetime import datetime, timezone
import re
from typing import Dict, Optional
from src.detection.models import ParsedAuthEvent

MONTH_MAP: Dict[str, int] = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}

SYSLOG_HEADER_RE = re.compile(
    r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})\s+(\d{2}):(\d{2}):(\d{2})\s+\S+\s+sshd\[\d+\]:\s+(.*)$"
)
FAILED_PW_RE = re.compile(
    r"Failed password for (invalid user )?(\S+) from (\d{1,3}(?:\.\d{1,3}){3})\b"
)
INVALID_USER_RE = re.compile(
    r"^Invalid user (\S+) from (\d{1,3}(?:\.\d{1,3}){3})\b"
)
ACCEPTED_RE = re.compile(
    r"^Accepted \S+ for (\S+) from (\d{1,3}(?:\.\d{1,3}){3})\b"
)
ANY_IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def parse_openssh_line(line: str, year: int = 2026) -> Optional[ParsedAuthEvent]:
    """Parse a single OpenSSH syslog line into a ParsedAuthEvent, or None if unparseable."""
    header = SYSLOG_HEADER_RE.match(line.rstrip("\r\n"))
    if header is None:
        return None

    mon_str, day_s, hh_s, mm_s, ss_s, msg = header.groups()
    try:
        ts = datetime(
            year, MONTH_MAP[mon_str], int(day_s), int(hh_s), int(mm_s), int(ss_s), tzinfo=timezone.utc
        ).timestamp()
    except ValueError:
        return None

    if m := FAILED_PW_RE.search(msg):
        return ParsedAuthEvent(ts, "failed_password", m.group(2), m.group(3), line.rstrip("\r\n"), is_invalid_user=bool(m.group(1)))
    if m := INVALID_USER_RE.match(msg):
        return ParsedAuthEvent(ts, "invalid_user", m.group(1), m.group(2), line.rstrip("\r\n"))
    if m := ACCEPTED_RE.match(msg):
        return ParsedAuthEvent(ts, "accepted", m.group(1), m.group(2), line.rstrip("\r\n"))

    ip_match = ANY_IP_RE.search(msg)
    return ParsedAuthEvent(ts, "other", "", ip_match.group(1) if ip_match else "", line.rstrip("\r\n"))
