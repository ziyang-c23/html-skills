# 布局与空间

## 什么时候读这份文件

决定页面构图（哪些通道启用、图放多宽、侧注放哪里、要不要目录栏）、处理响应式折叠、sticky 偏移、垂直节奏或打印版式时读。实现全部在 `assets/css/layout/layout.css`（`@layer layout`）、`assets/css/base/base.css` 的流式规则和 `assets/css/print.css`；间距与通道尺寸 token 在 [tokens.css](../../assets/css/tokens.css)。

---

## 1. 一个栅格，多种构图

页面结构不固定，固定的是一套**具名通道**。布局 = 决定哪些通道启用、它们在各断点如何折叠。

### 1.1 文章通道网格 `.hs-article`

```css
grid-template-columns:
  [full-start] minmax(var(--hs-edge), 1fr)
  [wide-start] var(--hs-bleed-l)
  [text-start] minmax(0, var(--hs-measure)) [text-end]
  var(--hs-margin-gap)
  [margin-start] var(--hs-margin) [margin-end]
  var(--hs-bleed-r) [wide-end]
  minmax(var(--hs-edge), 1fr) [full-end];
```

| 通道 | 选择器 | 范围 |
|---|---|---|
| text | 默认（`.hs-article > *`）、`.hs-lane-text` | 阅读列，宽度 `--hs-measure` |
| wide | `.hs-lane-wide`、`.hs-figure--wide`、`.hs-plate--wide` | 左右各外扩 bleed；≥1200px 时向右包含边栏通道 |
| full | `.hs-lane-full`、`.hs-figure--full`、`.hs-plate--full`、`.hs-band` | 整个视口宽 |
| margin | `.hs-lane-margin` | 边栏通道（≥1200px 才存在，以下并入 text） |
| page | `.hs-lane-page` | text 起点到 margin 终点 |

局部变量（只在 `.hs-article` 上改）：`--hs-edge`（两侧最小留白，默认 `--gutter`）、`--hs-measure`（默认 `--measure`；`:lang(zh)` 下 `--measure-cjk`；`data-measure="narrow"` 时 `--measure-narrow`）、`--hs-bleed-l` / `--hs-bleed-r`、`--hs-margin`、`--hs-margin-gap`。`data-margin="off"`（≥1200px）关闭边栏通道，把右侧改为 bleed。

各宽度下的实际尺寸（Chromium 159 实测，中文页面，单位 px，“起点 + 宽度”）：

| 视口 | text | wide | page | full | 边栏通道 |
|---|---|---|---|---|---|
| 390 | 21 + 347 | 同 text | 同 text | 0 + 390 | 无 |
| 768 | 44 + 680 | 0 + 768 | 同 text | 0 + 768 | 无 |
| 1024 | 172 + 680 | 124 + 776 | 同 text | 0 + 1024 | 无 |
| 1200 | 187 + 680 | 91 + 1018 | 187 + 922 | 0 + 1200 | 893 + 216 |
| 1440 | 306 + 680 | 210 + 1021 | 306 + 925 | 0 + 1440 | 1014 + 216 |

所有子元素都带 `min-width: 0`，长代码、宽表不会撑开网格。

### 1.2 注释行 `.hs-annotated`

`.hs-annotated` 占 `text-start / margin-end`，用 `subgrid` 继承文章的列线；第一行里普通子元素放 text 通道，`.hs-margin`、`.hs-sidenote`、`aside` 放 margin 通道，与段落**顶端对齐**。用于侧注、边注、边栏小图、定义。

```html
<div class="hs-annotated">
  <p>正文……<a class="hs-noteref" href="#sn-1">1</a></p>
  <aside class="hs-sidenote" id="sn-1" data-n="1">侧注内容。</aside>
</div>
```

<1200px 时侧注改为紧随其块的内联块（`margin-top: var(--space-4)`，`--color-surface-tint` 底，左侧 2px `--color-line`），**不隐藏**；打印时同样内联，8.5pt。

