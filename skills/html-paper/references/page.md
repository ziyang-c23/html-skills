# 页面契约：三层阅读页怎样用 html-style 搭

## 什么时候读这份文件

写或改一页论文阅读页时读。这里规定页面有哪些部分、部分之间怎样对应、三层阅读深度怎样切换、每部分用 html-style 的哪个组件表达；`scripts/lint.py` 检查的就是这里的约束。多源取材见 [intake.md](intake.md)，读论文的方法见 [reading.md](reading.md)；组件的样式与行为以 html-style 的 [components](../../html-style/references/components/index.md)、[patterns](../../html-style/references/patterns.md) 与 [layouts](../../html-style/references/layouts.md)「论文笔记」为准，这里不重写。

## 1. 外壳

页面是 html-style 的 L2 长文外壳：左侧 sticky 边栏（放置阅读深度切换与目录），窄屏换成正文内的阅读深度切换与折叠目录；文章加 `id="paper" data-hs-anchors data-numbered`。源文件 `<名>.src.html` 按 html-style [SKILL.md](../../html-style/SKILL.md)「工作流」的约定写，从 [assets/paper.src.html](../assets/paper.src.html) 复制：

```html
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script data-hs-boot></script>                         <!-- 在任何样式与脚本之前 -->
  <title>…</title> …
  <link rel="stylesheet" href="html-style:assets/css/html-style.css">
  <style>@layer page { … }</style>                       <!-- 可选，见 §10 -->
  <script src="html-style:assets/js/html-style.js" defer></script>
  <script src="html-style:assets/js/hs-navigation.js" defer></script>   <!-- 目录、查找、回到顶部 -->
  <script src="html-style:assets/js/hs-reading.js" defer></script>      <!-- 分层阅读、预测题、证据追踪、引用与定义预览 -->
  <script src="html-style:assets/js/hs-media.js" defer></script>        <!-- 原图灯箱放大 -->
  <script src="html-style:assets/js/hs-motion.js" defer></script>       <!-- 表格 FLIP 排序与克制动效补间 -->
  <script src="html-style:assets/js/hs-data.js" defer></script>         <!-- 小数点对齐、可排序表格 -->
</head>
<main id="main" class="hs-main"><div class="hs-shell hs-shell--longform">
  <div class="hs-rail hs-rail--sticky">
    <!-- 宽屏阅读深度切换（data-hs="depth" data-target="#paper"） -->
    <nav aria-label="本文目录"><div class="hs-toc" data-hs="toc"><ol data-toc="3"></ol></div></nav>
  </div>
  <article class="hs-article" id="paper" data-hs-anchors data-numbered>
    快速层：header、#overview、#map、窄屏阅读深度切换、正文内目录 <details class="hs-toc hs-toc--inline hs-rail--inline-only"><ol data-toc></ol></details>
    深入层：六个 h2 章节（细读细节标 data-layer="deep" data-fold="…"）
  </article>
</div></main>
```

目录由 `build.mjs` 从 h2 与 h3 生成，不手写。章节写成文章的直接子元素（h2 与内容平铺，不包 `section`），这样 html-style 的通道（text / wide / margin）才生效。

## 2. 快速层：首屏

| 部分 | 写法 | 要点 |
|---|---|---|
| 文首 | `header.hs-annotated#top`：`.hs-kicker`、`h1.hs-title`、`.hs-dek`、`dl.hs-meta`；页边 `aside.hs-margin` 里再放一个 `dl.hs-meta` | 标题写“简称：准确的研究主题”（一个全角冒号）；`.hs-dek` 写原题并标 `lang`；元信息写作者、发表、依据版本、阅读状态（含哪些精读、哪些未核对、多源取材覆盖面）；页边按实际所有写论文、论文集 / OpenReview、项目页、官方代码、作者博客 / 演讲、引用格式（`#cite`）的链接（没有的删掉） |
| TL;DR | `section.hs-abstract#overview`，标签 `.hs-abstract__label` 写 `TL;DR`，正文一个 `p`；下方可接 `<details id="original-abstract">` 保留英文 / 原文 Abstract | 一段综合；带主张强度标签（html-style 要求摘要与首屏结论标注）。TL;DR 是笔记作者的综合，标 `inferred`，不标 `cited`；原文 Abstract 保持原文不意译 |
| 全篇主线 | `section.hs-summary#map` > `h2`（`data-unnumbered data-hs-no-anchor data-toc-skip`）+ `ol.hs-spine` | 每个 `li`：`.hs-spine__role` 写方法单元名；`.hs-spine__text` 以 `<strong>` 写关键数字或特性，接一句话，末尾链接到方法小节（`§2.n`） |
| 关键结果 | `#map` 里、`ol.hs-spine` 之后的 `.hs-insight` | `__figure` 写数字与单位，`__text` 写结论并带主张标签，`__basis` 写条件、原文位置与指向实验小节的链接 |

