# 场景索引：内容 → 读者任务 → 构图

## 什么时候读这份文件

接到一篇具体内容、要决定页面怎么排时读：先判定读者的**主任务**，再选通道配置（L1–L10）、首屏、组件与 Pattern。每个场景给出阅读路径、密度、配置、首屏、不要做的事、一个短骨架和最接近的示例页。

这里是路由，不是模板：同一类内容可以落在不同配置，一页可以组合多个配置（例如 L2 外壳里嵌一段 L3 和一块 L6）。通道、外壳与断点的机制见 [layout.md](design/layout.md)，类型画像的依据见 `docs/research/content-landscape.md` §2、§4、§5，组件见 [组件索引](components/index.md)，组合见 [Pattern 索引](patterns.md)。现有配置表达不了内容时，按 [evolution.md](design/evolution.md) 做实验，不硬套最接近的场景。

## 判定表

| 内容 | 主任务（辅任务） | 密度 | 配置 | 首屏 | 示例 |
|---|---|---|---|---|---|
| 编辑长文、随笔 | 跟随论证（被打动） | 低–中 | L1 | 标题 + 导语 + 一张有意义的图 | essay（`examples/essay/index.html`） |
| 研究构想 | 核验（跟随论证） | 中 | L1；长时 L2；机制可用 L3 | 问题、假设、可证伪的预测 | 无专门示例 |
| 论文笔记 | 核验（查找） | 中–高 | L2 | 出处 + 总体判断 + 论证主线 | paper-notes（`examples/paper-notes/index.html`） |
| 学术文章 | 核验（跟随论证、查找） | 高 | L2 + `data-numbered` | 摘要 + 贡献 + 代码与数据入口 | 无专门示例（最接近 paper-notes） |
| 技术教程 | 复现过程（学习） | 中 | L2 + L4 | 能做成什么 + 前提 + 耗时 | tutorial（`examples/tutorial/index.html`） |
| 课程笔记 | 学习与保持（查找） | 中 | L2 | 本讲目标 + 先修 + 位置 | 无专门示例（最接近 paper-notes 的例题与练习） |
| 工程文档、API 参考 | 查找（复现过程） | 高 | L5 + L8 | 版本 + 检索 + 常用任务 | 无专门示例（tutorial（`examples/tutorial/index.html#reference`） 的参考一节用了 `.hs-api`） |
| 数据报告 | 判断并行动（核验、比较） | 中–高 | L7，正文 L1 / L2 | 结论 + KPI + 关键图 | review（`examples/review/index.html#verdict`） 的结论一节 |
| 项目复盘 | 判断并行动（核验） | 中 | L7 + L10 + L8，媒体用 L9 | 预期与实际 + 结论 + 行动项 | review（`examples/review/index.html`） |
| 可探索解释 | 探索（核验） | 中 | 封面 split + L2，仪器在发光板 | 标题旁的可操作仪器 | flagship（`examples/flagship/index.html`） |
| 滚动叙事 | 被引导理解（探索） | 低–中 | L3（嵌在 L1 / L2 里） | 一个问题 + 进入故事的图 | flagship（`examples/flagship/index.html#scrolly`） 的采样一节 |
| 展示、作品 | 被打动（查找作品） | 低 | L9 + 图片或字体封面 | 一件代表作的真实呈现 | review（`examples/review/index.html#evidence`） 的证据一节（L9） |
| 实验台、交互模拟 | 探索（学习、比较） | 中–高 | L2 外壳 + L6 | 模拟什么、能改什么、从哪个预设开始 | motion-lab（`examples/motion-lab/index.html`）、interaction-lab（`examples/interaction-lab/index.html`） |

压力测试页（`examples/stress/index.html`）不是内容类型：它把长标题、中英混排、长 URL、宽表、长代码放进各个配置里检查。

**判定顺序**：先选一个主任务，最多两个辅任务；主任务决定骨架（栏、导航、首屏、路径），辅任务只得到旁路（边注、展开、附录、跳转）。同一个名词可以落在不同位置：写给自己的论文笔记接近参考，写给别人的接近讲解。

---

