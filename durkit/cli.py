"""Command-line interface for durkit."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import __version__
from .core import (
    DurKitError,
    eval_duration_expr,
    format_clock,
    format_human,
    format_iso8601,
    parse_duration,
    to_unit,
)


def _breakdown(ns: int) -> dict:
    return {
        "nanoseconds": ns,
        "milliseconds": ns / 1_000_000,
        "seconds": ns / 1_000_000_000,
        "human": format_human(ns),
        "iso8601": format_iso8601(ns),
        "clock": format_clock(ns),
    }


def _read_terms(positional: List[str]) -> List[str]:
    if positional:
        return positional
    if not sys.stdin.isatty():
        return [line.strip() for line in sys.stdin if line.strip()]
    return []


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="durkit",
        description="Parse, convert, add, subtract and format durations.",
    )
    parser.add_argument("--version", action="version", version=f"durkit {__version__}")
    parser.add_argument("--json", action="store_true", help="Output JSON")

    sub = parser.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="Parse and break down a duration")
    p_parse.add_argument("duration", help="Duration string (e.g. 1h30m, PT1H30M, 01:30:00)")

    p_conv = sub.add_parser("convert", help="Convert a duration to a target unit or format")
    p_conv.add_argument("duration", help="Input duration")
    p_conv.add_argument("target", help="Target unit (ns/us/ms/s/m/h/d/w) or format (human/compact/iso/clock)")

    p_calc = sub.add_parser("calc", help="Add and subtract durations (e.g. '1h30m + 45m - 10s')")
    p_calc.add_argument("expression", nargs="+", help="Duration expression")

    p_sum = sub.add_parser("sum", help="Sum durations from args or stdin")
    p_sum.add_argument("durations", nargs="*", help="Durations to sum (reads stdin if omitted)")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "parse":
            ns = parse_duration(args.duration)
            info = _breakdown(ns)
            if args.json:
                print(json.dumps(info, indent=2))
            else:
                print(f"human:   {info['human']}")
                print(f"iso8601: {info['iso8601']}")
                print(f"clock:   {info['clock']}")
                print(f"seconds: {to_unit(ns, 's')}")
                print(f"ms:      {to_unit(ns, 'ms')}")
            return 0

        if args.command == "convert":
            ns = parse_duration(args.duration)
            out = to_unit(ns, args.target)
            if args.json:
                print(json.dumps({"input": args.duration, "target": args.target, "value": out}, indent=2))
            else:
                print(out)
            return 0

        if args.command == "calc":
            ns = eval_duration_expr(" ".join(args.expression))
            if args.json:
                print(json.dumps(_breakdown(ns), indent=2))
            else:
                print(format_human(ns))
            return 0

        if args.command == "sum":
            terms = _read_terms(args.durations)
            if not terms:
                raise DurKitError("No durations provided")
            ns = sum(parse_duration(t) for t in terms)
            if args.json:
                print(json.dumps({"count": len(terms), **_breakdown(ns)}, indent=2))
            else:
                print(format_human(ns))
            return 0

    except DurKitError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