## 3. 深入层：固定章节

| id | 名称 | 内容 | 编号 |
|---|---|---|---|
| `background` | 背景与动机 | 任务与要求、关键对照、研究问题；一章连贯的论证，不设 h3，也不拆成编号的子步骤 | 1 |
| `method` | 方法与机制 | 每个方法单元一个 h3，与全篇主线同名同序；实现、代码差异与部署细节写成所属单元下的 h4 或提示框，不另开单元 | 2 |
| `experiments` | 实验与分析 | 章首的实验图谱 `table#experiment-map`，然后每组实验一个 h3，与图谱同名同序 | 3 |
| `value` | 总结与讨论 | 四个固定正交核心 h3：`#value-contribution` 贡献边界与可复现性、`#value-review` 创新模式与审稿评估（含 `PC vs Society`）、`#value-writing` 叙事结构与写作分析、`#value-lineage` 研究脉络与后续演进（方法论与各节职责见 [reading.md](reading.md)「价值分析」；末尾可按需追加 `#value-*` 专题） | 4 |
| `authors` | 作者与团队 | 资料区：人物与团队卡片 | 不编号（`data-unnumbered`） |
| `sources` | 原始来源 | `section.hs-bibliography` 的标题；第一条是论文本身，其后按首次引用顺序排列前驱、代码、评审、作者解读与后续工作 | 不编号（参考文献区自动不编号） |

章节名与四个核心讨论小节的名称在中文页面里固定。**英文或其他语言页面**：将 `<html lang="en">`（或对应 BCP 47 码）写在根元素，保持全部固定 `id`（六个 `h2`、四个 `#value-*`、`#overview`、`#map`、`#experiment-map`、`#rq`）与 `.hs-abstract__label`（`TL;DR`）不变，可见标题与界面文字译为目标语言；`lint.py` 与 `talk.py` 会按 `lang` 自动切换为英文校验口径与英文分句输出。h2 只有这六个（加上 `#map` 里的标题）；方法单元、实验组、额外 `#value-*` 专题与作者数量按论文实际增减。每节坚持“一节一视角、精炼克制”，不在同一小节堆砌多余卡片与表格。

## 4. 三层阅读深度与按需展开

页面使用 html-style 的 [Layered reading](../../html-style/references/patterns.md)「Layered reading」（`data-hs="depth"` + `data-layer="read|deep"`）在深入章节内部提供**三档读法切换（`略读 / 通读 / 细读`）**（各层内容分工见 [reading.md](reading.md)「各部分要建立什么与三层深度切分」）：

- **控件位置与同步**：宽屏（≥1024px）放左侧 sticky 边栏目录上方（`.paper-depth--rail`），窄屏放 `#map` 下方、正文内目录之前（`.paper-depth--head`）；均指向 `data-target="#paper"`，`hs-reading.js` 自动同步状态、保持阅读行位置并记忆偏好。无 JS 和打印时控件隐藏、三层全部展开。
- **档位、取值与容器包装**：提供 `value="skim"`、`value="read"`、`value="deep"`（默认 `checked`）。块属性**只允许 `data-layer="read"` 或 `data-layer="deep"`**（均建议配 `data-fold="折叠提示"`）。把多个相邻块或 `.hs-block` 卡片放进 `data-layer` 时，务必外包 `<div class="hs-flow" data-layer="...">`（宽表/作者卡另加 `.hs-lane-wide`），既保块间距，也防 `deep` 左侧细条压平圆角边框。
- **硬性底线**（`lint.py` 的 `reading/depth` 拦截）：`#overview`、`#map`、`#key-result`、`#rq`、`#experiment-map`、`#value-contribution`、`[data-kind="limitation|failure"]`、`#sources` 以及任何章节标题和单元导语段绝不放进 `[data-layer]`；启用三档切换时 `read` 与 `deep` 均须非空，且层外不写指向折叠内文的悬空衔接。
- **辅助折叠 `details`**：原文 Abstract、长超参明细表或辅助证明放进原生 `<details>`，`<summary>` 写清展开后看到什么（打印时自动展开）。