## 编辑长文、随笔

- **任务与路径**：自愿线性阅读。`情境 → 主张 → 例证 ⇢ 边注 → 转折 → 回望`。
- **配置**：L1 `.hs-article`，整篇衬线 `data-voice="serif"`（标题仍是无衬线）；侧注 `.hs-annotated` + `.hs-sidenote`；图按需进 `.hs-figure--wide` / `--full`；转折用 `hr.hs-asterism`。读者需要回查时才加目录。
- **组件与 Pattern**：`.hs-dek`、`.hs-dropcap`、`.hs-epigraph`、`.hs-pullquote`（只用真实引语）、脚注与参考文献、`.hs-claim`（区分事实与判断）；可选 Layered reading、句中图例 `.hs-key`。
- **首屏**：栏目 + 标题 + 导语 + `dl` 元信息（作者、日期、篇幅），紧接一张承担信息的图。
- **不要**：把论点拆成卡片网格；摘句重复正文；正文逐段淡入；装饰性头图。
- **示例**：essay（`examples/essay/index.html`）：衬线正文、三层阅读深度、地图图 1（`data-hs="draw"`）、题词、首字下沉、侧注、脚注；后半用 Argument spine 与主张卡提出一种笔记格式。

```html
<article class="hs-article" data-voice="serif" data-hs-anchors aria-labelledby="t">
  <header><p class="hs-kicker">随笔</p><h1 id="t">……</h1><p class="hs-dek">……</p><dl class="hs-meta">…</dl></header>
  <figure class="hs-figure hs-figure--wide">……</figure>
  <p class="hs-dropcap">……</p>
  <div class="hs-annotated"><p>……<a class="hs-noteref" href="#sn-1">1</a></p><aside class="hs-sidenote" id="sn-1" data-n="1">……</aside></div>
  <hr class="hs-asterism">
</article>
```

## 研究构想

- **任务与路径**：同行判断问题值不值得做、能否被证伪。`问题 → 现状局限 → 假设 → 机制 → 可检验预测 → 判别实验 → 放弃条件 → 风险`；“什么结果会让我放弃”紧跟预测。
- **配置**：L1；超过三屏、需要回查时 L2。机制图可以放进 L3 sticky 舞台逐步展开。
- **组件与 Pattern**：`.hs-block[data-kind="question|hypothesis|assumption|method|limitation"]`，假设块里用 `.hs-slots` 写“预测 / 放弃条件”；机制图 `.dg-*`；Argument spine；每条初步证据带 `.hs-claim`；反事实控件用 Explorable（输入是假设参数）。
- **首屏**：不用行话说清要做什么；现在怎么做、局限在哪；新在哪里；风险与检验方式。
- **不要**：只有愿景没有可证伪的预测；把预实验写成结论；把解析示意或模拟数值写得像测量。
- **示例**：没有专门页面。essay（`examples/essay/index.html#proposal`） 的“提议”一节与 flagship（`examples/flagship/index.html#summary-title`） 的论证主线可作参照。

```html
<div class="hs-block" data-kind="hypothesis" id="h1">
  <p class="hs-block__head"><span class="hs-block__kind">假设 1</span> <span class="hs-block__name">……</span></p>
  <div class="hs-block__body"><dl class="hs-slots"><div><dt>预测</dt><dd>……</dd></div><div><dt>放弃条件</dt><dd>……</dd></div></dl></div>
</div>
```

## 论文笔记

