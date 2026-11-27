# 编辑与阅读组件 · editorial

实现位置：`assets/css/components/editorial.css`（另有元素级排版在 `assets/css/base/base.css`）；预览、颜色键与定义回看在 `assets/js/hs-reading.js`，标题锚点在核心 `assets/js/html-style.js`。本文件只写已经实现的类名、属性与行为。

## 什么时候读这份文件

- 写任何以文字为主的页面：文首（栏目、标题、导语、元信息）、导语段、首字下沉、标题与锚点、编号章节。
- 需要引语、列表、分隔、图与图注、多面板图、承载图或仪器的“版面”（plate）。
- 需要就近而不打断的旁支：边注、页边说明、脚注、引用与参考文献、提示框、摘要、结论先行的小结。
- 需要区分事实与判断（主张强度标签），或在句子里用颜色指向图中的系列，或让术语可以就地回看定义。
- 不在这里：定理、假设、方法等推理块与公式、推导见 [research.md](research.md)；代码与终端见 [technical.md](technical.md)；图表数据与 SVG 图表词汇见 [data.md](data.md)；页面通道与外壳见 [layout.md](../design/layout.md)（按内容选配置见 [layouts.md](../layouts.md)）。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-reading.js" defer></script>
```

（以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。）

- 本族大部分组件只有 CSS。需要 JS 的只有：标题锚点（核心，`[data-hs-anchors]`）、脚注 / 引用 / 定义的点击预览（`hs-reading.js`，全局委托）、颜色键联动（`hs-reading.js`，注册名 `keys`）。
- 没有 JS 时：脚注、引用、定义链接都是普通锚点，点击即跳到原处；颜色键仍然显示颜色点与下划线。
- 正文放在 `.hs-article`（通道栅格）或 `.hs-flow` 里，块间距由 base 层统一给出：段落间 `--space-flow`，图、表、代码、提示框等块前 `--space-block`，`h2` 前 `--space-9`。不要给组件再加外边距。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 文首 | `.hs-doc-head` `.hs-kicker` `.hs-title`（`--display`）`.hs-dek` `dl.hs-meta` | 无 | 栏目、标题、导语、元信息 |
| 导语段 | `.hs-lead`（`--serif`） | 无 | 正文第一段放大 |
| 首字下沉 | `.hs-dropcap` | 无 | `initial-letter` 3 行，强调色衬线 |
| 衬线声音 | `[data-voice="serif"]` | 无 | 随笔正文改用 Newsreader |
| 标题锚点 | `[data-hs-anchors]` → `.hs-anchor` | 核心 | 自动 id 与 # 链接 |
| 编号章节 | `[data-numbered]`、`[data-unnumbered]` | 无 | CSS 计数 1、1.1 |
| 章节头 | `.hs-section-head` `.hs-section-head__summary` | 无 | 标题 + 一句概要 |
| 引语 | `figure.hs-quote` | 无 | 块引语 + 出处 |
| 摘句 | `.hs-pullquote` | 无 | 大号衬线摘句（只用真实引语） |
| 题词 | `.hs-epigraph` | 无 | 章首右侧短引 |
| 列表 | `.hs-list-plain` `.hs-checklist` `.hs-deflist`（`--inline`） | 无 | 无符号、清单、定义列表 |
| 分隔 | `hr`、`hr.hs-asterism` | 无 | 细线 / ✦ 分节 |
| 链接 | `a`（base） | 无 | 下划线、悬停加深 |
| 图与图注 | `.hs-figure`（`--wide` `--full` `--margin`）`.hs-figure__frame` `.hs-label` `.hs-source` `.hs-caption` | 无 | 编号、出处同在图注里 |
| 多面板图 | `.hs-panels` `.hs-panel` `.hs-panel__tag` | 无 | (a)(b)(c) 小图并列 |
| 版面 | `.hs-plate`（`--lit` `--outline` `--flush` `--wide` `--full`）`.hs-plate__head` `__title` `__hint` `__caption` | 无 | 纸面 = 静态证据；夜色 = 可操作仪器 |
| 边注 / 页边说明 | `.hs-annotated` + `.hs-sidenote[data-n]` / `.hs-margin`、`.hs-noteref` | 预览：高亮目标 | 宽屏进 margin 通道，窄屏落到段后 |
| 脚注 | `.hs-noteref` + `.hs-footnotes` + `.hs-backref` | `hs-reading.js` | 点击预览，无 JS 跳转 |
| 引用与参考文献 | `.hs-cite`（`--author`）`.hs-bibliography` `.hs-ref__title` `__venue` `__links` | `hs-reading.js` | 方括号编号、点击预览 |
| 提示框 | `.hs-callout[data-kind]`（`--quiet`）`.hs-callout__title` `__kind` | 无 | info / tip / success / warning / danger / key |
| 摘要 | `.hs-abstract` `.hs-abstract__label` | 无 | 上下细线的衬线段 |
| 结论先行小结 | `.hs-summary` | 无 | 白底编号要点 |
| 主张强度标签 | `.hs-claim[data-claim]` | 无 | 事实 / 实测 / 引述 / 推断 / 推测 |
| 颜色键 | `.hs-key[data-series]`（+ `data-hs-target`，祖先 `data-hs="keys"`） | `hs-reading.js` | 句中图例，联动图中标记 |
| 术语与定义回看 | `.hs-term[data-hs-def]`、`dfn` | `hs-reading.js` | 点击预览定义块 |

---

## 文首（栏目 / 标题 / 展示标题 / 导语 / 元信息）

- **中文标题断行**：`:lang(zh)` 下的 `.hs-title` 只在 `<wbr>`、空格和标点处换行，不在词中间断开；长标题在想断的位置写 `<wbr>`。

- **用途**：首屏回答“是什么、给谁、回报、状态”：栏目、标题、一段导语、作者与日期等元信息。
- **何时用（何时不用）**：每篇文章都需要。封面型首屏（标题即图像、标题与仪器并列）用 [media.md](media.md) 的 `.hs-cover`，里面仍然使用这里的类。元信息不要写成“作者 · 日期 · 字数”这样的点分字符串，用 `dl.hs-meta`。

```html
<header class="hs-doc-head hs-lane-page">
  <p class="hs-kicker"><a href="../index.html">论文笔记</a><span>优化</span></p>
  <h1 class="hs-title">标题写读者能得到的东西</h1>
  <p class="hs-dek">一段导语：问题是什么、这页怎样回答、读完能做什么。</p>
  <dl class="hs-meta">
    <div><dt>作者</dt><dd>html-style 示例</dd></div>
    <div><dt>更新</dt><dd><time datetime="2026-11-23">2026-11-23</time></dd></div>
    <div><dt>篇幅</dt><dd>约 15 分钟</dd></div>
    <div><dt>状态</dt><dd>草稿，结论待复核</dd></div>
  </dl>
