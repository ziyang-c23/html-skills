#!/usr/bin/env python3
"""Edge cases of skills/html-style/scripts/export.py, checked against tests/export-fixtures/ (standard library only).

    python3 tests/export_test.py          # or: python3 -m unittest tests/export_test.py -v

Each case states what a browser would load from the fixture and checks that the export carries it
inline, leaves inert text alone (comments, <textarea>, strings inside inline scripts) and refuses
what a single file cannot hold. The browser half — opening the exports with the network blocked —
is in tests/audit.mjs (--only export).
"""
import base64
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOT = REPO / "skills" / "html-style"
FIX = REPO / "tests" / "export-fixtures"
sys.path.insert(0, str(ROOT / "scripts"))
import export  # noqa: E402


def data_uri(path):
    return base64.b64encode((FIX / path).read_bytes()).decode("ascii")


class FixtureExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.ex = export.export_page(FIX / "page.html")
        assert not cls.ex.errors, cls.ex.errors

    def test_no_resource_left(self):
        left = [r for r in export.resource_refs(self.doc) if export.classify(r[1]) in ("local", "file", "remote")]
        self.assertEqual(left, [])

    def test_attribute_syntaxes(self):
        dot, dot2, tile = data_uri("assets/img dir/dot 1.png"), data_uri("assets/img dir/dot-2x.png"), data_uri("assets/img dir/tile.png")
        self.assertIn(f'<img src = "data:image/png;base64,{dot}" alt="spaces around =">', self.doc)
        self.assertIn(f'<IMG SRC="data:image/png;base64,{dot2}" ALT=\'upper case, %-escaped\'>', self.doc)
        self.assertIn(f'<img src="data:image/png;base64,{tile}" alt=unquoted>', self.doc)
        self.assertIn("<p title='a \"quoted\" value' data-x=1>", self.doc)       # untouched tags keep their bytes

    def test_comments_and_rcdata_are_inert(self):
        self.assertIn('<!-- <link rel="stylesheet" href="assets/css/commented-out.css"> '
                      '<script src="assets/js/commented-out.js"></script> -->', self.doc)
        self.assertIn('<textarea><img src="assets/img dir/missing-in-textarea.png"></textarea>', self.doc)
        self.assertIn("var inlineText = \"<img src='assets/img dir/missing-in-js.png'>\"", self.doc)

    def test_abrupt_comment_closes_at_once(self):
        # '<!-->' is a complete comment, so the <img> after it is a real element and must be inlined.
        self.assertIn(f'<!--><img src="data:image/png;base64,{data_uri("assets/img dir/after-abrupt-comment.png")}"', self.doc)

    def test_stylesheet_imports_keep_their_conditions(self):
        css = self.doc
        self.assertIn("@layer base, parts, late;", css)
        self.assertRegex(css, r"@layer base \{\s*@font-face")
        self.assertRegex(css, r"@media screen and \(min-width: 480px\) \{\s*@supports \(display: grid\) \{\s*@layer parts \{\s*\.b \{")
        self.assertRegex(css, r"@media print \{\s*\.c \{ display: none; \}")
        self.assertRegex(css, r"@layer \{\s*\.d \{ background: url\(\"data:image/png;base64,")
        self.assertNotIn("late.css", css)
        self.assertTrue(any("late.css" in n for n in self.ex.notes))

    def test_css_urls_resolve_against_the_sheet(self):
        self.assertIn(f'.main {{ background: url("data:image/png;base64,{data_uri("assets/img dir/bg.png")}#frag") no-repeat; }}', self.doc)
        self.assertIn(f'image-set("data:image/png;base64,{data_uri("assets/img dir/dot 1.png")}" 1x, '
                      f'url("data:image/png;base64,{data_uri("assets/img dir/dot-2x.png")}") 2x)', self.doc)
        self.assertIn(f'src: url("data:font/woff2;base64,{data_uri("assets/fonts/test.woff2")}") format("woff2")', self.doc)

    def test_comment_marker_inside_unquoted_url(self):
        css = "a{background:url(data:image/svg+xml,%3Csvg/*x*/%3E)} /* gone */ b{c:d}"
        self.assertEqual(export.strip_comments(css), "a{background:url(data:image/svg+xml,%3Csvg/*x*/%3E)} b{c:d}")
        self.assertEqual(export.strip_comments(export.strip_comments(css)), export.strip_comments(css))

    def test_css_strings_comments_and_fragments(self):
        self.assertIn('content: "url(not-a-file.png)"', self.doc)
        self.assertIn("mask: url(#clip)", self.doc)
        self.assertIn("fill: url(#grad)", self.doc)
        self.assertNotIn("missing-in-comment", self.doc)                         # comments are stripped from inlined CSS

    def test_inline_style_attribute_and_block(self):
        bg, tile = data_uri("assets/img dir/bg.png"), data_uri("assets/img dir/tile.png")
        self.assertIn(f'style="background-image: url(&quot;data:image/png;base64,{bg}&quot;)"', self.doc)
        self.assertIn(f'.inline {{ background: url("data:image/png;base64,{tile}"); }}', self.doc)

    def test_srcset_poster_svg_icon(self):
        dot, dot2, tile = data_uri("assets/img dir/dot 1.png"), data_uri("assets/img dir/dot-2x.png"), data_uri("assets/img dir/tile.png")
        self.assertIn(f'srcset="data:image/png;base64,{dot2} 2x, data:image/png;base64,{dot} 1x"', self.doc)
        self.assertIn(f'srcset="data:image/png;base64,{dot2} 480w,data:image/png;base64,{tile} 960w"', self.doc)
        self.assertIn(f'poster="data:image/png;base64,{data_uri("assets/img dir/poster.png")}"', self.doc)
        self.assertIn(f'<image href="data:image/png;base64,{dot}"', self.doc)
        self.assertIn(f'<image xlink:href="data:image/png;base64,{tile}"', self.doc)
        self.assertIn(f'<link rel=icon href="data:image/png;base64,{data_uri("assets/img dir/icon.png")}">', self.doc)
        self.assertIn('<use href="#local-symbol"/>', self.doc)

    def test_preload_removed(self):
        self.assertNotIn('rel="preload"', self.doc)

    def test_scripts_inline_in_order_and_escaped(self):
        i_block = self.doc.index("/* assets/js/blocking.js */")
        i_body = self.doc.index("<a href=\"#top\">")
        i_def = self.doc.index("/* assets/js/deferred.js */")
        i_app = self.doc.index("/* assets/js/app.js */")
        self.assertLess(i_block, self.doc.index("</head>"))                       # classic blocking script stays put
        self.assertTrue(i_body < i_def < i_app < self.doc.index("</body>"))        # deferred scripts keep their order
        self.assertIn('var closer = "<\\/script>", opener = "\\x3C!-- <script>";', self.doc)
        self.assertIn("<script>/* assets/js/deferred.js */", self.doc)            # src, defer and async are gone
        self.assertIn("<script>/* assets/js/app.js */", self.doc)

    def test_page_links_kept(self):
        self.assertIn('<a href="other.html#part">', self.doc)
        self.assertEqual(self.ex.page_links, ["other.html#part"])

    def test_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            once = Path(d) / "once.html"
            once.write_text(self.doc, encoding="utf-8")
            twice, ex = export.export_page(once)
            self.assertEqual(ex.errors, [])
            self.assertEqual(twice, self.doc)