### 1.3 全幅色带 `.hs-band`

`.hs-band` 在文章里占 full 通道，自身也是 `subgrid`，内部子元素回到 text 通道（`.hs-lane-wide` / `.hs-lane-full` 可外扩），上下 `--space-section` 内边距。用于章节开场、全宽图组或需要换底色的一段；色带本身的底色由页面局部指定语义 token。

## 2. 外壳：带持续导航的页面

`.hs-shell`：居中容器，宽 `min(100% - 2 × --gutter, --container-max)`（86rem），列间距 `--lane-gap`。外壳里的 `.hs-article` 设 `--hs-edge: 0`。

| 外壳 | ≥1024px | ≥1200px | ≥1440px | <1024px |
|---|---|---|---|---|
| `.hs-shell--longform` | 左侧 `--lane-rail`（12.5rem = 200px）导航栏 + 文章（`--hs-measure: var(--measure-docs)` 44em = 748px，左外轨收紧为 `minmax(0px, 0.25fr)` 避免目录旁大块留白） | 文章去掉左右 bleed，保留边栏通道（13.5rem = 216px）：wide = page | 同左 | 栏隐藏 |
| `.hs-shell--docs` | 左栏 + 文章；文章无边栏通道，bleed 3rem，`--hs-measure: var(--measure-docs)`（44em = 748px） | 同左 | 第三列 13rem 给 `.hs-rail--toc`（本页目录） | 栏隐藏 |

- `.hs-rail--sticky`（≥1024px）：`top: calc(var(--header-height) + var(--space-6))`（90px），`max-height: calc(100vh - var(--header-height) - var(--space-8))`，内部可滚动，`overscroll-behavior: contain`。目录脚本会滚动这个栏，让当前项保持可见。
- `.hs-rail--toc` 在 1024–1439px 隐藏，只在 ≥1440px 出现。
- <1024px 所有 `.hs-shell > .hs-rail` 隐藏，除非带 `.hs-rail--inline`（作为普通块留在流中）。窄屏的目录应在文章内另放一个 `details.hs-toc.hs-toc--inline.hs-rail--inline-only`：`.hs-rail--inline-only` 在 ≥1024px 隐藏（flagship 即如此）。

外壳实测（px）：longform 在 1200 时栏 200、text 640、边栏 216；在 1280 时栏 200、text 714、wide 957、边栏 216；在 1440 时栏 200、text 748、wide 993、边栏 216（目录与正文间距 51px）。

## 3. 布局原语

| 类 | 机制 | 可调变量 |
|---|---|---|
| `.hs-stack` | 纵向 flex，`gap` | `--hs-gap`（默认 `--space-5`） |
| `.hs-cluster` | 换行的横向 flex，垂直居中 | `--hs-gap`（默认 `--space-3`） |
| `.hs-grid` | `repeat(auto-fit, minmax(min(100%, var(--hs-min)), 1fr))` | `--hs-min`（默认 16rem）、`--hs-gap`（默认 `--space-6`） |
| `.hs-split` | 单列；≥768px 两列 `--hs-split-a` / `--hs-split-b`（默认 1fr 1fr） | `.hs-split--golden`（1.618 : 1）、`.hs-split--reverse`（1 : 1.618）、`--hs-gap`（默认 `--space-8`） |
| `.hs-switcher` | 容器宽度低于阈值时整体从横排切为竖排（flex-basis 技巧） | `--hs-threshold`（默认 40rem）、`--hs-gap`（默认 `--space-6`） |
| `.hs-center` | 居中并限制宽度 | `--hs-measure`（未设时取 `--measure`） |

原语只管空间关系，不带颜色和装饰。变量在页面 `@layer page` 里或元素 `style` 上设置，取值只用语义 token。

## 4. 构图配置 L1–L10

编号沿用 `docs/research/content-landscape.md` §5.1。场景选择与读者任务见 [layouts.md](../layouts.md)。

