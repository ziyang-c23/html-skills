#!/usr/bin/env python3
"""Self-test for scripts/lint.py, scripts/talk.py, scripts/fetch_source.py, and scripts/build_paper.py
(standard library only).

    python3 scripts/lint_test.py

A minimal valid page passes (both Chinese and English); each breakage of the page contract is caught
by its rule; the shipped template passes with only its data-template warning; all examples pass and
their talk.md files are current; fetch_source.py parses arXiv IDs/URLs, classifies payloads, blocks
unsafe tar entries, extracts TeX title & verbatim abstract (including \\input files), guards foreign
manifests, and builds local manifests and figure plans.
"""
import contextlib
import gzip
import io
import json
import tarfile
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True   # no __pycache__ next to the scripts or in html-style
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_paper  # noqa: E402
import fetch_source  # noqa: E402
import lint  # noqa: E402
import talk  # noqa: E402

SKILL = HERE.parent

GOOD = """<!doctype html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><script data-hs-boot></script><title>t</title></head>
<body><main id="main" class="hs-main"><div class="hs-shell hs-shell--longform">
<div class="hs-rail hs-rail--sticky"><div data-hs="depth" data-target="#paper" role="radiogroup"><div class="hs-segmented"><label><input type="radio" name="d" value="skim"><span>略读</span></label><label><input type="radio" name="d" value="read"><span>通读</span></label><label><input type="radio" name="d" value="deep" checked><span>细读</span></label></div></div><nav aria-label="本文目录"><div class="hs-toc" data-hs="toc"><ol data-toc="3"></ol></div></nav></div>
<article class="hs-article" id="paper" data-hs-anchors data-numbered>
<header class="hs-annotated" id="top"><div><p class="hs-kicker"><span>论文精读</span></p><h1>简称：研究主题</h1><dl class="hs-meta"><div><dt>发表</dt><dd>会议</dd></div></dl></div>
<aside class="hs-margin"><dl class="hs-meta"><div><dt>论文</dt><dd><a href="https://arxiv.org/abs/1706.03762v7">arXiv</a></dd></div></dl></aside></header>
<section class="hs-abstract" id="overview"><span class="hs-abstract__label">TL;DR</span><p>一段 TL;DR，写给有相关背景的研究者：问题为什么值得解决，已有做法卡在哪里，作者怎样改变机制，以及最重要的一项结果和它的比较对象与条件。这里再补几句，让长度落在建议范围之内，读者读完能复述研究问题与主要发现。<span class="hs-claim" data-claim="inferred">推断</span></p></section>
<section class="hs-summary" id="map"><h2 id="map-title" data-unnumbered data-toc-skip>全篇主线</h2><ol class="hs-spine">
<li><span class="hs-spine__role">单元甲</span><span class="hs-spine__text"><strong>3 层</strong>　输入经过第一种操作得到中间表示。<a href="#m-a">§2.1</a></span></li>
<li><span class="hs-spine__role">单元乙</span><span class="hs-spine__text"><strong>公式 <span data-tex="x^2"></span></strong>　中间表示经过第二种操作得到输出。<a href="#m-b">§2.2</a></span></li>
</ol><div class="hs-insight"><p class="hs-insight__figure">1.0 分</p><p class="hs-insight__text">关键结果。<span class="hs-claim" data-claim="cited">引述</span></p><p class="hs-insight__basis">依据见 <a href="#e-a">§3.1</a>。</p></div></section>
<details class="hs-toc hs-toc--inline hs-rail--inline-only"><summary>目录</summary><ol data-toc></ol></details>
<h2 id="background">背景与动机</h2><p>背景导语<a class="hs-cite" href="#ref-paper">1，§1</a>。</p>
<div class="hs-source-pair" data-layer="read" data-fold="原文摘录与解读"><div class="hs-source-pair__original"><p lang="en">Verbatim quote.</p></div><div class="hs-source-pair__reading"><p>中文解读。</p></div></div>
<div class="hs-block" data-kind="question" id="rq"><p class="hs-block__head"><span class="hs-block__kind">研究问题</span></p><p class="hs-block__body">核心问题。</p></div>
<h2 id="method">方法与机制</h2><p>方法导语。</p>
<h3 id="m-a">单元甲</h3><p>单元甲的导语。</p>
<figure class="hs-figure" id="fig-1"><svg viewBox="0 0 10 10" role="img" aria-label="示意"></svg><figcaption><span class="hs-label">图 1</span>图注。<span class="hs-source">示意。</span></figcaption></figure>
<h3 id="m-b">单元乙</h3><p>单元乙的导语，含 <span data-tex="y"></span>。</p>
<div class="hs-flow" data-layer="deep" data-fold="例 1：演算"><div class="hs-block" data-kind="example" id="ex-1"><p class="hs-block__head"><span class="hs-block__kind">例 1</span></p><p class="hs-block__body">示例演算。</p></div></div>
<h2 id="experiments">实验与分析</h2><p>实验导语。</p>
<div class="hs-table-wrap"><table class="hs-table" id="experiment-map"><caption>实验图谱</caption><thead><tr><th>问题</th><th>设置</th><th>结果</th></tr></thead><tbody>
<tr><th><a href="#e-a">实验甲</a></th><td>设置甲</td><td>结果甲</td></tr><tr><th><a href="#e-b">实验乙</a></th><td>设置乙</td><td>结果乙</td></tr></tbody></table></div>
<h3 id="e-a">实验甲</h3><p>实验甲的导语。</p>
<h3 id="e-b">实验乙</h3><p>实验乙的导语。</p>
<h2 id="value">总结与讨论</h2><p>总结导语。</p>
<h3 id="value-contribution">贡献边界与可复现性</h3><p>贡献导语。</p>
<div class="hs-block" data-kind="limitation" id="lim-1"><p class="hs-block__head"><span class="hs-block__kind">局限</span></p><p class="hs-block__body">关键边界。</p></div>
<h3 id="value-review">创新模式与审稿评估</h3><p>评审导语。</p>
<h3 id="value-writing">叙事结构与写作分析</h3><p>写作分析导语。</p>
<h3 id="value-lineage">研究脉络与后续演进</h3><p>脉络导语。</p>
<h2 id="authors" data-unnumbered>作者与团队</h2><p>作者导语。</p>
<article class="hs-case"><div class="hs-case__meta"><p><strong>某作者</strong>机构</p></div><div class="hs-flow"><p class="hs-source">来源：<a href="https://example.org/">主页</a></p></div></article>
<section class="hs-bibliography"><h2 id="sources">原始来源</h2><ol><li id="ref-paper">论文 <a href="https://arxiv.org/abs/1706.03762v7">arXiv</a></li><li id="ref-b">另一篇</li></ol></section>
</article></div></main></body></html>"""