class NoFonts(unittest.TestCase):
    def test_font_faces_dropped(self):
        doc, ex = export.export_page(FIX / "page.html", fonts=False)
        self.assertEqual(ex.errors, [])
        self.assertNotIn("@font-face", doc)
        self.assertNotIn("font/woff2", doc)
        self.assertIn("text uses system fonts", doc)


class Refusals(unittest.TestCase):
    """What a single file cannot hold is refused; nothing is written."""

    def page(self, body, files=None):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        for name, data in (files or {}).items():
            (d / name).parent.mkdir(parents=True, exist_ok=True)
            (d / name).write_bytes(data)
        p = d / "p.html"
        p.write_text(f"<!DOCTYPE html><html><head><meta charset=utf-8><title>t</title></head><body>{body}</body></html>", encoding="utf-8")
        return p

    def errors(self, body, files=None):
        return export.export_page(self.page(body, files))[1].errors

    def test_remote(self):
        for body in ('<img src="https://example.org/a.png" alt="">', "<img src='//example.org/a.png' alt=''>",
                     '<script src="http://example.org/x.js"></script>',
                     '<div style="background:url(https://example.org/b.png)"></div>',
                     '<style>@import url("https://example.org/c.css");</style>'):
            with self.subTest(body=body):
                self.assertTrue(any("remote resource refused" in e for e in self.errors(body)))

    def test_missing_file(self):
        self.assertTrue(any("missing file" in e for e in self.errors('<img src="nope.png" alt="">')))

    def test_external_use_and_iframe(self):
        self.assertTrue(any("<use>" in e for e in self.errors('<svg><use href="sprite.svg#a"/></svg>', {"sprite.svg": b"<svg/>"})))
        self.assertTrue(any("iframe" in e for e in self.errors('<iframe src="other.html"></iframe>', {"other.html": b"x"})))

    def test_lightbox_full_size_image(self):
        png = (FIX / "assets/img dir/tile.png").read_bytes()
        p = self.page('<a class="hs-thumb" href="#" data-full="big image.png"><img src="small.png" alt=""></a>',
                      {"big image.png": png, "small.png": png})
        doc, ex = export.export_page(p)
        self.assertEqual(ex.errors, [])
        self.assertIn('data-full="data:image/png;base64,', doc)

    def test_cli_writes_nothing_on_error(self):
        p = self.page('<img src="nope.png" alt="">')
        out = p.parent / "out.html"
        self.assertEqual(export.main([str(p), str(out)]), 1)
        self.assertFalse(out.exists())

    def test_cli_refuses_to_overwrite_source(self):
        p = self.page("<p>x</p>")
        self.assertEqual(export.main([str(p), str(p)]), 2)


