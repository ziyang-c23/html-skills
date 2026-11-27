"""Tests for skills/html-style/scripts/datafill.py (standard library only).

    python3 tests/datafill_test.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "html-style" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import datafill  # noqa: E402

DATA = {"ch": {"n1": 10, "mean": 5.0, "ratio": 0.125, "big": 1234567, "rows": [{"v": 3}, {"v": 4}], "odd": 2.675,
               "huge": 12345.0, "tiny": -0.004, "kb": 1234.0},
        "cost": {"bytes": 261759}, "when": "2026-11-24T18:44:33Z", "table": "<tr><td>1</td></tr>", "nan": float("nan"),
        "label": "a < b"}


class Fill(unittest.TestCase):
    def test_formats(self):
        # rounding is half away from zero on the value as written (its shortest repr): 12.5% → 13%, 2.675 → 2.68
        cases = [("ch.n1", None, "10"), ("ch.mean", None, "5"), ("ch.ratio", "pct1", "12.5%"), ("ch.ratio", "pct", "13%"),
                 ("ch.mean", "f2", "5.00"), ("ch.odd", "f2", "2.68"), ("ch.tiny", "f2", "0.00"), ("ch.big", "thousands", "1,234,567"),
                 ("ch.kb", "thousands", "1,234"), ("ch.odd", "thousands", "2.68"), ("cost.bytes", "bytes-kb", "255.6 KB"),
                 ("ch.ratio", "sig3", "0.125"), ("ch.huge", "sig3", "12300"), ("ch.rows.1.v", "int", "4"), ("label", None, "a &lt; b")]
        for key, fmt, want in cases:
            f = f' data-format="{fmt}"' if fmt else ""
            out, _ = datafill.fill(f'<span data-value="{key}"{f}>?</span>', DATA)
            self.assertEqual(out, f'<span data-value="{key}"{f}>{want}</span>', (key, fmt))

    def test_value_and_datetime_attributes_get_the_raw_value(self):
        out, _ = datafill.fill('<data data-value="cost.bytes" data-format="bytes-kb" value="0">x</data>', DATA)
        self.assertEqual(out, '<data data-value="cost.bytes" data-format="bytes-kb" value="261759">255.6 KB</data>')
        out, _ = datafill.fill('<time data-value="when" datetime="">x</time>', DATA)
        self.assertEqual(out, '<time data-value="when" datetime="2026-11-24T18:44:33Z">2026-11-24T18:44:33Z</time>')

    def test_html_blocks_and_other_attributes_kept(self):
        out, changed = datafill.fill('<tbody class="t" data-html="table" id="x">old</tbody>', DATA)
        self.assertEqual(out, '<tbody class="t" data-html="table" id="x"><tr><td>1</td></tr></tbody>')
        self.assertEqual(changed, ["table"])

    def test_unchanged_reports_nothing(self):
        _, changed = datafill.fill('<b data-value="ch.n1">10</b>', DATA)
        self.assertEqual(changed, [])

    def test_errors_collect_and_write_nothing(self):
        for markup, needle in [('<i data-value="ch.nope">1</i>', "no 'nope'"),
                               ('<i data-value="ch.rows.9.v">1</i>', "no '9'"),
                               ('<i data-value="label" data-format="pct1">1</i>', "needs a number"),
                               ('<i data-value="ch.n1" data-format="pct9">1</i>', "unknown data-format"),
                               ('<i data-value="nan" data-format="f2">1</i>', "cannot be shown"),
                               ('<i data-value="ch">1</i>', "point at a single value"),
                               ('<i data-html="ch.n1">1</i>', "needs an HTML string"),
                               ('<b data-value="ch.n1"><i data-value="ch.n1">1</i></b>', "nesting"),
                               ('<b data-value="ch.n1"><b data-value="ch.mean">1</b></b>', "nesting"),
                               ('<b data-value="ch.n1">1', "never closed"),
                               ('<img data-value="ch.n1" alt="">', "no content"),
                               ('<i data-value="big" data-format="f2">1</i>', "too large")]:
            with self.assertRaises(datafill.FillError) as cm:
                datafill.fill(markup, {**DATA, "big": 1e30})
            self.assertIn(needle, str(cm.exception), markup)

    def test_tags_are_scanned_not_guessed(self):
        # an attribute value may hold ">" and quotes; the end tag is the matching one, not the first of its name
        out, _ = datafill.fill('<span title="a > b" data-value="ch.n1" class=\'x\'>?</span>', DATA)
        self.assertEqual(out, '<span title="a > b" data-value="ch.n1" class=\'x\'>10</span>')
        out, _ = datafill.fill('<span data-value="ch.n1"><span class="u">old</span> text</span><span>after</span>', DATA)
        self.assertEqual(out, '<span data-value="ch.n1">10</span><span>after</span>')

    def test_attribute_values_are_literal(self):
        out, _ = datafill.fill('<data data-value="p" value="">x</data>', {"p": "C:\\1 \\g<0> & \"q\""})
        self.assertEqual(out, '<data data-value="p" value="C:\\1 \\g&lt;0&gt; &amp; &quot;q&quot;">C:\\1 \\g&lt;0&gt; &amp; "q"</data>')

    def test_flat_key_with_dots_wins(self):
        out, _ = datafill.fill('<i data-value="ch.n1">x</i>', {"ch.n1": "7", "ch": {"n1": 1}})
        self.assertEqual(out, '<i data-value="ch.n1">7</i>')

    def test_keys(self):
        self.assertEqual(datafill.keys('<a data-value="x.y">1</a> <b data-html="t">2</b>'), ["x.y", "t"])


class Check(unittest.TestCase):
    D = {"a": 20, "b": 180, "neg": -1, "half": 0.5, "w": "1/4", "ratio": 0.125}

    def test_values_in_tex_and_text(self):
        ok = ('<span data-tex="10\\times 2 = 20" data-check="a"></span>'
              '<p data-check="b neg">总和 180，差 −1。</p>'
              '<span data-tex="w_1 = 10/40 = 1/4" data-check="w"></span>'
              '<b data-check="ratio" data-format="pct1">12.5%</b>')
        self.assertEqual(datafill.verify(ok, self.D), [])
        out, changed = datafill.fill(ok, self.D)                        # checks never write
        self.assertEqual((out, changed), (ok, []))

    def test_whole_number_tokens_only(self):
        for markup in ['<p data-check="a">200</p>', '<p data-check="a">2.0</p>', '<p data-check="a">x^20</p>',
                       '<p data-check="half">10.5</p>', '<span data-tex="x_20" data-check="a"></span>']:
            self.assertTrue(datafill.verify(markup, self.D), markup)

    def test_mismatch_stops_fill(self):
        with self.assertRaises(datafill.FillError) as cm:
            datafill.fill('<p data-check="a">21</p><b data-value="b">0</b>', self.D)
        self.assertIn("'a' = 20 does not appear", str(cm.exception))

    def test_keys_include_checks(self):
        self.assertEqual(datafill.keys('<p data-check="a b">20 180</p><i data-value="neg">x</i>'), ["a", "b", "neg"])

    def test_signs(self):
        five = {"five": 5, "m5": -5}
        for markup, ok in [('<p data-check="five">−5</p>', False), ('<p data-check="five">(-5)</p>', False),
                           ('<p data-check="five">10-5</p>', True), ('<span data-tex="x - 5" data-check="five"></span>', True),
                           ('<p data-check="m5">= −5</p>', True), ('<p data-check="m5">10-5</p>', False),
                           ('<p data-check="five">取 1-5 之间</p>', True)]:
            self.assertEqual(datafill.verify(markup, five) == [], ok, markup)

    def test_tex_percent(self):
        self.assertEqual(datafill.verify('<span data-tex="r = 12.5\\%" data-check="ratio" data-format="pct1"></span>', self.D), [])


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / "datafill.py"), *args], capture_output=True, text=True)

    def test_fill_check_list(self):
        with tempfile.TemporaryDirectory() as d:
            page, data = Path(d, "p.src.html"), Path(d, "d.json")
            page.write_text('<p>均值 <span data-value="ch.mean" data-format="f1">?</span></p>', encoding="utf-8")
            data.write_text(json.dumps({"ch": {"mean": 5}}), encoding="utf-8")
            r = self.run_cli(str(page), str(data), "--check")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("STALE", r.stdout)
            self.assertIn("?", page.read_text(encoding="utf-8"))            # --check writes nothing
            self.assertEqual(self.run_cli(str(page), str(data)).returncode, 0)
            self.assertIn(">5.0<", page.read_text(encoding="utf-8"))
            self.assertEqual(self.run_cli(str(page), str(data), "--check").returncode, 0)
            self.assertEqual(self.run_cli(str(page), str(data), "--list").stdout.strip(), "ch.mean")
            data.write_text(json.dumps({"ch": {}}), encoding="utf-8")
            r = self.run_cli(str(page), str(data))
            self.assertEqual(r.returncode, 1)
            self.assertIn(">5.0<", page.read_text(encoding="utf-8"))          # a failed fill writes nothing

    def test_help_and_usage(self):
        self.assertEqual(self.run_cli("--help").returncode, 0)
        self.assertEqual(self.run_cli("only-one-arg").returncode, 2)


if __name__ == "__main__":
    unittest.main()