</header>
```

- **类名与属性**：
  - `.hs-doc-head`：上下留白 `--space-9` / `--space-8`，子元素间距 `--space-5`。在 `.hs-article` 里通常加 `.hs-lane-page`（文字列 + 边注列的宽度）。
  - `.hs-kicker`：强调色小字，子项用间距分开（不写分隔符，不用大写字距）；内部链接不加下划线。
  - `.hs-title`（`--text-3xl`，最大 22em）；`.hs-title--display`（`--text-display`，中等字重，最大 14em，供封面使用）。
  - `.hs-dek`：Newsreader 衬线，`--text-lg`，最大 32em。
  - `dl.hs-meta` > `div` > `dt` + `dd`：横向排列的字段，上有细线；`dd` 用等宽数字。
- **状态**：无。
- **响应式**：字号由 clamp token 随视口缩放；`.hs-meta` 自动换行。
- **可访问性与键盘**：页面只有一个 `h1`。日期用 `<time datetime>`。
- **动效级别**：无。标题默认不做入场；确需入场时用 motion 层的 `.hs-text-reveal` + `data-hs="text-reveal"`（作者把标题拆成若干 `span`，见 [motion.md](../motion.md)），整页最多一处。
- **组合建议**：持续更新的内容在 `.hs-meta` 里写“更新于”与版本；证据负担高的内容在文首后紧接 `.hs-summary` 或 `.hs-abstract`。

## 导语段与衬线声音

- **用途**：`.hs-lead` 把正文第一段放大，承担“为什么读下去”。`[data-voice="serif"]` 把整篇正文换成 Newsreader，适合随笔与文学性文字。
- **何时用（何时不用）**：每篇最多一个 `.hs-lead`。技术文档、数据报告保持无衬线正文，不用 `data-voice`。

```html
<article class="hs-article" data-voice="serif">
  <p class="hs-lead">语言模型在每一步给出一组实数，叫 logits……</p>
  <p>正文……</p>
</article>
```

- **类名与属性**：`.hs-lead`（`--text-lg`，强文字色）；`.hs-lead--serif` 只把导语换成衬线。`[data-voice="serif"]`：其中的 `p`、`li`、`blockquote` 放大到 1.0625em、行高 1.82；标题仍用无衬线。
- **状态 / 响应式**：无特殊处理。
- **可访问性与键盘**：无影响。
- **动效级别**：无。
- **组合建议**：衬线声音 + `.hs-dropcap` + `hr.hs-asterism` 是随笔的典型组合。

## 首字下沉

- **用途**：标记长篇随笔的开篇。
- **何时用（何时不用）**：只用于文章第一段，且只在随笔类页面。不要在每节开头重复。

```html
<p class="hs-dropcap">很久以前，“温度”只是一个物理量……</p>
```

- **类名与属性**：`.hs-dropcap::first-letter` 使用 `initial-letter: 3 2`，强调色衬线；不支持 `initial-letter` 的浏览器退化为浮动的大字（3.4em）。
- **状态 / 响应式**：无。
- **可访问性与键盘**：纯视觉，不影响读屏。
- **动效级别**：无。
- **组合建议**：`data-voice="serif"` 的文章。

## 标题、锚点与编号章节

- **用途**：标题层级本身构成摘要；锚点让读者引用某一节；编号只给真实存在的序列（论文、课程、文档）。
- **何时用（何时不用）**：所有文章在正文容器上加 `data-hs-anchors`。编号章节只在会被“第 3 节”这样引用的文本里用；随笔不要编号。

```html
<article class="hs-article" data-hs-anchors data-numbered>
  <section class="hs-summary" aria-labelledby="summary-title">
    <h2 id="summary-title" data-unnumbered data-hs-no-anchor>这篇文章的论证</h2>
    <p>……</p>
  </section>
  <h2 id="division">一个除法</h2>
  <p>……</p>
  <h3>极限情形</h3>
  <p>……</p>