- **任务与路径**：准确复述一篇工作改变了什么、靠什么机制、证据多强、何时适用。`导读 → 问题 → 方法与机制 → 关键公式 → 实验设置 → 结果 → 消融 → 局限 ⇢ 笔记者评论`。读者常直接跳到结果或局限，每节标题要自足。
- **配置**：L2 `.hs-shell--longform`：左侧 sticky 目录，窄屏用正文内折叠目录；`data-numbered`。
- **组件与 Pattern**：出处放进文首 `.hs-annotated` 的 `.hs-margin`；`.hs-abstract`（TL;DR）；Argument spine；Source pair 分开“论文说 / 我认为”；记号表、定义块、`.hs-algorithm`、`.hs-derivation`；Setup → result → ablation；原图标“图源”，重绘标“据原文重绘”。
- **首屏**：栏目、原题、作者、导语；页边是发表处、arXiv、所依据的版本；元信息里写阅读状态（哪些节精读、哪些没核对）；引用格式；论证主线。
- **不要**：复述摘要而不解释机制；把作者声称当作已验证（用 `cited` / `measured` 区分）；丢掉数据集、预算等条件；评论与原文混写。
- **示例**：paper-notes（`examples/paper-notes/index.html`）（Adam）：逐行读算法 1、偏差修正的预测题、手算两步与变式练习、玩具复现、反例复现、复现说明。

```html
<div class="hs-shell hs-shell--longform">
  <nav class="hs-rail hs-rail--sticky" aria-label="本文目录"><div class="hs-toc" data-hs="toc"><ol>…</ol></div></nav>
  <article class="hs-article" data-hs-anchors data-numbered>
    <header class="hs-annotated"><div><p class="hs-kicker">论文笔记</p><h1 lang="en">……</h1><p class="hs-dek">……</p></div><aside class="hs-margin" aria-label="出处"><dl>…</dl></aside></header>
    <div class="hs-abstract"><span class="hs-abstract__label">TL;DR</span><p>……</p></div>
    <section class="hs-summary" aria-labelledby="s"><h2 id="s" data-unnumbered data-hs-no-anchor>论证主线</h2><ol class="hs-spine">…</ol></section>
    <details class="hs-toc hs-toc--inline hs-rail--inline-only"><summary>目录</summary><ol>…</ol></details>
  </article>
</div>
```

## 学术文章

- **任务与路径**：审稿人与同行检验定义、推导、实验和结论，并能引用到具体位置。`摘要 → 引言 → 定义与记号 → 方法或定理 → 实验 → 结果 → 讨论与局限 → 结论 ⇢ 附录与证明`；实际阅读多是“摘要 → 图 → 结论 → 方法”的跳读。
- **配置**：L2 + `data-numbered`；边栏通道放旁注、小图与图注；长公式在自身容器横滚；图表进 wide。打印是一等输出。
- **组件与 Pattern**：`.hs-abstract`、贡献列表（`ol`）、`.hs-notation`、`.hs-block[data-kind="definition|theorem|lemma|proof"]`、编号 `.hs-equation` 与交叉引用、`.hs-derivation`、`.hs-results` / `.hs-ablation`、`.hs-bibliography`；Definition on demand；Claim–evidence。
- **首屏**：标题、作者与单位、日期与版本；“语境—内容—结论”的摘要；贡献；代码与数据入口；引用方式。
- **不要**：记号散落不集中定义；图注只有标题；结论强于证据；局限一笔带过；只能经交互才能看到的结论。编号手写或由构建脚本生成（共享层没有自动编号）。
- **示例**：没有专门页面；paper-notes（`examples/paper-notes/index.html#notation`） 的记号、定义、算法与推导最接近，flagship（`examples/flagship/index.html#division`） 示范编号章节、定义与性质。

## 技术教程

- **任务与路径**：在作者引导下做出一个能运行的最小结果，并理解为什么。`目标与终态 → 前提 → 最小例子 → 逐步扩展（做 → 看到 → 解释）→ 常见错误 → 下一步`；读者从终端回到页面时，步骤编号是落脚点。
- **配置**：L2 外壳 + L4 Procedure：`ol.hs-steps` 与代码、终端放进 `.hs-lane-wide`。
- **组件与 Pattern**：Procedure loop（步骤 → 代码 → 终端 → 检查点）；`.hs-tree`、`.hs-debug`、`.hs-api` + `.hs-params`、手风琴 FAQ；终态用发光板 Explorable 放在最前（“先看结果”）。
- **首屏**：`.hs-doc-head`：读者需要会什么、环境、会写出什么、更新日期；紧接终态。
- **不要**：用“显然”省步骤；输出与代码对不上（输出必须是实际运行结果）；把静态高亮的代码称为可运行；出错后没有恢复路径。
- **示例**：tutorial（`examples/tutorial/index.html`）（字节级 BPE）：“先看结果”切分器、七步与检查点、调试一节、参考一节、FAQ、完整代码、复现说明。