## 5. 一致性约束（lint.py）

`lint.py` 支持 `--strict`（警告也返回退出码 1），直接作用于源文件 `*.src.html` 或成品 `*.html`：

| 规则 | 约束 |
|---|---|
| `page/shell`、`page/toc` | 文章在 `.hs-shell--longform` 里；侧栏（`.hs-rail .hs-toc`）与正文内目录（`details.hs-toc--inline`）都有 `<ol data-toc>`（成品里是生成的链接） |
| `page/placeholder`、`page/raw-tex` | 删掉 `data-template` 后，不得在标题、元信息、正文或页脚残留 `0000.00000` 占位 arXiv 链接、`{{...}}` 标记或模板引导占位句；HTML 文本中误写裸 `$TeX$` 时提醒改用 `<span data-tex="...">` |
| `quick/head` | 一个 h1，中文页格式“简称：准确的研究主题”；文首页边有指向论文的外部链接 |
| `quick/overview` | 首章之前有 `.hs-abstract`，标签为 `TL;DR`，一个段落，带主张标签；篇幅明显偏离建议区间时提醒（中/英文分别判定） |
| `quick/map`、`quick/key-result` | `#map` 的每条主线有单元名、关键数字、一句话和链接；关键结果有三个部分、主张标签和指向 `#experiments` 的链接 |
| `chapters/*` | 六个 h2 的 id 与顺序；中文名称；编号与不编号 |
| `method/spine-sync` | 主线条目的单元名 = 方法 h3 的文字，顺序相同，链接指向同位置的 h3 |
| `experiments/map` | `#experiment-map` 在第一个实验小节之前；每行第一格链接的目标与文字 = 实验 h3 的 id 与文字，顺序相同 |
| `value/sections` | 四个固定核心小节顺序与名称如 §3（其后可追加 `#value-*` 专题小节） |
| `reading/depth`、`reading/depth-wrap` | `[data-layer]` 取值仅限 `read` 或 `deep`；所有 `[data-hs~="depth"]` 控件必须用 `data-target`（禁用 `data-hs-target`）指向文章、用 `.hs-segmented` 包裹单选组、具备完整档位且多控件不共用 radio `name`；核心结构、局限块与导语段不得放进 `[data-layer]`；声明三档时若任一层为空则提醒；`data-layer="deep"` 直接写在 `.hs-block` 上时提醒外包 `.hs-flow` |
| `components/*` | 每个 `<details>` 须有非空直接子元素 `<summary>`；每个 `.hs-block` 须含 `.hs-block__body` 且 `data-kind` 合法；`dl.hs-slots` / `dl.hs-meta` / `dl.hs-setup` 的每对 `<dt>/<dd>` 须包在直接子 `<div>` 内 |
| `predict/structure` | 每个 `.hs-predict` 至少含 2 个 `[data-option]` 按钮、恰好 1 个 `[data-correct]` 选项，且 `.hs-predict__reveal` 有解释文案且不带 `hidden`（保障无 JS 与打印可见） |
| `editorial/sidenote-ref`、`editorial/ui-chatter`、`layout/nested-box` | 编号边注 `.hs-sidenote[data-n][id]` 需有对应 `.hs-noteref`；图注与表题不得写“点击列头可排序”“点按放大”等界面操作旁白；`.hs-plate` / `.hs-summary` 内不得再嵌套 `.hs-plate` / `.hs-summary` / `.hs-case`（防大框套小框） |
| `talk/lead`、`toc/heading-length` | 前四章的 h2 与每个 h3 之后第一块是导语段 `p`（可包在 `.hs-annotated` 里），超过口述预算时提醒（中文 260 字 / 英文 650 字符）；中文 h3 标题尽量 ≤10 字保侧栏目录单行 |
| `figures/*` | 每个 figure 有 `figcaption` 与 `.hs-label`；图有 `.hs-source`；位图有 `alt`；多图 `.hs-figure` 建议用 `.hs-panels` 并排；`button.hs-thumb` 外层须声明 `data-hs="lightbox"`；`<figure>` 内禁止用 `<a href>` 指向本地图片/PDF（`figures/local-link` 拦截）；每张表有 `caption`；可排序表（`data-hs="table"` + `data-sort`）的 `tbody` 不含 `colspan > 1`；`table.hs-results` 带 `↑`/`↓` 列同组内 `data-best` 不得标多个不等值或非最优纯数值 |
| `links/section-number`、`links/interactive-target` | 文字是“§n.m”的页内链接与目标标题实际编号一致；`data-hs-def` 与 `data-hs-trace` 中的 `#id` 目标必须存在 |
| `cite/*` | `.hs-cite` 指向参考文献的条目，开头的数字等于条目序号；除 `.hs-cite--author` 外文本不得自写 `[...]`（避免 CSS 叠加成 `[[1]]`） |
| `authors/profiles`、`sources/bibliography` | 作者区至少一张 `.hs-case`，每张有姓名与带链接的 `.hs-source`；参考文献每条有 id，第一条链接到论文 |