</article>
```

- **类名与属性**：
  - `[data-hs-anchors]`（容器）：核心脚本为其中的 `h2`、`h3` 生成 id（已有 id 保留，中文可用，最长 64 字符，冲突时加 `-2`），并追加 `a.hs-anchor`（“#”，`aria-label="链接到本节：标题"`）。`[data-hs-no-anchor]` 放在标题或其祖先上即跳过。
  - `.hs-anchor`：平时透明，标题悬停或锚点自身获得焦点时显示；触屏设备（`hover: none`）常显 60%。
  - `[data-numbered]`（容器）：`h2` 前显示 `1`、`2`……，`h3` 前显示 `1.1`、`1.2`……，强调色细字重。`[data-unnumbered]` 放在标题或容器上即排除；`.hs-footnotes`、`.hs-bibliography` 里的标题自动不编号。
- **状态**：`:target` 的标题受 base 层 `html { scroll-padding-top: var(--scroll-offset) }` 保护，不会被 sticky 页头遮住。
- **响应式**：标题字号由 token clamp 控制，`text-wrap: balance`。
- **可访问性与键盘**：编号由 CSS 生成，不进入文本，也不进入命令菜单的索引。不要跳级（`h2` 后直接 `h4`）。
- **动效级别**：L1（锚点淡入 `--duration-fast`）。
- **组合建议**：`data-hs-anchors` 生成的 id 被目录、命令菜单和交叉引用共用；需要稳定链接时手写 id，修订措辞时不改 id。

## 章节头

- **用途**：一节开头的标题加一句概要，帮助扫读。
- **何时用（何时不用）**：长报告与文档中较大的节。普通文章的小节只用 `h2`。

```html
<header class="hs-section-head">
  <h2 id="results">结果</h2>
  <p class="hs-section-head__summary">这一节比较校准前后的误差与准确率，并说明分母。</p>
</header>
```

- **类名与属性**：`.hs-section-head`（grid，下方 `--space-7`）> `h2` + `.hs-section-head__summary`（`--text-lg`，弱文字色，最大 34em）。
- **状态 / 响应式**：无。
- **可访问性与键盘**：概要是普通段落，可被读屏读出。
- **动效级别**：无。
- **组合建议**：数据报告的每节：章节头 → 关键图 → 表。

## 引语、摘句与题词

- **用途**：`.hs-quote` 引用他人原话并注明出处；`.hs-pullquote` 是醒目的摘句；`.hs-epigraph` 是章首右侧的短题词。
- **何时用（何时不用）**：只引用真实存在、可以核对的原话；拿不准时改为转述。摘句不要重复作者自己的正文句子（那是常见的失败）。

```html
<figure class="hs-quote">
  <blockquote><p>引文原句，保留原文措辞。</p></blockquote>
  <figcaption>说话人，《出处》，页码</figcaption>
</figure>

<blockquote class="hs-pullquote">
  <p>一句值得单独停留的真实引语。</p>
  <cite>说话人，出处</cite>
</blockquote>

<div class="hs-epigraph">
  <p>章首题词。</p>
  <footer>作者，《书名》</footer>
</div>
```

- **类名与属性**：
  - `figure.hs-quote` > `blockquote`（base：左侧 2px 细线、衬线、1.06em）+ `figcaption`（CSS 自动加“— ”前缀，不要再手写破折号）。
  - `.hs-pullquote`：上下细线、`--text-xl` 衬线，左侧悬挂强调色引号；`cite` 换行显示为小字无衬线。767.98px 以下引号回到行内。
  - `.hs-epigraph`：最大 26em、靠右（`margin-inline-start: auto`），衬线 `--text-lg`；其中的 `footer` 是出处小字。用 `div` 包裹（base 层会给 `blockquote` 加左线）。
- **状态 / 响应式**：见上。
- **可访问性与键盘**：引文放在 `blockquote` 里；出处写成可见文字。中文书名用《》。
- **动效级别**：无。
- **组合建议**：随笔里每节最多一个摘句；题词只放在章首。

## 列表

- **用途**：无符号列表、静态清单、定义列表。
- **何时用（何时不用）**：并列且无顺序的项用 `ul`；有顺序的步骤用 [technical.md](technical.md) 的 `.hs-steps`。可勾选的交互清单用 [feedback.md](feedback.md) 的 `.hs-check`；`.hs-checklist` 只是静态展示。

```html
<ul class="hs-list-plain">
  <li>没有项目符号的列表项</li>
</ul>

<ul class="hs-checklist">
  <li data-done><span class="hs-visually-hidden">已完成：</span>记录随机种子</li>
  <li><span class="hs-visually-hidden">未完成：</span>报告跨种子方差</li>
</ul>

<dl class="hs-deflist hs-deflist--inline">
  <dt>logit</dt><dd>softmax 之前的未归一化分数。</dd>
  <dt>温度</dt><dd>在指数之前除以的正数。</dd>