```html
<article class="hs-article" data-hs-anchors>
  <header class="hs-doc-head hs-lane-page"><p class="hs-kicker">教程</p><h1 class="hs-title">……</h1><p class="hs-dek">……</p><dl class="hs-meta"><div><dt>读者</dt><dd>……</dd></div><div><dt>环境</dt><dd>……</dd></div></dl></header>
  <figure class="hs-plate hs-plate--lit hs-lane-wide hs-explorable">……终态……</figure>
  <ol class="hs-steps hs-lane-wide">
    <li id="step-1" aria-current="step"><div class="hs-step__body"><h3 class="hs-step__title">……</h3><figure class="hs-code">…</figure><figure class="hs-terminal">…</figure><div class="hs-checkpoint"><p><strong>检查点：</strong>……</p></div></div></li>
  </ol>
</article>
```

## 课程笔记

- **任务与路径**：建立概念体系、复算例题、独立完成变式，日后还能复习。`目标 → 先修回顾 → 动机问题 → 定义 → 例题 → 推导与性质 → 变式练习 ⟲ 定义 → 小结 → 提取练习`。
- **配置**：L2；边栏放术语回顾与“回到定义”；打印重要性高。
- **组件与 Pattern**：Definition on demand（`data-hs-def` 回看 + 记号表）；Worked example → exercise；Predict then reveal（不计分）；`.hs-summary` 小结；跨章共用一张记号表。
- **首屏**：本讲目标、先修内容及链接、在整门课中的位置（面包屑 `.hs-breadcrumb` 与上一讲 / 下一讲 `.hs-pager`）。
- **不要**：只有定义没有例题；例题跳步；练习与讲解脱节；自动播放的过程动画；用答题特效代替解释。
- **示例**：没有专门页面；paper-notes（`examples/paper-notes/index.html#predict`） 的预测题、例题与变式练习（`examples/paper-notes/index.html#ex-worked`） 是这一场景的单元。

## 工程文档、API 参考

- **任务与路径**：找到一个接口或配置并正确使用。`检索或导航 → 条目 → 签名与参数 → 示例 → 错误与边界 ⇢ 概念 ⇢ 相邻条目`。
- **配置**：L5 `.hs-shell--docs`：左栏导航，正文 44em（`--measure-docs`），≥1440px 右栏本页目录（1024–1439px 没有右栏，要自己放正文内目录）；固定字段用 L8 `dl.hs-spec`。
- **组件与 Pattern**：`.hs-breadcrumb`、`.hs-api`（签名 + 徽章 + 参数表）、`.hs-params`、`.hs-tabs[data-sync]`（各平台写法）、`.hs-callout`（技术说明、弃用）、`.hs-pager`、命令菜单（可用 `data-hs-command-index` 追加其他页面的条目）。
- **首屏**：这是什么、适用哪个版本；检索入口；快速开始。
- **不要**：把教程、操作指南、参考、解释混写；示例与当前版本不符；只有签名没有用法与边界；装饰性入场动画。
- **示例**：没有专门页面，L5 外壳尚无示例使用；tutorial（`examples/tutorial/index.html#reference`） 的“参考”一节示范 `.hs-api` 与参数表。多级折叠导航树用 `nav.hs-doctree`，窄屏站点菜单由 `hs-navigation.js` 自动从 `.hs-nav` 生成抽屉（见 [navigation.md](components/navigation.md)「文档导航树」「页头、导航条与品牌」）；窄屏下文档导航树的放置方式见「未实现 / 组合方式」。

```html
<div class="hs-shell hs-shell--docs">
  <nav class="hs-rail hs-rail--sticky" aria-label="文档">…</nav>
  <article class="hs-article" data-hs-anchors>
    <nav class="hs-breadcrumb" aria-label="位置"><ol>…</ol></nav>
    <h1>……</h1>
    <details class="hs-toc hs-toc--inline"><summary>本页目录</summary><ol>…</ol></details><!-- 1024–1439px 没有右栏，正文内目录保留 -->
    <section class="hs-api" id="api-x" aria-labelledby="api-x-t">…</section>
  </article>
  <nav class="hs-rail hs-rail--toc" aria-label="本页目录"><div class="hs-toc" data-hs="toc"><ol>…</ol></div></nav>
</div>
```