主线条目与方法小节、图谱与实验小节“同名同序”是这一页能被快速读、也能被准确深读的关键：读者在首屏看到的每个名字，都能在目录和正文里找到同一个名字。

## 6. 哪个组件表达哪部分

下表是可选的组件菜单，不是每个单元都要填满的清单：一个单元只用讲清它所需的那几样，不为展示组件而堆砌。

| 内容 | html-style 组件 |
|---|---|
| 论文原文摘录与精读解读 | Source pair `.hs-source-pair`（patterns；左侧保留原文并标 `lang` 与节号，右侧写中文解读） |
| 边注与旁支说明（来源考证、作者博客补充） | `.hs-annotated` + `.hs-sidenote[data-n]` / `.hs-margin`（editorial） |
| 版本数字差异、代码—论文工程差异、评审补充提醒 | `.hs-callout[data-kind="warning\|info"]`（editorial） |
| 研究问题、定义、假定、例题、局限、失效情形 | `.hs-block[data-kind="question\|definition\|assumption\|example\|limitation\|failure"]`（research）；给核心定义块加 `id`，后文用 `<a class="hs-term" href="#def-…" data-hs-def="#def-…">` 触发点击预览（editorial、`hs-reading.js`） |
| 论断与图表联动追踪 | 在紧邻图表或结果表的分析段上加 `data-hs-trace="#fig-…, #tab-…"`，悬停或聚焦时高亮对应证据对象（patterns、`hs-reading.js`） |
| 反直觉消融的直觉自测 | Predict then reveal `.hs-predict.hs-plate.hs-plate--outline[data-hs="predict"]`（patterns，不给 `__reveal` 加 `hidden`；桌面端选项自动等宽单行排布，文案须简短对称、控制在 10 字以内以确保 ≥768px 全部单行等高不折行） |
| 记号 | `table.hs-table.hs-notation`（research） |
| 公式 | `.hs-equation` 内写 `data-tex`（块级加 `data-display="true"`），编号手写，`__note` 写原文式号；超长公式用 `\begin{aligned}` 换行避免横向裁切（research） |
| 决定结论的推导 | `ol.hs-derivation`，每行 `__expr` + `__why`（research；长推导可放 `data-layer="deep"`） |
| 伪代码 | `figure.hs-algorithm`（research；行号自动挂在左槽，行内可自由混排 `.kw`、`.cm` 与 `data-tex`，子缩进用 `li[data-indent="1..3"]`） |
| 实验条件与规模（按需选用，不与主表重复） | `dl.hs-setup` 写具体实验条件，原文没报告的字段写 `dd[data-missing]`；`.hs-kpis` 与 `.hs-statbar` 仅在提供主表未展示的新维度时选用，避免复述主表数据（data、research） |
| 结果与消融表（带小数点对齐 / FLIP 排序） | `table.hs-results`（`td[data-best]`、`tr[data-group-start]`）、`table.hs-ablation`（`td[data-changed]`），数值列头加 `data-align="decimal"`；不含行内 `colspan` 的多行表可加 `data-hs="table"` 与 `th[data-sort="text\|num"]`，配合 `hs-motion.js` 自动 FLIP 排序（research、data） |
| 实验图谱 | `.hs-table-wrap.hs-lane-wide` 里的 `table.hs-table#experiment-map`（data） |
| 贡献边界与可复现性（`#value-contribution`） | 三轴有效性威胁 `.hs-block[data-kind="limitation"]`（主线层）+ REFORMS 产物透明度核查矩阵 `table.hs-table.hs-matrix`（`read` 层，两者分工不互相抄录）（data、research） |
| 创新模式与审稿评估（`#value-review`） | 创新模式与顶会评审评估卡 `.hs-block[data-kind="case"]`（`read` 层，统一 ResearchStudio-Idea 模式与表 7 统计、`Originality / Soundness / Significance` 与 `PC vs Society` 判定）+ 外包 `.hs-flow[data-layer="deep"]` 的 2 条非重叠审稿质询 `#peer-review-qa`（`deep` 层）（research） |
| 叙事结构与写作分析（`#value-writing`） | 四维写作与论证规范分析矩阵 `table.hs-table.hs-matrix`（`read` 层，依据 Troubling Trends / RIGOURATE / ML Communication Norms *TMLR* 2026，逐项锚定英文原句，不另加空泛总结段）（data） |
| 研究脉络与后续演进（`#value-lineage`） | `ol.hs-timeline.hs-timeline--dated` 呈现历史继承与生态里程碑（仅本文一项用默认强调 `.hs-badge`，其余统一 `data-tone="neutral"`）+ 可排序的原文瓶颈与后续改进表 `table.hs-table[data-hs="table"]`（`read` 层，与时间线零重复）+ 可选跨领域范式外溢短析（`deep` 层，仅在有全新跨学科信息时保留）（data、feedback） |
| 作者与团队 | `article.hs-case.hs-lane-wide`：`.hs-case__meta` 写姓名（`strong`）、发表时机构、当前任职；正文 `.hs-flow` 写分工、`.hs-slots` 写代表工作，末尾 `p.hs-source` 写来源（research） |
| 主张强度 | `.hs-claim[data-claim="cited\|measured\|fact\|inferred\|speculation"]`（editorial） |
| 引用与参考文献 | `.hs-cite` 与 `section.hs-bibliography`；BibTeX 用 `figure.hs-code#cite`（editorial、technical） |