</dl>
```

- **类名与属性**：base 层的列表符号用强调色，有序列表编号用等宽数字。`.hs-list-plain` 去掉符号与缩进。`.hs-checklist > li` 前画一个方框，`li[data-done]` 填成成功色。`.hs-deflist`（grid，`dd` 用正文色）；`--inline` 在 ≥768px 时变为“术语 | 解释”两列。
- **状态**：`.hs-checklist` 的完成状态只在 `data-done` 上，是视觉状态，所以要像上例那样补一段视觉隐藏文字。
- **响应式**：`--inline` 在 767.98px 以下回到上下排列。
- **可访问性与键盘**：定义列表用 `dl/dt/dd`，不要用表格模拟。
- **动效级别**：无。
- **组合建议**：数据集卡的字段用 [layout.md](../design/layout.md) 的 `.hs-spec`，正文内的少量术语用 `.hs-deflist`。

## 分隔与星号分节

- **用途**：`hr` 是主题转换；`hr.hs-asterism` 是带 ✦ 的分节符。
- **何时用（何时不用）**：随笔的场景转换用星号；有标题的章节之间不需要分隔线。✦ 是系统唯一装饰符号，不要换成其他图形。

```html
<hr class="hs-asterism">
```

- **类名与属性**：`hr`（1px `--color-line`，上下 `--space-8`）；`.hs-asterism`（两侧细线、中间 ✦，上下 `--space-9`）。
- **状态 / 响应式**：无。
- **可访问性与键盘**：`hr` 本身有分隔语义，不需要额外文字。
- **动效级别**：无。
- **组合建议**：衬线声音的随笔。

## 链接

- **用途**：导航与引用。
- **何时用（何时不用）**：去别处用链接，执行动作用按钮。链接文字说明目的地，不写“点这里”，也不在后面追加“→”。

```html
<p>完整推导见 <a href="#deriv-entropy">式 (3) 的推导</a>，原始论文见 <a href="https://example.org/paper">原文页面</a>。</p>
```

- **类名与属性**：base 层：强调色文字、`--color-link-underline` 细下划线（偏移 0.22em），悬停加深并让下划线变实色。无类名的链接 `overflow-wrap: anywhere`，长 URL 不会撑破版心。没有 `:visited` 样式（`--color-link-visited` token 已定义但未被使用）。
- **状态**：`:hover`、`:focus-visible`（全站统一的 2px 焦点环）。
- **响应式**：长链接自动断行。
- **可访问性与键盘**：外链不需要图标，但要在文字里说明是外部资源。打印时 `.hs-article` 里以 `http` 开头的链接会在后面印出网址（`.hs-cite`、`.hs-noteref` 除外）。
- **动效级别**：L1。
- **组合建议**：交叉引用（式、图、表、定义）用普通链接指向对象的 id。

## 图、图注、编号与出处

- **用途**：承载信息的图像或 SVG，配编号、比较说明和来源。
- **位图按原尺寸**：图框加 `data-fit="natural"`，位图不会被拉伸到超过它自己的宽度（扫描件、截图、论文原图）；高而窄的原图再设 `style="--hs-figure-max: 28rem"` 限宽、居中。默认（不写）时图片撑满图框，适合按版心设计的 SVG 与大图。
- **何时用（何时不用）**：图必须承担信息；纯装饰的头图不要用。图注写“比较什么、在什么条件下、来源是什么”，不只是标题。

```html
<figure class="hs-figure hs-figure--wide" id="fig-entropy">
  <div class="hs-figure__frame">
    <svg viewBox="0 0 640 320" role="img" aria-labelledby="fig-entropy-t fig-entropy-d">
      <title id="fig-entropy-t">熵随温度变化</title>
      <desc id="fig-entropy-d">一条单调上升的曲线（示例图）。</desc>
      <path class="ch-line" d="M40,280 C200,120 400,60 620,40"/>
    </svg>
  </div>
  <figcaption><span class="hs-label">图 2</span>熵随温度单调上升，并从下方逼近上限。<span class="hs-source">数据：compute.py（示例）。</span></figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-figure`（单列 grid，轨道 `minmax(0, 1fr)`：图里的宽表或展开的数据表在自己的容器里横滚，不会把整张图撑宽；间距 `--space-3`）；`.hs-figure__frame`（`position: relative`，里面的 `img/svg/video/canvas` 撑满宽度；`img` 加圆角与底色）。
  - 通道：`--wide` 进 wide 通道，`--full` 进 full 通道（图注保留 `--gutter` 侧边距并按 `--measure-caption` 限宽）；`--margin` 用于页边小图（图注更小，见边注）。
  - `figcaption` 或 `.hs-caption`：最大 `--measure-caption`。`.hs-label` 是“图 2 / 表 1”编号（强调色、半粗、等宽数字）。`.hs-source` 是独立一行的来源说明。
  - 放在 `.hs-figure`、`.hs-plate`、`.hs-chart`、`.hs-panel`、`.hs-viewport`、`.hs-diagram`（或 `[data-hs-fit-scope]`）里的带 `viewBox` 的 SVG，会由核心脚本写入 `--hs-k`，使 `.ch-*`、`.dg-*` 文字在任何宽度下都保持设计字号（无 JS 时文字随图缩放）。
- **状态**：无。
- **响应式**：wide / full 通道在窄屏回落到页面宽度；图片保持原比例。
- **可访问性与键盘**：SVG 用 `role="img"` + `title` / `desc`；位图写 `alt`。图注是看得见的说明，不能只放在 `aria-label` 里。
- **动效级别**：无（需要时由 [data.md](data.md) 的图表或 motion 系统负责）。
- **组合建议**：图注写出处的三种状态：原图（“图源”）、重绘（“据……重绘”）、改编。数据图的同源数据表用 `details.hs-chart__data`（见 [data.md](data.md)）。

## 多面板图

- **用途**：一张科学图里的 (a)(b)(c) 小图，或同一量在几个条件下的 small multiples。
- **何时用（何时不用）**：比较对象共享尺度与图例时。互不相关的图分开成多个 `figure`。

```html
<figure class="hs-figure hs-figure--wide" id="fig-panels">
  <div class="hs-panels" style="--hs-panel-min: 12rem">
    <figure class="hs-panel">
      <svg viewBox="0 0 220 160" role="img" aria-label="条件 A 的分布（示例）"><rect class="ch-bar" x="20" y="40" width="40" height="100"/></svg>
      <figcaption class="hs-panel__tag">(a) 条件 A</figcaption>
    </figure>
    <figure class="hs-panel">
      <svg viewBox="0 0 220 160" role="img" aria-label="条件 B 的分布（示例）"><rect class="ch-bar" x="20" y="80" width="40" height="60"/></svg>
      <figcaption class="hs-panel__tag">(b) 条件 B</figcaption>
    </figure>
  </div>
  <figcaption><span class="hs-label">图 3</span>两个条件下的分布，纵轴相同（示例）。</figcaption>
