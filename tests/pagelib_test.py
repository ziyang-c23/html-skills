"""Tests for skills/html-style/scripts/pagelib.py (standard library only).

    python3 tests/pagelib_test.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "html-style" / "scripts"))
import pagelib  # noqa: E402

HTML = """<!doctype html><html><head><title>t</title><style>.x{}</style></head><body>
<main id="main" class="hs-article">
  <h1>标题</h1>
  <section id="a"><h2 id="a-h">甲</h2>
    <div class="hs-block x" data-kind="definition"><h3>块</h3><p>定义<br>文字</p></div>
    <p>段落 <span class="hs-claim" data-claim="measured">实测</span></p>
    <img src="a.png" alt="图">
    <ul><li>一<li>二</ul>
  </section>
  <section id="b"><h2 id="b-h">乙</h2><p>无结束标签
  </section>
</main></body></html>"""


class PageLib(unittest.TestCase):
    def setUp(self):
        self.doc = pagelib.parse(HTML)

    def test_tag_id_class_attr(self):
        self.assertEqual([n.get("id") for n in self.doc.select("h2")], ["a-h", "b-h"])
        self.assertEqual(self.doc.select_one("#b").tag, "section")
        self.assertEqual(len(self.doc.select(".hs-block")), 1)
        self.assertEqual(len(self.doc.select("div.hs-block.x[data-kind=definition]")), 1)
        self.assertEqual(len(self.doc.select("[data-kind~=definition]")), 1)
        self.assertEqual(len(self.doc.select("[data-claim^=meas]")), 1)
        self.assertEqual(len(self.doc.select("[data-kind=theorem]")), 0)

    def test_combinators_and_lists(self):
        self.assertEqual(len(self.doc.select("main h3")), 1)
        self.assertEqual(len(self.doc.select("section > h3")), 0)
        self.assertEqual(len(self.doc.select(".hs-block > h3")), 1)
        self.assertEqual(len(self.doc.select("h2, h3")), 3)

    def test_text_and_lines(self):
        self.assertEqual(self.doc.select_one(".hs-block p").text(), "定义文字")
        self.assertEqual(self.doc.select_one("head").text(), "t")   # style excluded
        self.assertEqual(self.doc.select_one("#b-h").line, 10)

    def test_void_and_recovery(self):
        img = self.doc.select_one("img")
        self.assertEqual(img.children, [])
        self.assertEqual(self.doc.select_one("#b").closest("main").get("id"), "main")
        self.assertTrue(self.doc.select_one("#b-h").matches("section > h2"))

    def test_unsupported_selector(self):
        with self.assertRaises(ValueError):
            self.doc.select("a:hover")

    def test_report(self):
        import io
        r = pagelib.Report("t")
        r.error(self.doc.select_one("h1"), "x/y", "bad")
        r.warning(None, "x/z", "meh")
        buf = io.StringIO()
        self.assertEqual(r.finish("p.html", buf), 1)
        self.assertIn("FAIL — 1 error(s), 1 warning(s)", buf.getvalue())
        self.assertEqual(pagelib.Report("t").finish("p.html", io.StringIO()), 0)


if __name__ == "__main__":
    unittest.main()