class Tokenizer(unittest.TestCase):
    def kinds(self, html):
        return [(t.kind, t.tag.name if t.tag else t.name) for t in export.tokenize(html)]

    def test_comment_forms(self):
        for html, img_is_tag in (("<!--><img src=a>", True), ("<!---><img src=a>", True),
                                 ("<!-- x --!><img src=a>", True), ("<!-- <img src=a> -->", False),
                                 ("<!-- -- > <img src=a> -->", False)):
            with self.subTest(html=html):
                self.assertEqual(("tag", "img") in self.kinds(html), img_is_tag)

    def test_script_escape_states(self):
        # Inside '<!-- <script>' a '</script>' does not end the outer script (double-escaped state).
        html = "<script><!-- <script> </script> --></script><img src=a>"
        toks = export.tokenize(html)
        raw = next(t for t in toks if t.kind == "raw")
        self.assertEqual(html[raw.start:raw.end], "<!-- <script> </script> -->")
        self.assertIn(("tag", "img"), self.kinds(html))

    def test_rawtext_and_foreign_content(self):
        self.assertNotIn(("tag", "img"), self.kinds("<textarea><img src=a></textarea>"))
        self.assertNotIn(("tag", "img"), self.kinds("<title><img src=a></title>"))
        self.assertIn(("tag", "image"), self.kinds("<svg><![CDATA[ x ]]><image href=a /></svg>"))

    def test_attribute_values(self):
        tag = export.tokenize("<img SRC = 'a b.png' alt=x&amp;y data-z=\"&copy=1\" src=dup>")[0].tag
        self.assertEqual(tag.value("src"), "a b.png")                    # the first of two duplicates wins
        self.assertEqual(tag.value("alt"), "x&y")
        self.assertEqual(tag.value("data-z"), "&copy=1")                 # legacy reference before '=' stays literal