</figure>
```

- **类名与属性**：`.hs-panels`（`auto-fit` 网格，最小列宽由 `--hs-panel-min` 控制，默认 14rem）> `.hs-panel`（grid，`min-width: 0`）> 图 + `.hs-panel__tag`（面板标签）。
- **状态**：无。
- **响应式**：列数随宽度自动减少，最窄时单列。
- **可访问性与键盘**：每个面板有自己的替代文字；总图注说明比较关系。
- **动效级别**：无。
- **组合建议**：面板需要放大时，把面板图放进 `button.hs-thumb`，并在外层加 `data-hs="lightbox"`（见 [media.md](media.md)）。

## 版面（plate）：纸面、夜色、描边、无边距

- **用途**：给图、仪器、表格一块独立的表面。系统的标志性规则：**纸面版面（`.hs-plate`）= 静态证据；夜色版面（`.hs-plate--lit`，局部深色）= 可以操作的仪器。**
- **何时用（何时不用）**：可交互的模型、参数控件和读数放进 `--lit`；静态的图、表、示意放在普通 `.hs-plate`，或者不用版面。一页里夜色版面不宜超过两三块，否则失去“这里可以操作”的信号。

```html
<figure class="hs-plate hs-plate--lit hs-plate--wide" id="temp" aria-labelledby="temp-title">
  <div class="hs-plate__head">
    <p class="hs-plate__title" id="temp-title">“今天的天气很……”的下一个字</p>
    <p class="hs-plate__hint">拖动滑块或使用方向键</p>
  </div>
  <div class="hs-slider">
    <label for="t-input">温度 T</label>
    <input class="hs-range" id="t-input" name="t" type="range" min="0.1" max="5" step="0.05" value="1" style="--hs-fill: 18.37%">
    <output for="t-input">1.00</output>
  </div>
  <figcaption>logits 为演示设定的假设值。</figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-plate`：白色表面，`--radius-xl`，内边距 `clamp(--space-4, 3vw, --space-7)`。767.98px 以下圆角缩为 `--radius-lg`。
  - `--lit`：`color-scheme: dark`，所以内部所有语义 token 自动取深色值；顶部强调色光晕 + 低透明度点阵纹理（`--opacity-texture`）。
  - `--outline`（透明 + 细线框）；`--flush`（无内边距、裁切溢出，放满版图片或表格）；`--wide`、`--full`（在 `.hs-article` 里的通道位置）。
  - `.hs-plate__head` > `.hs-plate__title` + `.hs-plate__hint`（操作提示，写在可见位置）；底部说明用 `figcaption` 或 `.hs-plate__caption`。
  - 任何元素都可以加 `data-theme="light|dark"` 局部切换主题；editorial 层的 `[data-theme] { color: var(--color-text) }` 会让文字色随之重算。
- **状态**：无（内部控件各自有状态）。
- **响应式**：见上。
- **可访问性与键盘**：夜色版面内的对比度由深色 token 保证；把操作提示写成文字，不只靠光晕暗示可操作。
- **动效级别**：无（内部仪器自行决定）。
- **组合建议**：`--lit` + [patterns.md](../patterns.md) 的 Explorable（`.hs-explorable` + `HS.explorable`）。打印时所有夜色版面都会印成纸面版面。

## 边注、页边说明与 `.hs-annotated`

- **用途**：就近而不打断的旁支：术语来源、补充事实、页边小图。宽屏放在右侧 margin 通道，与所属段落顶端对齐；窄屏落到段后；打印时变为行内小字。
- **何时用（何时不用）**：解释性的旁支用边注；必须读的条件不要放进边注。需要编号回指时用 `.hs-sidenote[data-n]`，不需要编号时用 `.hs-margin`。

```html
<div class="hs-annotated">
  <div>
    <p>语言模型在每一步给出一组实数，叫 logits<a class="hs-noteref" href="#sn-logit">1</a>。要把它们变成概率……</p>
  </div>
  <aside class="hs-sidenote" data-n="1" id="sn-logit">“logit”原指对数几率 log(p/(1−p))。</aside>
</div>

<div class="hs-annotated">
  <div><p>段落……</p></div>
  <figure class="hs-margin hs-figure hs-figure--margin">
    <svg viewBox="0 0 120 80" role="img" aria-label="页边小图（示例）"><rect class="ch-bar" x="10" y="20" width="30" height="50"/></svg>
    <figcaption>页边小图的图注。</figcaption>
  </figure>
