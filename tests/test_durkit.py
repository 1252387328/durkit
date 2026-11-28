import io
import json
import unittest
from contextlib import redirect_stdout

from durkit.cli import main
from durkit.core import (
    DurKitError,
    eval_duration_expr,
    format_clock,
    format_human,
    format_iso8601,
    parse_duration,
    to_unit,
)


class TestDurKit(unittest.TestCase):
    def test_parse_formats(self) -> None:
        self.assertEqual(parse_duration("1h30m20s"), 5420 * 1_000_000_000)
        self.assertEqual(parse_duration("PT1H30M20S"), 5420 * 1_000_000_000)
        self.assertEqual(parse_duration("01:30:20"), 5420 * 1_000_000_000)
        self.assertEqual(parse_duration("250ms"), 250_000_000)
        self.assertEqual(parse_duration("-15s"), -15_000_000_000)

    def test_formatting_and_conversion(self) -> None:
        ns = parse_duration("1d 2h 3m 4.5s")
        self.assertEqual(format_human(ns), "1d 2h 3m 4s 500ms")
        self.assertEqual(format_iso8601(ns), "P1DT2H3M4.5S")
        self.assertEqual(format_clock(parse_duration("2h30m20s")), "02:30:20")
        self.assertEqual(to_unit(parse_duration("2h30m"), "s"), "9000")

    def test_calc_and_errors(self) -> None:
        ns = eval_duration_expr("1h30m + 45m - 15s")
        self.assertEqual(format_human(ns), "2h 14m 45s")
        with self.assertRaises(DurKitError):
            parse_duration("12fortnights")

    def test_cli_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--json", "parse", "PT45M"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["seconds"], 2700.0)


if __name__ == "__main__":
    unittest.main()
