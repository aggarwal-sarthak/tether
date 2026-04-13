from __future__ import annotations

import re

# Matches patterns like "1h30m", "2d", "90s"
_FLEXIBLE_PATTERN = re.compile(r"(\d+)([smhd])")

# Matches strict hour/minute/second format like "1h30m", "90s", or bare digit
_STRICT_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$")

_MULTIPLIERS: dict[str, int] = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
}


def parse_duration_strict(duration: str) -> int:
    """Parse a duration string like '1h30m', '2d', '90s' into total seconds.

    Raises ValueError if the format is invalid or the total is zero.
    Used by: remind.py
    """
    pairs = _FLEXIBLE_PATTERN.findall(duration.lower())
    if not pairs:
        raise ValueError("Invalid duration format. Use combinations like 1h30m, 2d, 90s.")

    total = sum(int(value) * _MULTIPLIERS[unit] for value, unit in pairs)

    if total <= 0:
        raise ValueError("Duration must be greater than zero.")

    return total


def parse_duration_lenient(value: str) -> int | None:
    """Parse a duration string or bare integer into seconds.

    Returns None if the format is unrecognised.
    Used by: slowmode.py
    """
    if value.isdigit():
        return int(value)

    match = _STRICT_PATTERN.fullmatch(value.lower())
    if not match:
        return None

    hours, minutes, seconds = match.groups()
    total = 0
    if hours:
        total += int(hours) * 3600
    if minutes:
        total += int(minutes) * 60
    if seconds:
        total += int(seconds)

    return total or None