</div>
```

- **类名与属性**：
  - `.hs-annotated`：在 `.hs-article` 里横跨 `text-start / margin-end`，用 subgrid 继承通道线。第一个非边注子元素（通常是一个 `div`，里面放多个段落）占 text 通道第 1 行；`.hs-sidenote`、`.hs-margin` 或 `aside` 子元素进 margin 通道第 1 行。**每个 `.hs-annotated` 只放一条边注**：多条会叠在同一格里。
  - `.hs-sidenote[data-n="1"]`：在文字前显示编号；`.hs-margin`：不编号。二者都是 `--text-sm` 的弱文字色。
  - `.hs-noteref`：上标编号链接（强调色）。
  - `.hs-article > .hs-lane-margin`：不属于某段的页边内容，单独占一行，不与段落对齐。
- **状态**：`:target` 或 `[data-active]` 时边注文字变强。点击指向边注的 `.hs-noteref` 时，`hs-reading.js` 不弹出预览，而是给边注加 `data-active` 1.6 秒并把它滚入视野。
- **响应式**：≥1200px 才有 margin 通道；1199.98px 以下边注落到所属块之后，带左线与浅色底。`.hs-article[data-margin="off"]` 关闭 margin 通道。
- **可访问性与键盘**：边注用 `aside`，在 DOM 中紧跟所属段落，所以读屏与窄屏的阅读顺序一致。
- **动效级别**：L2（高亮的颜色过渡 `--duration-state`）。
- **组合建议**：随笔、学术文章、论文笔记的“论文说 / 我认为”分离：评论进边注。

## 脚注

- **用途**：放在文末的注释，正文里只有一个编号。
- **何时用（何时不用）**：注释较长或较多、不适合进边注时。宽屏有 margin 通道的随笔优先用边注。

```html
<p>这一结论依赖一个前提<a class="hs-noteref" href="#fn-1" id="fnref-1">1</a>。</p>

<section class="hs-footnotes" aria-labelledby="fn-title">
  <h2 id="fn-title">注释</h2>
  <ol>
    <li id="fn-1">前提的具体说明。<a class="hs-backref" href="#fnref-1" aria-label="回到正文第 1 处引用">↩</a></li>
  </ol>
</section>
```

- **类名与属性**：`.hs-noteref`（正文编号）；`.hs-footnotes`（小字、弱文字色；`li:target` 变强并把编号变强调色）；`.hs-backref`（回链）。`.hs-footnotes` 里的 `h2` 不参与 `data-numbered` 编号。
- **状态**：点击 `.hs-noteref` 时，`hs-reading.js` 在触发点下方弹出预览（`div.hs-popover#hs-preview[popover="auto"][role="dialog"]`），标题“注释 1”，内容是注释的副本（去掉 `.hs-backref`），底部有“跳到注释列表”。触发器获得 `aria-expanded` 与 `aria-controls="hs-preview"`。按住 ⌘ / Ctrl / Shift 点击时不拦截，照常跳转。
- **响应式**：预览宽度 `min(24rem, 100vw - 2rem)`，空间不够时翻到触发点上方。
- **可访问性与键盘**：预览打开时焦点移到预览标题；Esc 或点击外部关闭，焦点回到触发器。可选 DPUB-ARIA 角色：链接 `role="doc-noteref"`，注释区 `role="doc-endnotes"`，回链 `role="doc-backlink"`。
- **动效级别**：L2（预览淡入并上移 `--travel-small`；减少动态（系统设置或读者在页头选择）时位移为 0，只剩淡入）。
- **组合建议**：注释与参考文献分开：注释解释，参考文献给出处。

## 引用与参考文献

- **用途**：主张旁的出处编号，以及可回查的文献列表。
- **何时用（何时不用）**：引用紧跟被支持的主张，并尽量带定位（页码、图号、章节）。只引用确实存在、作者与年份核对过的文献。

```html
<p>单参数的事后校准已经成为常用基线<a class="hs-cite" href="#ref-1">1</a>；作者在表 2 中给出了对照<a class="hs-cite" href="#ref-1">1，表 2</a>。</p>

<section class="hs-bibliography" aria-labelledby="refs-title">
  <h2 id="refs-title">参考文献</h2>
  <ol>
    <li id="ref-1">作者甲, A., &amp; 作者乙, B. (年份). <span class="hs-ref__title">论文标题</span>. <span class="hs-ref__venue">会议或期刊</span>.<span class="hs-ref__links"><a href="https://example.org/">原文</a></span></li>
  </ol>
</section>
```

- **类名与属性**：
  - `.hs-cite`：链接色、不下划线、不换行，CSS 自动加方括号（`[1]`）；`.hs-cite--author` 去掉方括号，用于“作者（年份）”式。
  - `.hs-bibliography`：小字；`ol` 由 CSS 计数，在每条前显示 `[n]`。**正文里的编号由作者手写，必须与列表顺序一致。**`li:target` 时文字与编号高亮。
  - `.hs-ref__title`（衬线强文字）、`.hs-ref__venue`（拉丁文斜体，中文正体）、`.hs-ref__links`（行内链接组）。
- **状态**：点击 `.hs-cite` 弹出“参考文献”预览（同脚注的预览机制），底部链接“查看完整参考文献”。
- **响应式**：无特殊处理。
- **可访问性与键盘**：同脚注。可选 `role="doc-biblioref"`（引用链接）与 `role="doc-bibliography"`（文献区）。
- **动效级别**：L2（预览）。
- **组合建议**：研究类页面在引用旁加 `.hs-claim[data-claim="cited"]`，区分“他人声称”与“本文核实”。