## 7. 分享稿单元

前四章的每个 h2 与 h3 都以一段导语开头，这一段能单独当作一页幻灯片的讲稿：完整的句子，主语明确，数字带单位与条件。`scripts/talk.py` 按这个结构提取 Markdown：

| 幻灯片 | 来自 |
|---|---|
| 标题 | h1、`.hs-dek`（原题）、文首与页边的 `dl` |
| TL;DR | `.hs-abstract` 的段落 |
| 背景与动机 | `#background` 的导语与该节的图表 |
| 全篇主线 | `#method` 的导语与每条主线 |
| 每个方法单元 | 主线条目（关键数字、一句话）+ 对应 h3 的导语 + 该节的图表 |
| 每组实验 | 图谱的一行（设置与对照、关键结果）+ 对应 h3 的导语 + 该节的图表 |
| 四个讨论小节（及可选专题） | 导语，以及其中的局限要点、完整评审与 `PC vs Society` 槽位、审稿质询与核查结论、以及含实质脉络的时间线条目 |
| 结语 | 关键结果与 `#value` 的导语 |

图表只取编号与图注第一句；公式成为 `$TeX$`，引用编号去掉，主张标签保留为“〔推断〕”式的标记；评审槽位（`dl.hs-slots`）与时间线正文（`.hs-timeline__body`）完整保留，使 `talk.md` 既可作口述稿，也可直接作为下游幻灯片（如 Beamer）的结构化选材骨架。讲稿读起来不顺时改页面的导语段，再重建、重新提取，不直接改 `talk.md`。

## 8. 图