| 配置 | 通道与行为 | CSS 实现 | 窄屏 |
|---|---|---|---|
| L1 Essay | text + margin；图可进 wide/full | `.hs-article`（可加 `[data-voice="serif"]`）+ `.hs-annotated` 侧注 + `.hs-figure--wide/--full` + `hr.hs-asterism` | 单列；侧注内联 |
| L2 Long-form | rail + text + margin + wide | `.hs-shell.hs-shell--longform` > `nav.hs-rail.hs-rail--sticky`（内含 `.hs-toc[data-hs="toc"]`）+ `.hs-article`；窄屏目录 `details.hs-toc--inline.hs-rail--inline-only` | <1024 栏隐藏、显示行内目录 |
| L3 Sticky stage | 步骤文本 + sticky 舞台 | `.hs-scrolly` > `.hs-scrolly__stage` + `.hs-scrolly__steps` > `.hs-scrolly__step`；≥1024 两列（步骤 0.8fr 左、舞台 1.2fr 右，舞台 `top` 90px，步骤最小高 85vh） | 舞台在上、`max-height: 52vh`、`top` 76px；步骤 60vh，文字放半透明画布底卡片 |
| L4 Procedure | text + wide 代码与输出，步骤锚点 | 无专用布局类：`.hs-article` + `ol.hs-steps`（`li[data-state="done"]`、`li[aria-current="step"]`）+ `.hs-code` / `.hs-terminal` / `.hs-output` 放 `.hs-lane-wide` + `.hs-checkpoint` | 单列 |
| L5 Docs shell | 导航 rail + text + 本页目录 rail | `.hs-shell.hs-shell--docs` > 左 `.hs-rail` + `.hs-article` + 右 `.hs-rail.hs-rail--toc`；条目用 `.hs-api`、`.hs-params` | <1440 无右栏；<1024 无左栏 |
| L6 Workbench | 控件、舞台、读数同屏 | `.hs-workbench` > `__stage`、`__controls`、`__readout`；≥1024 左列控件 + 读数（`minmax(15rem, .34fr)`），右列舞台跨两行 | 舞台 → 控件 → 读数 |
| L7 Briefing | 结论与 KPI → 图 → 明细 | `.hs-briefing` > `.hs-briefing__verdict`（衬线 `--text-xl`，最宽 30em）+ `.hs-kpis` + `.hs-figure--wide` + `.hs-table-wrap` | 单列；KPI 两列 |
| L8 Spec sheet | 固定字段的定义列表 | `dl.hs-spec` > `div` > `dt` + `dd`；≥768 为 12rem 标签列 + 内容列 | 标签在上 |
| L9 Exhibit | 可变尺度媒体 + 展签 | `.hs-exhibit`（≥768px 为 12 列，更窄时单列），子元素 `data-span="4|5|6|7|8"`、`data-offset="1|2|5|7"`（≥768 生效，两者可同时写：跨度是终点，偏移是起点）；放在 `.hs-lane-full` 或 `.hs-band` 内 | 每项全宽 |
| L10 Chronicle | 时间轴 + 详情 | `.hs-chronicle` > `ol.hs-timeline`（`--dated`）+ `.hs-chronicle__detail`；≥1024 两列（1fr / 1.1fr），详情 sticky `top` 90px | 详情在时间轴后 |

同一页可以组合多个配置（例如 L2 外壳中嵌一段 L3 与一段 L6）。不要为新内容硬套最接近的配置；配置不能表达时，按 [evolution.md](evolution.md) 做实验。

## 5. 断点

只用五个宽度：**480 / 768 / 1024 / 1200 / 1440 px**（`max-width` 写成 x.98）。`--bp-sm` … `--bp-2xl` 在 tokens.css 中只作文档和 JS 参考，媒体查询不能读取变量。