## 提示框（callout）

- **用途**：需要和正文区分的说明、技巧、警告、危险操作、关键结论。
- **何时用（何时不用）**：一节里最多一两个。关键结论如果是正文论证的一部分，就写在段落里；不要把整段正文包进提示框。

```html
<aside class="hs-callout" data-kind="warning">
  <p class="hs-callout__title"><span class="hs-callout__kind">注意</span>T = 0 不在定义域里</p>
  <p>很多系统把“温度 0”当作贪心解码的写法。</p>
</aside>
```

- **类名与属性**：`.hs-callout`（左侧 4px 圆角色条 + 浅色底）> `.hs-callout__title` > `.hs-callout__kind`（种类名，用色条同色）+ 标题文字。`data-kind`：不写 = 强调色；`info`；`tip` 与 `success`（同为成功色）；`warning`；`danger`；`key`（玫瑰色，关键结论）。`.hs-callout--quiet` 去掉底色。组件变量 `--hs-c`、`--hs-c-bg`。
- **状态**：无。
- **响应式**：无特殊处理。
- **可访问性与键盘**：种类必须写成可见文字（`.hs-callout__kind`），颜色只是辅助。补充性质的用 `aside`；正文流中的警告也可以用 `div`。
- **动效级别**：无。
- **组合建议**：技术文档的“技术说明”就是 `data-kind="info"` 的提示框；数据边界说明用 `info`；不可逆操作用 `danger`。

## 摘要

- **用途**：学术文章与论文笔记的摘要。
- **何时用（何时不用）**：按“语境—内容—结论”写成一段。数据报告用结论先行的 `.hs-summary`，不用摘要。

```html
<section class="hs-abstract" aria-labelledby="abs-label">
  <span class="hs-abstract__label" id="abs-label">摘要</span>
  <p>语境一句，做了什么一句，结论一句。</p>
</section>
```

- **类名与属性**：`.hs-abstract`（上下细线，衬线 1.04em）> `.hs-abstract__label`（无衬线小标签）+ 段落。
- **状态 / 响应式**：无。
- **可访问性与键盘**：用 `aria-labelledby` 指向可见标签。
- **动效级别**：无。
- **组合建议**：摘要 → 贡献列表（`ol`）→ `.hs-summary` 或正文。

## 结论先行小结（executive summary）

- **用途**：首屏给出结论与关键依据，每条一句，带跳转。
- **何时用（何时不用）**：数据报告、复盘、证据负担高的长文。只有一条结论时直接写在导语里。

```html
<section class="hs-summary" aria-labelledby="sum-title">
  <h2 id="sum-title" data-unnumbered data-hs-no-anchor>结论</h2>
  <ol>
    <li><strong>温度缩放降低了校准误差。</strong>准确率不变（见 <a href="#tab-calibration">表 3</a>）。</li>
    <li><strong>分布偏移时效果未知。</strong>本页没有测试（见 <a href="#limits">局限</a>）。</li>
  </ol>
</section>
```

- **类名与属性**：`.hs-summary`（白色表面，`--radius-lg`）；其中的 `h2` / `h3` 缩为 `--text-base` 弱文字色；`ol` / `ul` 为 grid，项间距 `--space-3`；`li > strong:first-child` 是该条结论。
- **状态 / 响应式**：无。
- **可访问性与键盘**：在编号文章里给小结标题加 `data-unnumbered`。
- **动效级别**：无。
- **组合建议**：小结里放 [patterns.md](../patterns.md) 的 Argument spine（`ol.hs-spine`）；结论旁加主张强度标签。

## 主张强度标签

- **用途**：标出一句话的证据状态：事实 / 定义、实测、引述（他人声称，本文未核实）、推断、推测。
- **何时用（何时不用）**：状态不显然、会影响判断时标注；首屏结论与摘要必须标注。不要给每句话都加。

```html
<p>ECE 从 12.0% 降到 3.1%（示例数值）。<span class="hs-claim" data-claim="measured">实测</span></p>
<p>作者报告该方法在偏移下效果变差。<span class="hs-claim" data-claim="cited">引述</span></p>
<p>这可能说明……<span class="hs-claim" data-claim="speculation">推测</span></p>
```

- **类名与属性**：`.hs-claim[data-claim]`，取值 `fact`（●，强文字色）、`measured`（◆，成功色）、`cited`（❝，信息色）、`inferred`（◐，强调色）、`speculation`（○，警示色，虚线边框）。组件变量 `--hs-claim-ink`、`--hs-claim-line`。
- **状态**：无。
- **响应式**：短标签是一个不断开的小胶囊（原子行内盒，整体换到下一行）；比栏宽还长的标签在胶囊内部折行，不越出正文栏（`max-inline-size: 100%`）。
- **可访问性与键盘**：标签文字必须写出来（“实测”“推测”……），符号由 CSS 生成，只是辅助。全站用同一组词。
- **动效级别**：无。
- **组合建议**：“实测”标签旁链接到证据对象；“推测”写明怎样检验。见 [patterns.md](../patterns.md) 的 Claim–evidence。

## 颜色键（句中图例）

- **用途**：在句子里用颜色点与下划线指向图中的系列，代替单独的图例；可选地在悬停 / 聚焦时高亮图中对应标记。
- **何时用（何时不用）**：句子正在讨论某条线或某组柱时。颜色不能是唯一编码：文字本身要说出系列名。