- 原图按 [intake.md](intake.md) 准备：若上游已备齐共享原图库（如多产物流程的 `../figure-assets/`），直接按相对路径引用已核验 PNG（`build.mjs` / `export.py` 会自动将其 base64 内联进单文件成品），仅将笔记专用图放进 `figures/`；独立任务则优先从 arXiv 源文件取原件写进 `figures/`。透明底在深色主题和放大层里会看不清，转成白底；只裁掉空白边，不改内容。图注的来源行写明原图编号、版本与页码，以及做过的处理。
- 写法：`figure.hs-figure[data-hs="lightbox"]` > `.hs-figure__frame` > `button.hs-thumb` > `img`（带 `width`、`height` 与描述可见内容的 `alt`）。不用 `<a href>` 指向本地大图或 PDF：构建只内联 `img` 与 `data-full`，本地 `<a href>` 会在单文件里失效（`lint.py` 的 `figures/local-link` 会报错）；也不必再写 `data-full`，放大层直接用已内联的图。
- 多面板原图用 `.hs-panels` > `figure.hs-panel`，每个面板一个 `.hs-panel__tag`；原图先完整放一次，正文细读某个面板时再单独放。
- 图注第一句写读者该比较或追踪什么（content-system 「图」），`.hs-source` 写“图源 / 据……重绘 / 示意”。

## 9. 编号与引用

- 章节编号由 `data-numbered` 生成（背景与动机为 1，依次到总结与讨论为 4）；文字是“§n.m”的链接必须与之一致。
- 本页的图、表、式自行编号（图 1、表 4、式 (2)）；对应原文时在来源行或注释里写“据原文表 2”“原文式 (1)”。
- `.hs-cite` 的文字写“序号，位置”，如 `1，§3.2.1`；序号必须等于参考文献列表中的位置，所以列表按正文中首次引用的顺序排。

## 10. 页面局部样式

页面局部样式只放一个 `<style>@layer page { … }</style>`，值只用 token 或相对单位。原图按原尺寸显示用 html-style 的 `.hs-figure__frame[data-fit="natural"]`，高而窄的再设 `style="--hs-figure-max: 28rem"`（[editorial.md](../../html-style/references/components/editorial.md)「图、图注、编号与出处」）。模板包含五组页面局部排版规则：

- **全篇主线与关键结果**：遵循单一边界原则，`.hs-summary#map` 依靠纸面色差与画布分离（不加多余外框）；`#map .hs-spine` 通过 `html-style` 的 `--hs-spine-w: 11.5rem` 调节角色列宽（自动保留窄屏单列堆叠），行内悬停浅强调洗底；序号为简洁等宽数字，仅保留关键指标（`strong:first-child`）作为每行唯一浅强调高亮，章节链接（`a[href^="#"]`）为低调下划线小字，避免单行堆叠多个胶囊；`#key-result` 在 `#map` 内采用凹陷底色 `--color-surface-well` 与左侧强调色竖条，不套内层线框。
- **研究脉络标题与徽章**：`#value-lineage ~ .hs-timeline .hs-timeline__title` 采用弹性换行对齐，使工作名与克制的关系标签自然同行。
- **作者与团队卡片**：`#authors` 下的 `.hs-case` 靠纸面色差立界（不叠加冗余外框），宽屏用中线分隔元信息与正文，外层 `data-layer` 容器同步带 `.hs-lane-wide` 确保宽通道生效，收窄嵌套 `.hs-slots` 的标签列宽（4.5rem）以彻底消除三栏挤压，并用顶部分隔细线独立呈现 `.hs-source` 页脚；多人同等贡献论文可将次要作者卡折入 `<details class="hs-flow">`（打印时自动展开）。
- **图与图注对齐、占比条与表格对齐**：`.hs-figure > figcaption` 设为 `max-width: 100%`，自然尺寸原图框 `.hs-figure__frame[data-fit="natural"]` 占满正文栏宽并以无框纸面衬底居中展示原图，使图框左右缘与图注、正文齐平；多面板图 `.hs-panels .hs-panel` 用 `grid-template-rows: 1fr auto` 保证各面板底端对齐且标签居中；`.hs-statbar__row` 在 ≥480px 放宽标签列；`table.hs-results td[colspan]` 居中对齐、`table.hs-matrix :is(th, td):last-child` 左对齐。
- **三层深度切换**：`.paper-depth` 及其 `--rail` / `--head` 修饰，负责宽屏放进左侧边栏、窄屏放进正文首部，以及无 JS 与打印时隐藏切换控件（控件凭三档标签自解释，不附冗余操作提示句）。

以上均是晋升到 html-style 的候选，按 html-style [evolution.md](../../html-style/references/design/evolution.md) 的流程走。其他布局需求先查组件索引，确实缺少再在页面局部实验，并在交付说明里写明。