## 数据报告

- **任务与路径**：先知道数据支持什么结论、有多确定，再按需核对。`结论与关键指标 → 口径与来源 → 关键图 → 解释与机制 → 分组与稳健性 → 局限 → 明细与方法`；决策者停在任意一层。
- **配置**：L7 `.hs-briefing` 开篇，正文用 L1 或 L2；多视图同屏时才用 `.hs-dash`（不等跨度）。
- **组件与 Pattern**：Answer-first briefing；`.hs-kpis`（值、单位、分母、基线，一组最多一个 `data-emphasis`）；`HS.chart` 或构建期 SVG（`.ch-*`）+ 图上注释；`.hs-insight` 每节一个；可排序筛选的 `.hs-table`；方法与分母说明；数据下载链接。
- **首屏**：一句结论（衬线）、决定判断的少数 KPI、相对基线的变化、样本量与时间范围。
- **不要**：堆指标卡而没有结论；分母不可见；截断坐标轴；颜色是唯一编码；百分比与百分点混用；用动画做分析比较；关键结论放进 tooltip。
- **示例**：review（`examples/review/index.html#verdict`） 的“结论”一节：一句结论、KPI 带、洞见句；flagship（`examples/flagship/index.html#entropy`） 的 KPI 带与表是局部参照。

```html
<section class="hs-briefing" aria-labelledby="v">
  <p class="hs-briefing__verdict" id="v">一句结论。<span class="hs-claim" data-claim="measured">实测</span></p>
  <div class="hs-kpis" role="group" aria-label="口径说明" style="--hs-kpi-count: 3">…</div>
  <figure class="hs-figure hs-figure--wide">…</figure>
  <div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="cap">…</div>
</section>
```

## 项目复盘

- **任务与路径**：把目标、过程、证据与决策连起来，得出可执行的改进。`预期 vs 实际 → 关键节点 → 原因分析 → 决策回顾 → 教训 → 行动项`。
- **配置**：顶部 L7（预期与实际、结论）；过程用 L10 `.hs-chronicle`（`ol.hs-timeline--dated` + sticky 详情）；事实字段用 L8 `dl.hs-spec`；前后对比、截图用 L9 `.hs-exhibit` 或 `.hs-compare-media`。
- **组件与 Pattern**：Decision record（`.hs-adr`，含当时的备选）；目标—结果对照表；行动项写负责人、状态、检验方式（`.hs-table` + `.hs-badge`）；原因写成段落，不拆成要点。
- **首屏**：预期与实际、最重要的几条结论、谁需要做什么。
- **不要**：有时间无原因的流水账；归咎个人；教训没有负责人与检验方式；只记最终方案、不记当时的不确定性；用动画速度暗示实际耗时。
- **示例**：review（`examples/review/index.html`）（html-style 对自身的复盘，数字全部从仓库现状与浏览器实测得出）：结论（`examples/review/index.html#verdict`）用 L7，做了什么（`examples/review/index.html#built`）用 L8 规格表，证据（`examples/review/index.html#evidence`）用 L9 展品墙与仪表盘面板，怎样装配（`examples/review/index.html#chronicle`）用 L10：时间轴的每一项是一个层叠层（按生效顺序，不是按日期），详情窗格里是可回放的装配过程，关键决策（`examples/review/index.html#decisions`）用决策记录。L10 的时间轴不限于日期：任何有先后的序列（阶段、版本、层次）都可以作为条目。

```html
<div class="hs-chronicle">
  <ol class="hs-timeline hs-timeline--dated">
    <li aria-current="true"><time datetime="2026-11-23">11 月 23 日</time><div><p class="hs-timeline__title">……</p><p class="hs-timeline__body">……</p></div></li>
  </ol>
  <div class="hs-chronicle__detail">…选中阶段的详情…</div>
</div>
<dl class="hs-spec"><div><dt>范围</dt><dd>……</dd></div><div><dt>状态</dt><dd>……</dd></div></dl>
```