GOOD_EN = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><script data-hs-boot></script><title>t</title></head>
<body><main id="main" class="hs-main"><div class="hs-shell hs-shell--longform">
<div class="hs-rail hs-rail--sticky"><div data-hs="depth" data-target="#paper" role="radiogroup"><div class="hs-segmented"><label><input type="radio" name="d" value="skim"><span>Skim</span></label><label><input type="radio" name="d" value="read"><span>Read</span></label><label><input type="radio" name="d" value="deep" checked><span>Deep</span></label></div></div><nav aria-label="Contents"><div class="hs-toc" data-hs="toc"><ol data-toc="3"></ol></div></nav></div>
<article class="hs-article" id="paper" data-hs-anchors data-numbered>
<header class="hs-annotated" id="top"><div><p class="hs-kicker"><span>Paper Reading</span></p><h1>ModelX: Structured Reasoning for Long Horizons</h1><dl class="hs-meta"><div><dt>Venue</dt><dd>Conf 2025</dd></div></dl></div>
<aside class="hs-margin"><dl class="hs-meta"><div><dt>Paper</dt><dd><a href="https://arxiv.org/abs/1706.03762v7">arXiv</a></dd></div></dl></aside></header>
<section class="hs-abstract" id="overview"><span class="hs-abstract__label">TL;DR</span><p>Long-horizon sequence models struggle when context grows quadratically because recurrent bottlenecks compress distant states while dense attention scales poorly in memory and compute. ModelX replaces global mixing with two structured operators that preserve exact global reachability while keeping step complexity tractable. Across two standard benchmarks against strong dense baselines, ModelX gains 2.4 points at half the wall-clock cost under matched training budgets, though extreme out-of-distribution lengths remain untested.<span class="hs-claim" data-claim="inferred">Inferred</span></p></section>
<section class="hs-summary" id="map"><h2 id="map-title" data-unnumbered data-toc-skip>Whole-paper map</h2><ol class="hs-spine">
<li><span class="hs-spine__role">Encoder Block</span><span class="hs-spine__text"><strong>3 layers</strong> Maps raw tokens into structured latent states. <a href="#m-a">§2.1</a></span></li>
<li><span class="hs-spine__role">Decoder Head</span><span class="hs-spine__text"><strong>Formula <span data-tex="x^2"></span></strong> Projects latent states into calibrated outputs. <a href="#m-b">§2.2</a></span></li>
</ol><div class="hs-insight"><p class="hs-insight__figure">+2.4 pts</p><p class="hs-insight__text">Main benchmark gain at half the cost.<span class="hs-claim" data-claim="cited">Cited</span></p><p class="hs-insight__basis">Evidence in <a href="#e-a">§3.1</a>.</p></div></section>
<details class="hs-toc hs-toc--inline hs-rail--inline-only"><summary>Contents</summary><ol data-toc></ol></details>
<h2 id="background">Background and motivation</h2><p>Following Vaswani et al. (2017), dense attention dominates sequence modeling, e.g. Transformer backbones shown in Fig. 1 and Tab. 2, yet Eq. (1) scales quadratically with sequence length and saturates memory budgets before long-range planning can converge under standard single-node training setups.<a class="hs-cite" href="#ref-paper">1, §1</a><span class="hs-claim" data-claim="cited">Cited</span></p>
<div class="hs-source-pair" data-layer="read" data-fold="Verbatim quote and reading"><div class="hs-source-pair__original"><p lang="en">Verbatim quote.</p></div><div class="hs-source-pair__reading"><p>Concise reading note.</p></div></div>
<div class="hs-block" data-kind="question" id="rq"><p class="hs-block__head"><span class="hs-block__kind">Research Question</span></p><p class="hs-block__body">Core research question.</p></div>
<h2 id="method">Method and mechanism</h2><p>Method overview lead paragraph.</p>
<h3 id="m-a">Encoder Block</h3><p>Encoder lead paragraph describing token projection.</p>
<figure class="hs-figure" id="fig-1"><svg viewBox="0 0 10 10" role="img" aria-label="Diagram"></svg><figcaption><span class="hs-label">Fig. 1</span>Architecture diagram.<span class="hs-source">Schematic.</span></figcaption></figure>
<h3 id="m-b">Decoder Head</h3><p>Decoder lead paragraph with <span data-tex="y"></span>.</p>
<div class="hs-flow" data-layer="deep" data-fold="Example 1: Trace"><div class="hs-block" data-kind="example" id="ex-1"><p class="hs-block__head"><span class="hs-block__kind">Example 1</span></p><p class="hs-block__body">Worked numerical trace.</p></div></div>
<h2 id="experiments">Experiments and analysis</h2><p>Experiments overview lead.</p>
<div class="hs-table-wrap"><table class="hs-table" id="experiment-map"><caption>Experiment map</caption><thead><tr><th>Question</th><th>Setup</th><th>Result</th></tr></thead><tbody>
<tr><th><a href="#e-a">Main Benchmark</a></th><td>Matched budget</td><td>+2.4 pts</td></tr><tr><th><a href="#e-b">Ablation Study</a></th><td>Remove head</td><td>-1.8 pts</td></tr></tbody></table></div>
<h3 id="e-a">Main Benchmark</h3><p>Main benchmark lead paragraph.</p>
<h3 id="e-b">Ablation Study</h3><p>Ablation study lead paragraph.</p>
<h2 id="value">Summary and discussion</h2><p>Summary overview lead.</p>
<h3 id="value-contribution">Contributions and reproducibility</h3><p>Contribution lead paragraph.</p>
<div class="hs-block" data-kind="limitation" id="lim-1"><p class="hs-block__head"><span class="hs-block__kind">Limitation</span></p><p class="hs-block__body">Key scope boundary.</p></div>
<h3 id="value-review">Innovation and review appraisal</h3><p>Review appraisal lead paragraph.</p>
<div class="hs-block" data-kind="case"><div class="hs-block__body"><dl class="hs-slots"><div><dt>PC vs Society</dt><dd>PC-leaning. Controlled ablations dominate the evidence.</dd></div></dl></div></div>
<h3 id="value-writing">Narrative and writing analysis</h3><p>Writing analysis lead paragraph.</p>
<h3 id="value-lineage">Research lineage and follow-ups</h3><p>Lineage lead paragraph.</p>
<ol class="hs-timeline"><li><time>2017</time><div><p class="hs-timeline__title">Bahdanau et al. <span class="hs-badge">Predecessor</span></p><p class="hs-timeline__body">Introduced additive alignment over variable-length source states.</p></div></li></ol>
<h2 id="authors" data-unnumbered>Authors and team</h2><p>Authors lead paragraph.</p>
<article class="hs-case"><div class="hs-case__meta"><p><strong>Author Name</strong>Lab</p></div><div class="hs-flow"><p class="hs-source">Source: <a href="https://example.org/">Homepage</a></p></div></article>
<section class="hs-bibliography"><h2 id="sources">Sources</h2><ol><li id="ref-paper">Paper <a href="https://arxiv.org/abs/1706.03762v7">arXiv</a></li><li id="ref-b">Other</li></ol></section>
</article></div></main></body></html>"""


def quiet_call(fn, *args, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fn(*args, **kwargs)
    return rc, out.getvalue(), err.getvalue()


def run_lint(html):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "page.src.html"
        p.write_text(html, encoding="utf-8")
        report, _ = lint.lint(p)
    return {(i[0], i[2]) for i in report.items}


def errors(html):
    return {rule for sev, rule in run_lint(html) if sev == "error"}


class Lint(unittest.TestCase):
    def test_good_page_passes(self):
        self.assertEqual(run_lint(GOOD), set())

    def broken(self, old, new, rule):
        self.assertIn(old, GOOD)
        self.assertIn(rule, errors(GOOD.replace(old, new, 1)))

    def test_map_must_match_method_units(self):
        self.broken('<span class="hs-spine__role">单元乙</span>', '<span class="hs-spine__role">单元丙</span>', "method/spine-sync")

    def test_map_item_needs_a_key_number(self):
        self.broken("<strong>3 层</strong>", "3 层", "quick/map")

    def test_experiment_map_follows_sections(self):
        self.broken('<a href="#e-b">实验乙</a>', '<a href="#e-a">实验乙</a>', "experiments/map")

    def test_value_has_four_fixed_sections_and_allows_extra_value_angle(self):
        self.broken('<h3 id="value-review">创新模式与审稿评估</h3>', '<h3 id="value-review">Oral 信号</h3>', "value/sections")
        self.broken('<h3 id="value-writing">叙事结构与写作分析</h3><p>写作分析导语。</p>', "", "value/sections")
        extra = GOOD.replace(
            '<h2 id="authors"',
            '<h3 id="value-ethics">伦理与合规讨论</h3><p>伦理讨论导语。</p><h2 id="authors"',
            1,
        )
        self.assertEqual(run_lint(extra), set())

    def test_long_unit_heading_warns_for_toc(self):
        long_h3 = GOOD.replace("单元甲", "这是一个过长会在侧栏目录折行的标题")
        items = run_lint(long_h3)
        self.assertIn(("warning", "toc/heading-length"), items)

    def test_chapter_order(self):
        self.broken('<h2 id="background">背景与动机</h2>', '<h2 id="intro">背景与动机</h2>', "chapters/order")

    def test_section_number_in_link_text(self):
        self.broken('<a href="#m-b">§2.2</a>', '<a href="#m-b">§2.3</a>', "links/section-number")

    def test_citation_number_matches_bibliography(self):
        self.broken('<a class="hs-cite" href="#ref-paper">1，§1</a>', '<a class="hs-cite" href="#ref-paper">2，§1</a>', "cite/number")

    def test_every_unit_opens_with_a_lead(self):
        self.broken('<h3 id="m-a">单元甲</h3><p>单元甲的导语。</p>', '<h3 id="m-a">单元甲</h3>', "talk/lead")

    def test_figure_caption_names_its_source(self):
        self.broken('<span class="hs-source">示意。</span>', "", "figures/source")

    def test_figure_rejects_local_media_links_but_allows_external_source_links(self):
        bad = GOOD.replace(
            '<svg viewBox="0 0 10 10" role="img" aria-label="示意"></svg>',
            '<a href="../figure-assets/fig-1.png"><img src="../figure-assets/fig-1.png" alt="总图"></a>',
        )
        self.assertIn("figures/local-link", errors(bad))
        bad_pdf = GOOD.replace(
            '<span class="hs-source">示意。</span>',
            '<span class="hs-source"><a href="figures/fig-1.pdf">原图 PDF</a></span>',
        )
        self.assertIn("figures/local-link", errors(bad_pdf))
        ok_ext = GOOD.replace(
            '<span class="hs-source">示意。</span>',
            '<span class="hs-source">图源：<a href="https://arxiv.org/abs/1706.03762v7">原文图 1</a>。</span>',
        )
        self.assertEqual(run_lint(ok_ext), set())

    def test_overview_is_one_paragraph(self):
        self.broken("让长度落在建议范围之内", "</p><p>让长度落在建议范围之内", "quick/overview")

    def test_overview_label_is_tldr(self):
        self.broken('<span class="hs-abstract__label">TL;DR</span>', '<span class="hs-abstract__label">摘要</span>', "quick/overview")

    def test_overview_carries_a_claim_label(self):
        self.broken('<span class="hs-claim" data-claim="inferred">推断</span></p></section>', "</p></section>", "quick/overview")

    def test_title_is_short_name_and_topic(self):
        self.broken("<h1>简称：研究主题</h1>", "<h1>研究主题</h1>", "quick/head")

    def test_depth_requires_control_when_layers_exist(self):
        self.broken('data-hs="depth"', 'data-hs="none"', "reading/depth")

    def test_depth_requires_read_option_when_read_layer_used(self):
        self.broken('<label><input type="radio" name="d" value="read"><span>通读</span></label>', "", "reading/depth")

    def test_depth_warns_when_declared_tier_is_empty(self):
        # Remove the only data-layer="read" block while keeping two data-layer="deep" blocks
        only_deep = GOOD.replace('data-layer="read"', 'data-layer="deep"')
        items = run_lint(only_deep)
        self.assertIn(("warning", "reading/depth"), items)

    def test_depth_forbids_hiding_limitations(self):
        self.broken(
            '<div class="hs-block" data-kind="limitation" id="lim-1">',
            '<div class="hs-block" data-kind="limitation" id="lim-1" data-layer="deep">',
            "reading/depth",
        )

    def test_depth_forbids_hiding_lead_paragraph(self):
        self.broken('<p>单元甲的导语。</p>', '<p data-layer="deep">单元甲的导语。</p>', "reading/depth")

    def test_depth_warns_when_deep_placed_directly_on_block(self):
        direct = GOOD.replace(
            '<div class="hs-flow" data-layer="deep" data-fold="例 1：演算"><div class="hs-block" data-kind="example" id="ex-1">',
            '<div class="hs-block" data-kind="example" id="ex-1" data-layer="deep" data-fold="例 1：演算">',
        ).replace('示例演算。</p></div></div>', '示例演算。</p></div>')
        items = run_lint(direct)
        self.assertIn(("warning", "reading/depth-wrap"), items)

    def test_predict_structure_validation(self):
        valid_predict = (
            '<div class="hs-predict" data-hs="predict" id="p1">'
            '<p>题干</p><div class="hs-predict__options">'
            '<button class="hs-chip" data-option="a">A</button>'
            '<button class="hs-chip" data-option="b" data-correct>B</button></div>'
            '<p class="hs-predict__verdict"></p>'
            '<div class="hs-predict__reveal"><p>解释。</p></div></div>'
        )
        with_ok = GOOD.replace('<h3 id="e-b">', valid_predict + '<h3 id="e-b">', 1)
        self.assertEqual(run_lint(with_ok), set())
        self.assertIn("predict/structure", errors(with_ok.replace('<div class="hs-predict__reveal">', '<div class="hs-predict__reveal" hidden>')))
        self.assertIn("predict/structure", errors(with_ok.replace(" data-correct", "")))
        self.assertIn("predict/structure", errors(with_ok.replace('<button class="hs-chip" data-option="a">A</button>', "")))

    def test_placeholder_arxiv_rejected_without_template(self):
        self.broken("https://arxiv.org/abs/1706.03762v7", "https://arxiv.org/abs/0000.00000", "page/placeholder")

    def test_placeholder_braces_rejected_without_template(self):
        self.broken("方法导语。", "方法导语 {{待补}}。", "page/placeholder")

    def test_raw_tex_in_html_warns(self):
        items = run_lint(GOOD.replace("方法导语。", "方法导语 $\\tau$。", 1))
        self.assertIn(("warning", "page/raw-tex"), items)

    def test_numbered_sidenote_without_ref_warns(self):
        sn = '<div class="hs-annotated"><div><p>方法导语。</p></div><aside class="hs-sidenote" data-n="1" id="sn-1">注。</aside></div>'
        items = run_lint(GOOD.replace("<p>方法导语。</p>", sn, 1))
        self.assertIn(("warning", "editorial/sidenote-ref"), items)

    def test_template_warns_but_passes(self):
        html = GOOD.replace("<body>", "<body data-template>").replace("1706.03762v7", "0000.00000")
        items = run_lint(html)
        self.assertEqual(items, {("warning", "page/template")})

    def test_headings_inside_components_are_not_units(self):
        folded = '<details><summary>补充</summary><h3 id="m-x" data-unnumbered>附加推导</h3><p>细节。</p></details>'
        boxed = '<div class="hs-block" data-kind="proposition"><h3 id="m-y" data-unnumbered>命题</h3><div class="hs-block__body"><p>内容。</p></div></div>'
        html = GOOD.replace('<h3 id="m-b">', folded + boxed + '<h3 id="m-b">', 1)
        self.assertEqual(run_lint(html), set())

    def test_depth_rejects_invalid_data_layer_value(self):
        self.broken('data-layer="deep"', 'data-layer="detail"', "reading/depth")

    def test_depth_rejects_bogus_target_missing_segmented_and_duplicate_radio_name(self):
        self.broken('data-target="#paper"', 'data-hs-target="#paper"', "reading/depth")
        self.broken('<div class="hs-segmented">', '<div>', "reading/depth")
        # Second depth control inside article sharing the same radio name or wrong target
        second_bad_name = (
            '<div data-hs="depth" data-target="#paper" role="radiogroup"><div class="hs-segmented">'
            '<label><input type="radio" name="d" value="skim"><span>略读</span></label>'
            '<label><input type="radio" name="d" value="read"><span>通读</span></label>'
            '<label><input type="radio" name="d" value="deep" checked><span>细读</span></label></div></div>'
        )
        self.assertIn("reading/depth", errors(GOOD.replace('<h2 id="background">', second_bad_name + '<h2 id="background">', 1)))
        second_ok = second_bad_name.replace('name="d"', 'name="d-head"')
        self.assertEqual(run_lint(GOOD.replace('<h2 id="background">', second_ok + '<h2 id="background">', 1)), set())
        second_bad_target = second_ok.replace('data-target="#paper"', 'data-target="#wrong"')
        self.assertIn("reading/depth", errors(GOOD.replace('<h2 id="background">', second_bad_target + '<h2 id="background">', 1)))

    def test_component_contracts_details_block_and_dl_groups(self):
        no_sum = GOOD.replace('<h3 id="m-b">', '<details><p>无标题折叠</p></details><h3 id="m-b">', 1)
        self.assertIn("components/details", errors(no_sum))
        empty_sum = GOOD.replace('<h3 id="m-b">', '<details><summary>  </summary><p>空标题</p></details><h3 id="m-b">', 1)
        self.assertIn("components/details", errors(empty_sum))
        no_body = GOOD.replace('<p class="hs-block__body">核心问题。</p>', '<p>核心问题。</p>', 1)
        self.assertIn("components/block", errors(no_body))
        bad_kind = GOOD.replace('data-kind="question"', 'data-kind="bogus"', 1)
        self.assertIn("components/block", errors(bad_kind))
        bad_slots = GOOD.replace(
            '<h3 id="value-review">创新模式与审稿评估</h3><p>评审导语。</p>',
            '<h3 id="value-review">创新模式与审稿评估</h3><p>评审导语。</p>'
            '<div class="hs-block" data-kind="case"><div class="hs-block__body">'
            '<dl class="hs-slots"><dt>键</dt><dd>值</dd></dl></div></div>',
            1,
        )
        self.assertIn("components/dl-groups", errors(bad_slots))
        bad_meta = GOOD.replace('<div><dt>发表</dt><dd>会议</dd></div>', '<dt>发表</dt><dd>会议</dd>', 1)
        self.assertIn("components/dl-groups", errors(bad_meta))

    def test_cite_rejects_literal_brackets_and_still_checks_number(self):
        bad = GOOD.replace('<a class="hs-cite" href="#ref-paper">1，§1</a>', '<a class="hs-cite" href="#ref-paper">[2]</a>', 1)
        errs = errors(bad)
        self.assertIn("cite/brackets", errs)
        self.assertIn("cite/number", errs)
        author_cite = GOOD.replace('<a class="hs-cite" href="#ref-paper">1，§1</a>', '<a class="hs-cite hs-cite--author" href="#ref-paper">[Author 2023]</a>', 1)
        self.assertEqual(run_lint(author_cite), set())

    def test_footer_and_meta_placeholders_caught(self):
        with_footer_ph = GOOD.replace(
            "</body>",
            '<footer class="hs-footer"><p>以 html-style 排版。写明本页依据的论文版本、原图的转载许可。</p></footer></body>',
            1,
        )
        self.assertIn("page/placeholder", errors(with_footer_ph))
        with_meta_ph = GOOD.replace(
            "<title>t</title>",
            '<title>t</title><meta name="description" content="一句话写清这篇论文解决什么问题。">',
            1,
        )
        self.assertIn("page/placeholder", errors(with_meta_ph))

    def test_figure_lightbox_multi_image_table_sort_and_results_best(self):
        no_lb = GOOD.replace(
            '<svg viewBox="0 0 10 10" role="img" aria-label="示意"></svg>',
            '<button class="hs-thumb" type="button"><img src="a.png" alt="图"></button>',
            1,
        )
        self.assertIn("figures/lightbox", errors(no_lb))
        multi_no_panels = GOOD.replace(
            '<figure class="hs-figure" id="fig-1"><svg viewBox="0 0 10 10" role="img" aria-label="示意"></svg>',
            '<figure class="hs-figure" id="fig-1" data-hs="lightbox"><button class="hs-thumb" type="button"><img src="a.png" alt="图一"></button><button class="hs-thumb" type="button"><img src="b.png" alt="图二"></button>',
            1,
        )
        self.assertIn(("warning", "figures/multi-image"), run_lint(multi_no_panels))
        sort_colspan = GOOD.replace(
            '<h3 id="e-b">',
            '<div class="hs-table-wrap" data-hs="table"><table class="hs-table"><caption>表 1</caption>'
            '<thead><tr><th data-sort="text">方法</th><th data-sort="num">分数</th></tr></thead>'
            '<tbody><tr><td colspan="2">分组</td></tr><tr><td>A</td><td>1</td></tr></tbody></table></div><h3 id="e-b">',
            1,
        )
        self.assertIn("figures/table-sort-colspan", errors(sort_colspan))
        dup_best = GOOD.replace(
            '<h3 id="e-b">',
            '<table class="hs-table hs-results"><caption>表 2</caption>'
            '<thead><tr><th>方法</th><th>EM ↑</th></tr></thead>'
            '<tbody><tr><th>A</th><td data-best>27.4</td></tr><tr><th>B</th><td data-best>35.1</td></tr></tbody></table><h3 id="e-b">',
            1,
        )
        self.assertIn("figures/results-best", errors(dup_best))
        wrong_best = GOOD.replace(
            '<h3 id="e-b">',
            '<table class="hs-table hs-results"><caption>表 2</caption>'
            '<thead><tr><th>方法</th><th>EM ↑</th></tr></thead>'
            '<tbody><tr><th>A</th><td data-best>27.4</td></tr><tr><th>B</th><td>35.1</td></tr></tbody></table><h3 id="e-b">',
            1,
        )
        self.assertIn("figures/results-best", errors(wrong_best))
        tied_and_grouped_ok = GOOD.replace(
            '<h3 id="e-b">',
            '<table class="hs-table hs-results"><caption>表 2</caption>'
            '<thead><tr><th>方法</th><th>EM ↑</th><th>成本 ↓</th></tr></thead>'
            '<tbody>'
            '<tr><th>A</th><td data-best>35.1</td><td>5.0</td></tr>'
            '<tr><th>B</th><td data-best>35.1</td><td data-best>2.0</td></tr>'
            '<tr data-group-start><th>SOTA</th><td>67.5</td><td>—</td></tr>'
            '</tbody></table><h3 id="e-b">',
            1,
        )
        self.assertEqual(run_lint(tied_and_grouped_ok), set())

    def test_interactive_def_and_trace_targets_validated(self):
        bad_def = GOOD.replace("单元乙的导语", '<a class="hs-term" href="#m-a" data-hs-def="#missing-def">术语</a>', 1)
        self.assertIn("links/interactive-target", errors(bad_def))
        bad_trace = GOOD.replace("<p>单元甲的导语。</p>", '<p data-hs-trace="#fig-1, #no-such-tab">单元甲的导语。</p>', 1)
        self.assertIn("links/interactive-target", errors(bad_trace))
        ok_trace = GOOD.replace("<p>单元甲的导语。</p>", '<p data-hs-trace="#fig-1">单元甲的导语。</p>', 1)
        self.assertEqual(run_lint(ok_trace), set())

    def test_cli_strict_mode_and_unknown_option(self):
        with tempfile.TemporaryDirectory() as d:
            clean = Path(d) / "clean.src.html"
            clean.write_text(GOOD, encoding="utf-8")
            warn_only = Path(d) / "warn.src.html"
            warn_only.write_text(GOOD.replace("<body>", "<body data-template>"), encoding="utf-8")
            rc_clean, _, _ = quiet_call(lint.main, ["--strict", str(clean)])
            self.assertEqual(rc_clean, 0)
            rc_norm, _, _ = quiet_call(lint.main, [str(warn_only)])
            self.assertEqual(rc_norm, 0)
            rc_strict, out_strict, _ = quiet_call(lint.main, ["--strict", str(warn_only)])
            self.assertEqual(rc_strict, 1)
            self.assertIn("FAIL (--strict: 1 warning(s))", out_strict)
            rc_bad_opt, _, err = quiet_call(lint.main, ["--unknown-flag", str(clean)])
            self.assertEqual(rc_bad_opt, 2)
            self.assertIn("unknown option", err)

    def test_english_page_passes_with_en_budgets_and_catches_overflow(self):
        self.assertEqual(run_lint(GOOD_EN), set())
        long_lead = GOOD_EN.replace("Method overview lead paragraph.", "Word " * 140 + "end.")
        self.assertIn(("warning", "talk/lead"), run_lint(long_lead))
        short_tldr = GOOD_EN.replace(
            "Long-horizon sequence models struggle when context grows quadratically because recurrent bottlenecks compress distant states while dense attention scales poorly in memory and compute. ModelX replaces global mixing with two structured operators that preserve exact global reachability while keeping step complexity tractable. Across two standard benchmarks against strong dense baselines, ModelX gains 2.4 points at half the wall-clock cost under matched training budgets, though extreme out-of-distribution lengths remain untested.",
            "Too short English TL;DR.",
        )
        self.assertIn(("warning", "quick/overview"), run_lint(short_tldr))

    def test_nested_box_and_ui_chatter_warn(self):
        nested = GOOD.replace(
            '<div class="hs-insight">',
            '<div class="hs-plate"><p>inner</p></div><div class="hs-insight">',
            1,
        )
        self.assertIn(("warning", "layout/nested-box"), run_lint(nested))
        chatter_fig = GOOD.replace("图注。", "图注。点按可放大。", 1)
        self.assertIn(("warning", "editorial/ui-chatter"), run_lint(chatter_fig))
        chatter_tab = GOOD.replace("<caption>实验图谱</caption>", "<caption>实验图谱（点击列头可排序）</caption>", 1)
        self.assertIn(("warning", "editorial/ui-chatter"), run_lint(chatter_tab))
        chatter_en = GOOD_EN.replace("Architecture diagram.", "Architecture diagram. Click to zoom.", 1)
        self.assertIn(("warning", "editorial/ui-chatter"), run_lint(chatter_en))


class Talk(unittest.TestCase):
    def extract(self, html):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "page.src.html"
            p.write_text(html, encoding="utf-8")
            return talk.Talk(p).build().markdown()

    def test_slides_follow_the_page(self):
        md = self.extract(GOOD)
        titles = [l[3:].split(". ", 1)[1] for l in md.splitlines() if l.startswith("## ")]
        self.assertEqual(titles, ["标题", "TL;DR", "背景与动机", "全篇主线", "单元甲", "单元乙", "实验甲", "实验乙",
                                  "贡献边界与可复现性", "创新模式与审稿评估", "叙事结构与写作分析", "研究脉络与后续演进", "结语"])
        self.assertIn("- **关键数字**：公式 $x^2$", md)          # formulas become $TeX$
        self.assertIn("- 单元乙的导语，含 $y$。", md)
        self.assertIn("〔推断〕", md)                            # claim labels stay as markers
        self.assertNotIn("§1", md.split("## 3.")[1].split("## 4.")[0])  # citations are dropped
        self.assertEqual(md, self.extract(GOOD))                 # deterministic

    def test_sentences_respects_parentheses_and_quotes(self):
        text = "直接喂裸类名会遇到歧义（拳击手还是拳师犬？起重机还是鹤？），二是分布差。作者问“这样行吗？”随后给出实验〔引述〕。"
        got = talk.sentences(text)
        self.assertEqual(
            got,
            [
                "直接喂裸类名会遇到歧义（拳击手还是拳师犬？起重机还是鹤？），二是分布差。",
                "作者问“这样行吗？”随后给出实验〔引述〕。",
            ],
        )

    def test_clean_spoken_spaces_and_ui_hints(self):
        self.assertEqual(talk.clean_spoken_spaces("依据 SciCite ）梳理，见规范 、建议 及代码。"), "依据 SciCite）梳理，见规范、建议及代码。")
        self.assertEqual(talk.clean_caption_ui("表 5 对比结果（点击列头可排序）。"), "表 5 对比结果。")
        self.assertEqual(talk.clean_caption_ui("表 7 分组对照（点击列头可排序；仅组内比较有效）。"), "表 7 分组对照（仅组内比较有效）。")
        self.assertEqual(talk.clean_caption_ui("表 4 语料对照（%，点击列头可排序）。"), "表 4 语料对照（%）。")

    def test_value_block_extracts_limitation_bullets_full_slots_and_timeline_body(self):
        enriched = GOOD.replace(
            '<div class="hs-block" data-kind="limitation" id="lim-1"><p class="hs-block__head"><span class="hs-block__kind">局限</span></p><p class="hs-block__body">关键边界。</p></div>',
            '<div class="hs-block" data-kind="limitation" id="lim-1"><p class="hs-block__head"><span class="hs-block__kind">局限</span></p><div class="hs-block__body"><ul><li><strong>内部效度</strong>：缺少隔离对照。</li></ul></div></div>',
        ).replace(
            '<h3 id="value-review">创新模式与审稿评估</h3><p>评审导语。</p>',
            '<h3 id="value-review">创新模式与审稿评估</h3><p>评审导语。</p>'
            '<div class="hs-block" data-kind="case"><div class="hs-block__body"><dl class="hs-slots">'
            '<div><dt>创新模式</dt><dd>替换核心算子。原表统计 ΔOR = +1.2、ΔOH = −0.4。</dd></div>'
            '<div><dt>PC vs Society</dt><dd>偏向 PC。受控消融验证主导。</dd></div>'
            '</dl></div></div>',
        ).replace(
            '<h3 id="value-lineage">研究脉络与后续演进</h3><p>脉络导语。</p>',
            '<h3 id="value-lineage">研究脉络与后续演进</h3><p>脉络导语。</p>'
            '<ol class="hs-timeline"><li><time>2017</time><div><p class="hs-timeline__title">前驱工作 <span class="hs-badge">直接前驱</span></p>'
            '<p class="hs-timeline__body">提出基础机制并验证关键基线。</p></div></li></ol>',
        )
        md = self.extract(enriched)
        self.assertIn("- 内部效度：缺少隔离对照。", md)
        self.assertIn("- 创新模式：替换核心算子。原表统计 ΔOR = +1.2、ΔOH = −0.4。", md)
        self.assertIn("- PC vs Society：偏向 PC。受控消融验证主导。", md)
        self.assertIn("- 2017 · 前驱工作〔直接前驱〕：提出基础机制并验证关键基线。", md)

    def test_english_sentences_keep_abbreviations_and_move_claim_tags(self):
        text = "Following Vaswani et al. (2017), we inspect Fig. 1, Tab. 2, and Eq. (1) vs. RNN baselines, e.g. Transformer. [Cited] Next we ablate Sec. 3. [Inferred]"
        got = talk.sentences(text)
        self.assertEqual(
            got,
            [
                "Following Vaswani et al. (2017), we inspect Fig. 1, Tab. 2, and Eq. (1) vs. RNN baselines, e.g. Transformer [Cited].",
                "Next we ablate Sec. 3 [Inferred].",
            ],
        )

    def test_english_page_talk_format_and_timeline_badge_spacing(self):
        md = self.extract(GOOD_EN)
        titles = [l[3:].split(". ", 1)[1] for l in md.splitlines() if l.startswith("## ")]
        self.assertEqual(
            titles,
            [
                "Title", "TL;DR", "Background and motivation", "Whole-paper map",
                "Encoder Block", "Decoder Head", "Main Benchmark", "Ablation Study",
                "Contributions and reproducibility", "Innovation and review appraisal",
                "Narrative and writing analysis", "Research lineage and follow-ups", "Closing",
            ],
        )
        self.assertIn("- PC vs Society: PC-leaning. Controlled ablations dominate the evidence.", md)
        self.assertIn("- 2017 · Bahdanau et al. [Predecessor]: Introduced additive alignment over variable-length source states.", md)
        self.assertIn("Fig. 1 and Tab. 2, yet Eq. (1) scales quadratically", md)
        self.assertIn("[Cited].", md)


class FetchSource(unittest.TestCase):
    def test_parse_arxiv_variants(self):
        self.assertEqual(fetch_source.parse_arxiv_id("1706.03762v7"), ("1706.03762v7", "1706.03762", "v7"))
        self.assertEqual(fetch_source.parse_arxiv_id("arXiv:1706.03762"), ("1706.03762", "1706.03762", None))
        self.assertEqual(
            fetch_source.parse_arxiv_id("https://arxiv.org/pdf/1706.03762v7.pdf"),
            ("1706.03762v7", "1706.03762", "v7"),
        )
        self.assertEqual(
            fetch_source.parse_arxiv_id("https://arxiv.org/e-print/hep-th/9901001v1"),
            ("hep-th/9901001v1", "hep-th/9901001", "v1"),
        )
        with self.assertRaises(ValueError):
            fetch_source.parse_arxiv_id("not-an-arxiv-id")

    def test_classify_payloads(self):
        self.assertEqual(fetch_source.classify_payload(b"%PDF-1.7\n..."), "pdf")
        self.assertEqual(fetch_source.classify_payload(b"\\documentclass{article}\n\\begin{document}"), "tex")
        self.assertEqual(fetch_source.classify_payload(gzip.compress(b"\\documentclass{article}")), "tex.gz")
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            info = tarfile.TarInfo("main.tex")
            data = b"\\documentclass{article}"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        self.assertEqual(fetch_source.classify_payload(buf.getvalue()), "tar")
        self.assertEqual(fetch_source.classify_payload(gzip.compress(buf.getvalue())), "tar.gz")

    def test_safe_extract_rejects_traversal_and_symlinks(self):
        for bad_name, is_sym in (("../escape.tex", False), ("/abs.tex", False), ("link.tex", True)):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as tf:
                info = tarfile.TarInfo(bad_name)
                if is_sym:
                    info.type = tarfile.SYMTYPE
                    info.linkname = "/etc/passwd"
                    tf.addfile(info)
                else:
                    info.size = 1
                    tf.addfile(info, io.BytesIO(b"x"))
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError):
                    fetch_source.safe_extract_tar(buf.getvalue(), d)

    def test_init_manifest_auto_extracts_title_abstract_and_figure_plan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root / "tex"
            (src / "figs").mkdir(parents=True)
            (src / "figs" / "arch.pdf").write_bytes(b"%PDF-1.4\n")
            (src / "main.tex").write_text(
                "\\documentclass{article}\n"
                "\\icmltitle{Learning Transferable Visual Models}\n"
                "\\begin{document}\n"
                "\\begin{abstract}State-of-the-art vision systems predict fixed categories. Code at \\url{https://github.com/openai/CLIP}.\\end{abstract}\n"
                "\\section{Introduction}\n"
                "\\subsection{Motivation}\n"
                "\\begin{table}a\\end{table}\n"
                "\\begin{figure}\\includegraphics{figs/arch.pdf}\\caption{\\textbf{Overview.} Main pipeline.}\\label{fig:arch}\\end{figure}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            pdf = root / "paper.pdf"
            pdf.write_bytes(b"%PDF-1.4\n")
            out = root / "out"
            rc, _, _ = quiet_call(fetch_source.main, [
                "--init-manifest",
                "2103.00020v1",
                "--output", str(out),
                "--src", str(src),
                "--pdf", str(pdf),
                "--plan-figures",
            ])
            self.assertEqual(rc, 0)
            manifest = json.loads((out / "source.json").read_text(encoding="utf-8"))
            plan = json.loads((out / "figure-plan.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["paper"]["source_kind"], "single_tex")
            self.assertEqual(manifest["paper"]["title"], "Learning Transferable Visual Models")
            self.assertIn("State-of-the-art vision systems", manifest["paper"]["abstract_verbatim"])
            self.assertEqual(manifest["paper"]["main_tex"], ["main.tex"])
            self.assertEqual([s["title"] for s in manifest["paper"]["sections"]], ["Introduction", "Motivation"])
            self.assertEqual(manifest["paper"]["table_count"], 1)
            self.assertIn("https://github.com/openai/CLIP", manifest["official_artifacts"]["discovered_urls"])
            self.assertTrue(manifest["community_and_media"]["context_only_never_primary_proof"])
            self.assertEqual(plan["expected_figures"], 1)
            self.assertEqual(plan["figures"][0]["caption_snippet"], "Overview. Main pipeline.")
            self.assertIn("pdftoppm", plan["figures"][0]["render_hint"])
            self.assertIn(f"{manifest['paper']['src_dir']}/figs/arch.pdf", plan["figures"][0]["render_hint"])

    def test_extract_multifile_abstract_and_clean_title_breaks(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "tex"
            (src / "sections").mkdir(parents=True)
            (src / "main.tex").write_text(
                "\\documentclass{article}\n"
                "\\title{Attention Is All\\\\You Need\\thanks{Equal contribution.}}\n"
                "\\begin{document}\n\\input{sections/abstract}\n\\end{document}\n",
                encoding="utf-8",
            )
            (src / "sections" / "abstract.tex").write_text(
                "\\begin{abstract}We propose a simple network architecture.\\end{abstract}\n",
                encoding="utf-8",
            )
            title, abstract, _, _, _ = fetch_source.extract_tex_metadata(src, ["main.tex"], ["main.tex", "sections/abstract.tex"])
            self.assertEqual(title, "Attention Is All You Need")
            self.assertEqual(abstract, "We propose a simple network architecture.")

    def test_extract_nested_input_abstract_and_block_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "secret.tex").write_text("SHOULD NOT BE READ", encoding="utf-8")
            src = root / "tex"
            (src / "sec").mkdir(parents=True)
            (src / "main.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\n"
                "\\begin{abstract}\\input{sec/0_abstract}\\input{../secret}\\end{abstract}\n"
                "\\end{document}\n",
                encoding="utf-8",
            )
            (src / "sec" / "0_abstract.tex").write_text("Long-horizon world model scaling.", encoding="utf-8")
            _, abstract, _, _, _ = fetch_source.extract_tex_metadata(src, ["main.tex"], ["main.tex", "sec/0_abstract.tex"])
            self.assertIn("Long-horizon world model scaling.", abstract)
            self.assertNotIn("SHOULD NOT BE READ", abstract)

    def test_init_manifest_guards_foreign_schema_and_registers_shared_figures(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            foreign = root / "paper-root"
            foreign.mkdir()
            foreign_manifest = foreign / "source.json"
            original_payload = json.dumps({"version": "0.1", "arxiv_id": "2608.00001", "paper_src": "paper_src"})
            foreign_manifest.write_text(original_payload, encoding="utf-8")

            # Must refuse to overwrite foreign schema without --force
            rc, _, err = quiet_call(fetch_source.main, ["--init-manifest", "--output", str(foreign)])
            self.assertEqual(rc, 2)
            self.assertIn("refusing to overwrite", err)
            self.assertEqual(foreign_manifest.read_text(encoding="utf-8"), original_payload)

            # Writing to scratch dir with --figures-dir succeeds and records shared raster/SVG assets only
            shared = foreign / "figure-assets"
            shared.mkdir()
            (shared / "fig01-overview.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            (shared / "fig01-overview.pdf").write_bytes(b"%PDF-1.4\n")
            (shared / "manifest.json").write_text("{}", encoding="utf-8")
            scratch = root / "tmp-note"
            rc2, _, _ = quiet_call(fetch_source.main, ["--init-manifest", "--output", str(scratch), "--figures-dir", str(shared)])
            self.assertEqual(rc2, 0)
            m = json.loads((scratch / "source.json").read_text(encoding="utf-8"))
            self.assertEqual(m["paper"]["shared_figures"], ["fig01-overview.png"])
            self.assertTrue(m["paper"]["shared_figures_dir"].endswith("figure-assets"))


class BuildPaper(unittest.TestCase):
    def test_init_scaffolds_project_with_arxiv_and_protects_existing(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "my-note"
            rc, _, _ = quiet_call(build_paper.main, ["--init", str(target), "--arxiv", "1706.03762v7"])
            self.assertEqual(rc, 0)
            src = target / "index.src.html"
            self.assertTrue(src.is_file())
            self.assertTrue((target / "figures").is_dir())
            text = src.read_text(encoding="utf-8")
            self.assertIn("<body data-template>", text)
            self.assertIn("https://arxiv.org/abs/1706.03762v7", text)
            self.assertNotIn("0000.00000", text)
            # Refuses overwrite without --force
            rc_dup, _, err = quiet_call(build_paper.main, ["--init", str(target)])
            self.assertEqual(rc_dup, 2)
            self.assertIn("already exists", err)
            # Overwrites with --force
            rc_force, _, _ = quiet_call(build_paper.main, ["--init", str(target), "--force"])
            self.assertEqual(rc_force, 0)

    def test_init_shared_figures_and_no_figures_dir(self):
        with tempfile.TemporaryDirectory() as d:
            t1 = Path(d) / "shared-note"
            rc1, _, _ = quiet_call(build_paper.main, ["--init", str(t1), "--shared-figures", "../figure-assets"])
            self.assertEqual(rc1, 0)
            self.assertFalse((t1 / "figures").exists())
            self.assertIn("../figure-assets/fig-1.png", (t1 / "index.src.html").read_text(encoding="utf-8"))

            t2 = Path(d) / "no-fig-note"
            rc2, _, _ = quiet_call(build_paper.main, ["--init", str(t2), "--no-figures-dir"])
            self.assertEqual(rc2, 0)
            self.assertFalse((t2 / "figures").exists())

    def test_missing_target_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            rc, _, _ = quiet_call(build_paper.main, [str(Path(d) / "empty")])
            self.assertEqual(rc, 2)

    def test_help_documents_cli_options(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as cm:
                build_paper.main(["--help"])
        self.assertEqual(cm.exception.code, 0)
        help_txt = buf.getvalue()
        for opt in ("--shared-figures", "--no-figures-dir", "--strict", "--no-shots"):
            self.assertIn(opt, help_txt)


class Shipped(unittest.TestCase):
    def test_template_structure(self):
        report, _ = lint.lint(SKILL / "assets" / "paper.src.html")
        self.assertEqual({(i[0], i[2]) for i in report.items}, {("warning", "page/template")})

    def test_examples_pass_and_talk_is_current(self):
        for src in sorted((SKILL / "examples").glob("*/index.src.html")):
            for page in (src, src.with_name("index.html")):
                report, _ = lint.lint(page)
                self.assertEqual([i for i in report.items if i[0] == "error"], [], page)
            md = src.with_name("talk.md")
            if md.exists():
                self.assertEqual(talk.Talk(src.with_name("index.html")).build().markdown(), md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