| 断点 | 变化 |
|---|---|
| <480 | `.hs-spine` 角色列与正文改为上下排列 |
| ≥768 | 文章 bleed 3rem（wide 通道出现）；`.hs-split` 两列；页眉 `.hs-nav` 显示（<768 隐藏）；`.hs-kpis` 按 `--hs-kpi-count`（默认 4）列；`.hs-pager` 两列；`.hs-spec`、`.hs-deflist--inline`、`.hs-slots`、`.hs-setup`、`.hs-versus`、`.hs-insight`、`.hs-adr`、`.hs-timeline--dated` 改为标签列 + 内容列；`.hs-exhibit` 的 span/offset 生效；页脚分列；拉引用的引号悬挂到左侧；`.hs-plate` 圆角从 `--radius-lg` 变为 `--radius-xl`；画廊首图 `data-feature` 跨 2×2 |
| ≥1024 | 外壳出现左栏并 sticky；`.hs-scrolly`、`.hs-workbench`、`.hs-chronicle` 变为两列；`.hs-derivation` 变为“表达式 / 理由”两列；`.hs-case`、`.hs-source-pair`、`.hs-cover--split` 两列；`.hs-dash` 的 `data-span` 生效；⌘K 按钮显示文字与快捷键（<1024 只剩图标，文字留给读屏）；`.hs-floatnav[data-mobile-only]` 与 `.hs-rail--inline-only` 隐藏 |
| ≥1200 | 边栏通道出现（216px），`.hs-annotated` 侧注移入；文章 bleed 改为左 6rem、右 0；longform 外壳中文章 bleed 归零；侧注去掉窄屏底色与竖线 |
| ≥1440 | docs 外壳出现第三列本页目录 |

## 6. Sticky 与滚动偏移

| 对象 | 偏移 |
|---|---|
| 页眉 `.hs-header` | `top: 0`，`z-index: var(--z-header)`；高度 `--header-height`（60px）+ 1px 下边框 |
| 锚点跳转与焦点滚动 | 只有一处：`html { scroll-padding-top: var(--scroll-offset) }`，`--scroll-offset` = 60 + 20 = 80px，保证被聚焦或跳转到的元素不被页眉遮住。不再另设 `:target { scroll-margin-top }`（两者叠加会让偏移翻倍） |
| 左栏 `.hs-rail--sticky` | 90px（`--header-height` + `--space-6`） |
| 滚动叙事舞台 `.hs-scrolly__stage` | <1024：76px；≥1024：90px |
| 编年详情 `.hs-chronicle__detail` | 90px |
| 表头 `.hs-table thead th` | `top: 0`，但相对 `.hs-table-wrap` 这个滚动容器；只有 `.hs-table-wrap[data-max]` 限高滚动时才会吸顶。多行表头时整个 `thead` 作为一块吸顶，各行不再分别吸顶、互相覆盖。表头底色取 `var(--hs-surface, var(--color-canvas))`，放在纸面板、发光板或 callout 里时与所在表面一致 |
| 冻结首列 `.hs-table--freeze` | 可选：每行第一个单元格 `position: sticky; inset-inline-start: 0`，宽表横向滚动时行标题保持可见；底色同样取 `--hs-surface`，右侧一条 `--border-hairline` 的 `--color-line-subtle` 分隔；左上角单元格叠在最上层 |
| 目录高亮的判定线 | 页眉实际高度 + 24px + 视口高度 18%（`hs-navigation.js`） |

## 7. 间距节奏

基本单位 **L = 30px**（`--space-6` = 1.875rem），对应 17px 正文的一行（17 × 1.78 = 30.26px）。

| Token | px | 关系 | 典型用途 |
|---|---:|---|---|
| `--space-1` | 4 | | 图标与文字、细小间隙 |
| `--space-2` | 8 | | 控件内部、紧密组 |
| `--space-3` | 12 | | 图注与图、表格单元 |
| `--space-4` | 16 | | 标题之后、卡片内边距 |
| `--space-5` | 20 | ⅔L | 段距 `--space-flow`、板内边距 |
| `--space-6` | 30 | 1L | `.hs-grid` / `.hs-switcher` 默认间距、工作台与编年的列距 |
| `--space-7` | 40 | | 元数据项之间 |
| `--space-8` | 60 | 2L | h3 之前、`.hs-main` 顶部 |
| `--space-9` | 90 | 3L | h2 之前、`hr.hs-asterism` 上下、文头顶部 |
| `--space-10` | 120 | 4L | 字体封面 `.hs-cover--type` 顶部 |
| `--space-11` | 180 | 6L | 已定义，未使用 |

