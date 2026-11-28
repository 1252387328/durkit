"""Zero-dependency duration parser, formatter and calculator."""

from .core import (
    DurKitError,
    eval_duration_expr,
    format_clock,
    format_human,
    format_iso8601,
    parse_duration,
    to_unit,
)

__all__ = [
    "DurKitError",
    "eval_duration_expr",
    "format_clock",
    "format_human",
    "format_iso8601",
    "parse_duration",
    "to_unit",
]
__version__ = "0.1.0"