```html
<div data-hs="keys">
  <p><span class="hs-key" data-series="1" data-hs-target="#line-a">前三名</span>的概率之和随温度下降，<span class="hs-key" data-series="5" data-hs-target="#line-b">尾部</span>则上升。</p>
  <figure class="hs-figure">
    <svg viewBox="0 0 300 120" role="img" aria-label="两条曲线（示例）">
      <path id="line-a" class="ch-line ch-s1" d="M10,20 L290,100"/>
      <path id="line-b" class="ch-line ch-s5" d="M10,100 L290,20"/>
    </svg>
  </figure>
</div>
```

- **类名与属性**：`.hs-key`（颜色点 + 2px 同色下划线，`--hs-key` 默认 `--color-data-1`）；`data-series="1…5"` 对应 `--color-data-1…5`，`"focus"` 对应 `--color-data-focus`。联动需要两样：`data-hs-target="选择器"`，以及**祖先**元素上的 `data-hs="keys"`（注册函数在其后代里查找 `.hs-key[data-hs-target]`，写在 `.hs-key` 自己身上无效）。
- **状态**：悬停或聚焦时，键本身与所有目标标记获得 `data-active`，目标所在的 SVG 获得 `data-hs-series-dim`（其中未激活的 `.ch-line`、`.ch-bar` 降到 25% 透明度）。
- **响应式**：键像正文一样换行，下划线在每一行重复（`box-decoration-break: clone`）；颜色点可能落在行尾，长键文字请写短。
- **可访问性与键盘**：脚本给带目标的键加 `tabindex="0"`，聚焦即高亮。高亮只是辅助，图本身要能独立读懂。
- **动效级别**：L1（背景与透明度过渡 `--duration-fast`）。
- **组合建议**：配 [data.md](data.md) 的 `.ch-s1…5` 系列类；与图注里的同名系列保持同一颜色。

## 术语与定义回看

- **用途**：术语第一次出现时定义；之后出现时可以点开回看定义，不必翻回去。
- **何时用（何时不用）**：定义块（[research.md](research.md) 的 `.hs-block[data-kind="definition"]`）存在且有 id 时。随手的术语加粗用 `.hs-term`（无交互）。

```html
<p>我们把它叫作 <dfn>温度</dfn>。</p>
<p>后文再出现时，可以回看 <a class="hs-term" href="#def-softmax" data-hs-def="#def-softmax">带温度的 softmax</a> 的定义。</p>
```

- **类名与属性**：`dfn`（base：半粗强文字色）；`.hs-term`（半粗）；`.hs-term[data-hs-def]` 加强调色点状下划线与 `cursor: help`。`data-hs-def` 的值是定义块的选择器。
- **状态**：点击时，`hs-reading.js` 弹出预览：标题按读者看到的样子取目标里的 `.hs-block__head`——种类与名称不会粘连，CSS 生成的名称括号也写进标题，例如“定义 1（带温度的 softmax）”，`:lang(en)` 的块为“Definition 1 (Softmax)”；两个 `span` 之间写不写空格结果相同；没有块头时标题为“定义”。预览的 `aria-label` 与标题相同。内容取 `.hs-block__body`（没有则为整个目标），底部链接“查看定义原文”。
- **响应式**：同脚注预览。
- **可访问性与键盘**：用 `<a href="#定义id">` 作为触发器：可聚焦，无 JS 时直接跳到定义。预览的焦点与关闭行为同脚注。
- **动效级别**：L2（预览）。
- **组合建议**：Definition on demand 模式：首现定义 + `data-hs-def` 回看 + 记号表（见 [patterns.md](../patterns.md)）。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 悬停即显示的脚注 / 定义 | 不实现（预览只响应点击，避免“只在悬停里”的信息） | 保持点击预览；必要信息写进正文 |
| 自动编号的图、表、公式交叉引用 | 未实现；编号手写 | 构建脚本生成编号与引用文字，id 保持稳定 |
| 自动生成参考文献编号与正文引用 | 未实现；列表编号由 CSS 计数，正文编号手写 | 构建时从一份文献数据生成两处文字 |
| 打印时边注转为页脚脚注 | 部分：打印时边注变为行内小字，不移到页脚 | 接受行内形式；需要严格脚注时改用 `.hs-footnotes` |
| 多条边注对齐到同一段的不同行 | 未实现（每个 `.hs-annotated` 一条） | 把段落拆成多个 `.hs-annotated`，每段配一条 |
| 版本更正记录 | 无专属组件 | `section` + `h2` + `ol.hs-timeline.hs-timeline--dated`（见 [data.md](data.md)） |

## 实现现状与注意事项

- `data-numbered` 会给容器内所有 `h2` / `h3` 编号，包括小结、版面、对话框里的标题；不该编号的加 `data-unnumbered`。
- 点击预览共用一个弹层（`#hs-preview`），同一时刻只显示一个。
- 表面上下文 `--hs-surface`：`.hs-plate`（白纸）、`.hs-plate--lit`（夜色底 `--color-surface-tint`）、`.hs-callout`（各自的状态底色）、`.hs-summary` 把自己画的底色写进这个组件变量，`--outline` 版面继承外层。里面表格的吸顶表头与冻结列用它作底色，所以不会在白纸或夜色上露出一条画布色。自建的带底色容器里放表格时，同样设置 `--hs-surface`。