流式 token（390 / 768 / 1280 / 1440 px）：`--space-block` 30 / 34.56 / 44.8 / 48（图、代码、表、板、callout 前后）；`--space-section` 60 / 78.08 / 108.8 / 118.4（`.hs-section`、`.hs-band` 上下，页脚之前）；`--gutter` 21.3 / 32.64 / 48 / 52.8（页面两侧）；`--lane-gap` 20 / 22.08 / 27.2 / 28.8（外壳列间距、text 与边栏之间）。

规则：同一容器内只用流式规则给出的间距，不在单个元素上手调 margin；控件与微间距（`--space-1` … `--space-5`、`--space-7`）遵循 4px 栅格，段落与章节宏距（`--space-6`、`--space-8` … `--space-11`）锚定正文行高 `L`。分组遵循**单一边界原则**：留白、表面色差（如 `.hs-plate` / `.hs-summary`）与发丝线三选一，不在已有纸面容器内叠加带框子卡片或多余分割线；需要额外章节分隔时用 `hr` 或 `hr.hs-asterism`，或工具类 `.hs-mt-flow` / `.hs-mt-block` / `.hs-mt-section` / `.hs-mt-0`。

## 8. 响应式折叠规则

1. **边注 <1200px 内联**，紧随所属段落，从不隐藏。
2. **导航栏 <1024px 隐藏**，用行内目录（`.hs-toc--inline` + `.hs-rail--inline-only`）和命令菜单（⌘K / Ctrl+K）代替。
3. **左右并排 <768px（`.hs-split`）或 <1024px（工作台、滚动叙事、编年、推导）改为上下堆叠**；工作台堆叠时舞台在最前。
4. **宽内容在自身容器内滚动，不让页面横向溢出**：表格放 `.hs-table-wrap`（两侧有滚动阴影，溢出时可聚焦；行标题需要一直可见时加 `.hs-table--freeze`），代码在 `pre` 内滚动，轮播 `.hs-carousel` 与 `.hs-vtimeline` 用原生横向滚动 + scroll-snap。单列网格（图、面板、图表容器、主张卡、先预测后揭示等）一律用 `minmax(0, 1fr)`，宽子元素在自己的盒子里滚动，不会把列撑宽。
5. **图宽跟通道走**：wide/full 在 <768px 等于 text/视口；不要在窄屏缩小图内文字（SVG 文字由 `HtmlStyle.fitText` 保持设计字号，见 [graphics-media.md](graphics-media.md)）。
6. **触控目标在窄屏不缩小**（见 [交互系统](../interaction.md) §9）。

## 9. 打印

`assets/css/print.css`（`@layer print`，最后一层）：

