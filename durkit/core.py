"""Core duration parser (human, ISO 8601, clock), formatter and arithmetic."""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

_UNIT_NS: Dict[str, int] = {
    "ns": 1,
    "nanosecond": 1,
    "nanoseconds": 1,
    "us": 1_000,
    "µs": 1_000,
    "microsecond": 1_000,
    "microseconds": 1_000,
    "ms": 1_000_000,
    "millisecond": 1_000_000,
    "milliseconds": 1_000_000,
    "s": 1_000_000_000,
    "sec": 1_000_000_000,
    "secs": 1_000_000_000,
    "second": 1_000_000_000,
    "seconds": 1_000_000_000,
    "m": 60 * 1_000_000_000,
    "min": 60 * 1_000_000_000,
    "mins": 60 * 1_000_000_000,
    "minute": 60 * 1_000_000_000,
    "minutes": 60 * 1_000_000_000,
    "h": 3600 * 1_000_000_000,
    "hr": 3600 * 1_000_000_000,
    "hrs": 3600 * 1_000_000_000,
    "hour": 3600 * 1_000_000_000,
    "hours": 3600 * 1_000_000_000,
    "d": 86400 * 1_000_000_000,
    "day": 86400 * 1_000_000_000,
    "days": 86400 * 1_000_000_000,
    "w": 7 * 86400 * 1_000_000_000,
    "wk": 7 * 86400 * 1_000_000_000,
    "week": 7 * 86400 * 1_000_000_000,
    "weeks": 7 * 86400 * 1_000_000_000,
}

_ISO_RE = re.compile(
    r"^(?P<sign>[+-])?P"
    r"(?:(?P<w>\d+(?:\.\d+)?)W)?"
    r"(?:(?P<d>\d+(?:\.\d+)?)D)?"
    r"(?:T(?:(?P<h>\d+(?:\.\d+)?)H)?(?:(?P<m>\d+(?:\.\d+)?)M)?(?:(?P<s>\d+(?:\.\d+)?)S)?)?$",
    re.IGNORECASE,
)

_CLOCK_RE = re.compile(
    r"^(?P<sign>[+-])?(?:(?P<h>\d+):)?(?P<m>\d{1,2}):(?P<s>\d{1,2}(?:\.\d+)?)$"
)

_TOKEN_RE = re.compile(r"(?P<val>\d+(?:\.\d+)?)\s*(?P<unit>[a-zA-Zµ]+)")


class DurKitError(ValueError):
    """Raised when a duration string or expression is invalid."""


def parse_duration(raw: str) -> int:
    """Parse a human, ISO 8601, or HH:MM:SS duration into exact integer nanoseconds."""
    text = raw.strip()
    if not text:
        raise DurKitError("Empty duration")

    # 1. ISO 8601 (e.g. PT1H30M, P2DT4H)
    m_iso = _ISO_RE.match(text)
    if m_iso and any(m_iso.group(k) for k in ("w", "d", "h", "m", "s")):
        sign = -1 if m_iso.group("sign") == "-" else 1
        total = 0.0
        for k in ("w", "d", "h", "m", "s"):
            if m_iso.group(k):
                total += float(m_iso.group(k)) * _UNIT_NS[k]
        return sign * int(round(total))

    # 2. Clock timestamp (HH:MM:SS.mmm or MM:SS)
    m_clk = _CLOCK_RE.match(text)
    if m_clk:
        sign = -1 if m_clk.group("sign") == "-" else 1
        hours = int(m_clk.group("h")) if m_clk.group("h") else 0
        mins = int(m_clk.group("m"))
        secs = float(m_clk.group("s"))
        total = hours * _UNIT_NS["h"] + mins * _UNIT_NS["m"] + secs * _UNIT_NS["s"]
        return sign * int(round(total))

    # 3. Bare numeric seconds
    if re.match(r"^[+-]?\d+(?:\.\d+)?$", text):
        return int(round(float(text) * _UNIT_NS["s"]))

    # 4. Human compound duration (e.g. "-1h 30m 250ms")
    sign = 1
    body = text
    if body.startswith("-"):
        sign = -1
        body = body[1:].strip()
    elif body.startswith("+"):
        body = body[1:].strip()

    pos = 0
    total = 0.0
    found = False
    for m in _TOKEN_RE.finditer(body):
        gap = body[pos : m.start()].strip(" ,")
        if gap:
            raise DurKitError(f"Unexpected token '{gap}' in duration '{raw}'")
        unit = m.group("unit").lower()
        if unit not in _UNIT_NS:
            raise DurKitError(f"Unknown duration unit '{m.group('unit')}'")
        total += float(m.group("val")) * _UNIT_NS[unit]
        pos = m.end()
        found = True

    tail = body[pos:].strip(" ,")
    if not found or tail:
        raise DurKitError(f"Invalid duration '{raw}'")
    return sign * int(round(total))