## 可探索解释

- **任务与路径**：建立对一个系统的直觉，或检验论证换一组假设后是否成立。`可静态阅读的论证 → 嵌入的可调例子 [调整] → 后果 → 作者提出下一个问题`。
- **配置**：split 封面（文字 | 发光板仪器）+ L2 外壳；正文里的数字用 `.hs-var` 与仪器同源；默认状态就是主论证状态。
- **组件与 Pattern**：Explorable、Martini glass、句中图例、预设与复位；打印与无 JS 时保留默认值与参数说明。
- **首屏**：要理解的系统、能改什么（参数、单位、范围）、作者的默认设定与结论。
- **不要**：没有引导的控件堆；参数变了文字结论不变（文字与模型不同源）；隐藏模型假设；回不到默认状态。
- **示例**：flagship（`examples/flagship/index.html`）（温度）：封面仪器、KPI 与正文数字同源、滚动叙事一节、模拟实验的设置卡与结果表。

```html
<section class="hs-cover hs-cover--split hs-container" aria-labelledby="t">
  <div class="hs-cover__text"><p class="hs-kicker">可操作的随笔</p><h1 class="hs-title hs-title--display" id="t">……</h1><p class="hs-dek">……</p><dl class="hs-meta">…</dl></div>
  <figure class="hs-plate hs-plate--lit hs-explorable hs-cover__media" id="model">…控件、读数、预设…</figure>
</section>
<div class="hs-shell hs-shell--longform">…</div>
```

## 滚动叙事

- **任务与路径**：被引导看到数据中的一个故事。`开场问题 → [滚动] 状态 1 → 状态 2 → … → 结论 → 开放探索 → 方法与数据`；每一步只引出一个观察。
- **配置**：L3 `.hs-scrolly`（≥1024px 步骤在左、舞台在右；以下舞台在上、最高 52vh），嵌在 L1 / L2 的正文里，通常放进 `.hs-lane-wide`。
- **组件与 Pattern**：Scrollytelling（步骤激活由页面脚本完成，共享层没有步进模块）；Storyboard fallback；结尾转 Explorable 或方法节。
- **首屏**：一句话说清问题、为什么与读者有关、一个进入故事的视觉。
- **不要**：劫持或改变滚动；一次改变多个编码；关键信息只出现在过渡中间；默认视图诱导错误结论。
- **示例**：flagship（`examples/flagship/index.html#scrolly`） 的“采样”一节：五步切换温度，每一步的数字也写在步骤文字里。

```html
<section class="hs-scrolly hs-lane-wide" aria-label="分步演示：……">
  <div class="hs-scrolly__stage"><figure class="hs-plate hs-plate--lit">…</figure></div>
  <div class="hs-scrolly__steps">
    <div class="hs-scrolly__step"><p>第一步的观察，数字写在这里。</p></div>
    <div class="hs-scrolly__step"><p>……</p></div>
  </div>
</section>
<!-- 当前步由页面脚本设置（例如 IntersectionObserver 写 data-current），舞台随之更新 -->
```

## 展示、作品