- 纸张 A4，页边距 18mm（上）16mm（左右）20mm（下），首页上边距 14mm；`body` 用打印专用 token `--text-print`（10.5pt）与 `--leading-print`（1.6）；页面背景改为 `--color-surface`；`color-scheme: light`，`--header-height` 设为 0（后三项都在 tokens.css 的 `@media print` 中）。
- 隐藏界面：页眉、页脚导航、跳转链接、回到顶部、浮动导航、通知区、命令菜单、复制按钮、代码操作区、视口控件与提示、轮播按钮、可探索控件与预设、传输条、表格工具栏、标题锚点、`.hs-rail`、`[data-print="hide"]`，以及除 `.hs-thumb` 与可排序表头按钮 `.hs-table th button`（仅隐藏其排序箭头）外的所有 `button`。所有 `dialog` 与 `[popover]` 及其 `::backdrop` 也不打印，即使正开着：灯箱、模态框、抽屉、命令菜单、脚注预览、提示框都不会盖在第一页上（用 `page.pdf()` 核对：五种浮层开着时导出的 PDF 与什么都没开时页数相同，正文文字相同）；需要打印的内容不要只放在浮层里。`.hs-only-print` 在打印时显示（它的隐藏规则只写在 `@media not print` 里：工具层的 `!important` 会压过打印层的 `!important`，因为重要声明按层倒序生效）。
- 单列：外壳与文章网格改为块级流；侧注与边注内联（`--text-print-note` 8.5pt，左侧 `--border-print-note` 1.5pt 线）。
- **发光板按纸面打印**：`[data-theme]`、`.hs-plate--lit`、`.hs-terminal`、`.hs-viewport`、`.hs-lightbox` 强制 `color-scheme: light`；板、终端、代码、研究块、callout、摘要、设置卡统一为纸面底 + `--border-print`（0.75pt）线框、无阴影；去掉发光板纹理；视口里的 `canvas` 不打印。
- 分页：标题后不分页；段落、列表项 orphans/widows 3；图、`pre`、表、板、研究块、callout、公式、代码、KPI、设置卡、步骤、API 条目、调试示例、主张卡内部不分页；表头在每页重复。
- 宽内容一律留在纸面内（用 `page.pdf()` 与打印仿真验证）：表格包裹、代码与伪代码在纸面上不限高、不滚动；代码、伪代码、终端与输出 `pre-wrap` 折行，带行号的 `.hs-code` 与 `.hs-algorithm li` 取消 `max-content` 最小宽度，长行在下一行继续；表格取消 `--hs-table-min`、宽 100%、字号 `--text-print-note`、单元格可在任意处折行、内边距 `--space-1`（29 列的对比度表恰好排进 A4 版心）；块级公式不再是滚动框，略宽于版心时伸进页边而不是被裁掉——更宽的公式请拆成多行推导。
- 读者选择的阅读深度（`[data-depth]`）不影响打印，三层全部印出；先预测后揭示的答案一律印出。
- 链接：统一下划线；`.hs-article` 内以 `http` 开头的外链（除 `.hs-cite`、`.hs-noteref`）在链接后打出 ⟨URL⟩。
- 折叠内容打印为展开：CSS 强制 `details` 内容显示；`html-style.js` 在 `beforeprint` 时打开所有 `details`、移除 `hidden="until-found"`，`afterprint` 恢复。
- 动效不打印中间态：`.hs-reveal`、`.hs-draw`、`.hs-text-reveal` 强制终态，全部动画与过渡关闭。

## 10. 已知缺口与设计边界

1. longform 外壳在 1200–1279px 时，栏、文本与边栏通道争宽，文本通道在 1200 宽实测为 640px（1280 宽恢复到 714px，1440 宽达 748px）。
2. 绝大多数组件响应视口媒体查询（目前 `.hs-progress-steps` 使用容器查询）；放入窄容器（如工作台侧栏）的其他组件不会按容器宽度折叠。
3. docs 外壳在 1024–1439px 隐藏右侧本页目录，作者需按需放置行内目录 `.hs-toc--inline`。
4. L4 Procedure 直接由 L1/L2 与 `.hs-steps` 组合，无独立外壳类；L3 滚动叙事的当前步激活由 `hs-motion.js` 的 `data-hs="scrolly"` 统一提供（`hs:step` 事件）。
5. 打印时核心脚本 `html-style.js` 会在 `beforeprint` 对宽于版心的块级公式按比例缩放到最低 `65%` 字号；极端超长的公式仍应拆分为 `.hs-derivation` 多行推导。
6. 预留公共 token `--space-0`、`--space-11`、`--ratio-golden` 与 `--bp-*` 供页面按需使用，共享层自身未引用（完整清单见 [tokens.md](tokens.md) §6）。