class PageCharacters(unittest.TestCase):
    """The characters --subset-fonts keeps (standard library only)."""

    def test_text_attributes_scripts_and_styles(self):
        chars = export.page_characters('<p title="Τ">Ab</p><script>x = "Ω";</script><style>a::after{content:"§"}</style><!-- Ж -->')
        for c in "AbΤΩ§ ~":
            self.assertIn(c, chars)
        self.assertNotIn("Ж", chars)                                     # comments are not shown

    def test_escapes_linked_css_and_attr(self):
        page = '<p data-note="Ψ">x</p><script>t = "\\u2014 \\u{1D400} \\xe9";</script>'
        sheet = '/* content: "Ж" */ a::before { content: "\\2192  " attr(data-note) "∎"; } b::after{content:\'\\"\'}'
        chars = export.page_characters(page, css_sources=[sheet])
        for c in "—\U0001D400é→∎Ψ\"":
            self.assertIn(c, chars)
        self.assertNotIn("Ж", chars)                                     # CSS comments are not shown
        self.assertNotIn("Ψ", export.page_characters(page))              # attr() only counts when a sheet uses it

    def test_export_reads_linked_and_imported_sheets(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.css").write_text('@import "b.css";\n', encoding="utf-8")
            (Path(d) / "b.css").write_text('q::before { content: "∎"; }', encoding="utf-8")
            page = Path(d) / "p.html"
            page.write_text('<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="a.css"><p>x</p>', encoding="utf-8")
            ex = export.Exporter(page, fonts=True, subset=True)
            ex.export()
            self.assertIn("∎", ex.subset_text)


class SubsetFonts(unittest.TestCase):
    """--subset-fonts: real html-style fonts cut to the page's characters. Skipped without fontTools + brotli."""

    @classmethod
    def setUpClass(cls):
        try:
            import fontTools  # noqa: F401
            import brotli  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("fontTools and brotli are not installed")

    def test_subset_is_smaller_valid_and_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "p.html"
            css = (ROOT / "assets" / "css" / "base" / "fonts.css").resolve()
            fonts = Path(d) / "fonts"
            shutil.copytree(ROOT / "assets" / "fonts", fonts)
            (Path(d) / "css").mkdir()
            (Path(d) / "css" / "fonts.css").write_text(css.read_text(encoding="utf-8").replace("../../fonts/", "../fonts/"), encoding="utf-8")
            page.write_text('<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="css/fonts.css"><p>Hello</p>', encoding="utf-8")
            full, ex_full = export.export_page(page)
            sub1, ex1 = export.export_page(page, subset=True)
            sub2, _ = export.export_page(page, subset=True)
            self.assertEqual(sub1, sub2)                                   # deterministic
            self.assertLess(ex1.sizes["fonts"], ex_full.sizes["fonts"])
            self.assertGreater(ex1.subset_saved, 0)
            from fontTools.ttLib import TTFont
            import io
            for m in re.finditer(r"data:font/woff2;base64,([A-Za-z0-9+/=]+)", sub1):
                font = TTFont(io.BytesIO(base64.b64decode(m.group(1))))
                cmap = font.getBestCmap()
                for c in "Helo~":                                         # page text and printable ASCII are kept
                    self.assertIn(ord(c), cmap)

    def test_subset_needs_fonts(self):
        doc, ex = export.export_page(FIX / "page.html", fonts=False, subset=True)
        self.assertFalse(ex.subset)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        import subprocess
        return subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "export.py"), *args], capture_output=True, text=True)

    def test_help_and_usage(self):
        self.assertEqual(self.run_cli("--help").returncode, 0)
        self.assertEqual(self.run_cli("a.html").returncode, 2)
        self.assertEqual(self.run_cli("a.html", "b.html", "--no-fonts", "--subset-fonts").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