- **任务与路径**：感受作品，理解意图、本人角色与制作方式。视觉随笔 `开场图像 → 文图交替 → 高潮 → 收束`；作品集 `索引 → 作品 → 过程、角色与结果 → 下一件`。
- **配置**：L9 `.hs-exhibit`（≥768px 为 12 列，`data-span="4|5|6|7|8"`、`data-offset="1|2|5|7"` 在此生效；更窄时单列）放在 `.hs-lane-full` 或 `.hs-band` 里；`.hs-cover--image` 或 `--type` 开场；`.hs-fullmedia` 改变节奏。
- **组件与 Pattern**：灯箱（`data-hs="lightbox"` + `.hs-thumb`）、`.hs-compare-media`、`.hs-gallery`、`.hs-vtimeline`、`.hs-poster`（全页唯一的大胆之处）；展签没有专属类，写进 `figcaption` 里的 `dl.hs-meta` 或 `.hs-spec`。
- **首屏**：谁的什么作品、一件代表作的真实呈现、浏览方式。
- **不要**：把作品裁成统一比例的卡片；给作品染品牌色；自动轮播；接管滚轮的横向滚动；缺少本人角色、替代文本与版权信息。
- **示例**：review（`examples/review/index.html#evidence`） 的“证据”一节（截图展品墙 + 灯箱 + 前后对比）；interaction-lab（`examples/interaction-lab/index.html#gallery`） 的灯箱、轮播与前后对比是可复用的部件演示。
- **跨度与偏移可以同时写**：`data-span` 写成 `grid-column: auto / span N`（跨度作为终点），`data-offset` 只改起点，所以 `data-span="8" data-offset="2"` 从第 3 列起占 8 列（夹具实测：1440px 下宽 950px、起点 245px，与 12 列网格的计算值一致）。

```html
<div class="hs-lane-full"><div class="hs-exhibit hs-container">
  <figure data-span="7"><button class="hs-thumb" type="button">…</button><figcaption><dl class="hs-meta"><div><dt>年份</dt><dd>…</dd></div><div><dt>本人角色</dt><dd>…</dd></div></dl></figcaption></figure>
  <figure data-span="4" data-offset="7">…从第 8 列起占 4 列…</figure>
</div></div>
```

## 实验台、交互模拟

- **任务与路径**：操作模型来测量、比较、建立直觉。`预设 → [调参并运行] → 读数与图 → [保存快照] → 并排比较 → 说明与边界`。
- **配置**：L2 外壳组织多个实验，每个实验用 L6 `.hs-workbench`（≥1024px 左列控件与读数、右列舞台；窄屏舞台 → 控件 → 读数），放在发光板里。
- **组件与 Pattern**：`data-hs="playback"` 回放、`HS.explorable`、视窗 `.hs-viewport`、Storyboard fallback、规格表写模型简化与参数范围；快照对比没有共享实现（见 [Pattern 索引](patterns.md) C 类）。
- **首屏**：模拟什么系统、做了哪些简化；能改什么、测什么、单位；从哪个预设开始。
- **不要**：不说明模型简化；读数没有单位；无法暂停的自动循环；只能拖动不能输入数值；改参数后残留旧计时器。实验室以外的页面不要借用实验台的编排密度（每页最多一个编排动效）。
- **示例**：motion-lab（`examples/motion-lab/index.html`）（工作台、回放与分镜、减少动态矩阵）、interaction-lab（`examples/interaction-lab/index.html`）（状态、浮层、导航、数据交互、媒体与空间、键盘与触控总表）。

```html
<figure class="hs-plate hs-plate--lit" aria-labelledby="b1">
  <div class="hs-plate__head"><h3 class="hs-plate__title" id="b1">……</h3><p class="hs-plate__hint">单步、拖动或播放；不会自动开始</p></div>
  <div class="hs-workbench">
    <div class="hs-workbench__controls">…控件与预设…</div>
    <div class="hs-workbench__stage">…舞台…</div>
    <div class="hs-workbench__readout">…读数（带单位）…</div>
  </div>
</figure>
```

---

## 所有场景共用的规则

- **窄屏**：边注落到段后、不隐藏；外壳侧栏 <1024px 隐藏，换成正文内折叠目录与命令菜单；并排结构 <768px 或 <1024px 上下堆叠，工作台舞台在前；宽表与代码在自身容器里横滚（[layout.md](design/layout.md) §8）。
- **打印**：发光板印成纸面，控件隐藏，折叠内容展开；每个动态对象要有静态终态或分镜（[layout.md](design/layout.md) §9）。
- **首屏契约**：所有类型的首屏都回答是什么与范围、给谁与前提、回报、状态（日期、版本、测量还是推测）、入口（`docs/research/content-landscape.md` §1.3）。
- **一页只在一个地方用力**：封面仪器、海报、滚动叙事三者择一作为全页的大胆之处（[philosophy.md](design/philosophy.md) §7）。