def format_human(ns: int, *, compact: bool = False) -> str:
    if ns == 0:
        return "0s"
    sign = "-" if ns < 0 else ""
    rem = abs(ns)
    parts: List[str] = []
    for unit, scale in (("d", _UNIT_NS["d"]), ("h", _UNIT_NS["h"]), ("m", _UNIT_NS["m"]), ("s", _UNIT_NS["s"]), ("ms", _UNIT_NS["ms"]), ("us", _UNIT_NS["us"]), ("ns", 1)):
        qty, rem = divmod(rem, scale)
        if qty:
            parts.append(f"{qty}{unit}")
    sep = "" if compact else " "
    return sign + sep.join(parts)


def format_iso8601(ns: int) -> str:
    if ns == 0:
        return "PT0S"
    sign = "-" if ns < 0 else ""
    rem = abs(ns)
    days, rem = divmod(rem, _UNIT_NS["d"])
    hours, rem = divmod(rem, _UNIT_NS["h"])
    mins, rem = divmod(rem, _UNIT_NS["m"])
    secs = rem / _UNIT_NS["s"]

    date_part = f"{days}D" if days else ""
    time_parts: List[str] = []
    if hours:
        time_parts.append(f"{hours}H")
    if mins:
        time_parts.append(f"{mins}M")
    if secs or not (days or hours or mins):
        sec_str = f"{secs:.9f}".rstrip("0").rstrip(".") if rem % _UNIT_NS["s"] else str(int(secs))
        time_parts.append(f"{sec_str}S")
    time_part = ("T" + "".join(time_parts)) if time_parts else ""
    return f"{sign}P{date_part}{time_part}"


def format_clock(ns: int) -> str:
    sign = "-" if ns < 0 else ""
    rem = abs(ns)
    hours, rem = divmod(rem, _UNIT_NS["h"])
    mins, rem = divmod(rem, _UNIT_NS["m"])
    secs, sub_ns = divmod(rem, _UNIT_NS["s"])
    if sub_ns == 0:
        return f"{sign}{hours:02d}:{mins:02d}:{secs:02d}"
    ms_frac = f"{sub_ns / _UNIT_NS['s']:.6f}"[1:].rstrip("0")
    return f"{sign}{hours:02d}:{mins:02d}:{secs:02d}{ms_frac}"


def to_unit(ns: int, target: str) -> str:
    key = target.strip().lower()
    if key == "human":
        return format_human(ns)
    if key == "compact":
        return format_human(ns, compact=True)
    if key == "iso":
        return format_iso8601(ns)
    if key == "clock":
        return format_clock(ns)
    if key not in _UNIT_NS:
        raise DurKitError(f"Unknown target format/unit '{target}'")
    val = ns / _UNIT_NS[key]
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.6f}".rstrip("0").rstrip(".")


def eval_duration_expr(expr: str) -> int:
    """Evaluate '+' and '-' chains of durations, e.g. '1h30m + 45m - 10s'."""
    text = expr.strip()
    if not text:
        raise DurKitError("Empty expression")
    # Split on ' + ' or ' - ' (also allowing operators adjacent to terms when preceded by unit/digit)
    tokens: List[Tuple[int, str]] = []
    cur_sign = 1
    parts = re.split(r"\s+([+-])\s+", text)
    if not parts:
        raise DurKitError(f"Invalid expression '{expr}'")
    idx = 0
    while idx < len(parts):
        tok = parts[idx].strip()
        if idx % 2 == 1:
            cur_sign = 1 if tok == "+" else -1
        else:
            if not tok:
                raise DurKitError(f"Missing term in expression '{expr}'")
            tokens.append((cur_sign, tok))
        idx += 1
    return sum(sign * parse_duration(term) for sign, term in tokens)
