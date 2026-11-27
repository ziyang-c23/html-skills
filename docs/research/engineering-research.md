# html-style 工程研究：渐进加载与工程组织

日期：2026-11-23。本文是 html-style 工程组织的研究记录。早期调研已核验的 d3-zoom、Scrollama、Three.js、98.css、View Transition、DTCG 首读等结论继续有效，本文不重复。

本文是维护者研究记录，**不是常规页面任务的路由目标**：SKILL.md 只在“修改 html-style 自身的工程结构”时指向这里。

## 目录

0. 结论摘要
1. 方法、证据等级与环境
2. 来源日志（A Token 与 CSS 架构 · B 平台能力 · C 数学/代码/图表 · D 字体 · E 运行时 · F 测试 · G 官方 Agent Skills · H 社区 Skill · I 单文件导出）
3. 本地浏览器实测
4. 早期原型的工程问题（重建依据）
5. 综合建议（5.1 仓库布局 · 5.2 Token · 5.3 CSS 分层与导入 · 5.4 JS 运行时 · 5.5 数学/代码/图表 · 5.6 字体 · 5.7 Lint · 5.8 测试矩阵 · 5.9 SKILL.md 渐进加载 · 5.10 单文件导出与体积）
6. 反模式
7. 迁移顺序与未决问题
8. 不可达与受限来源

---

## 0. 结论摘要

1. **file:// 约束已实测**（Chromium 159 headless shell）。
   - 会失败：外链 `type="module"`、`import()`、`fetch()`、同步 XHR、`new Worker('x.js')`。对外链样式表读取 `cssRules` 抛 `SecurityError`。
   - 可用：classic `defer`、相对路径 `@font-face`、`@import … layer()`、Blob Worker、`<script type="application/json">` 内联数据。`localStorage` 可用，且跨目录共享。
   - 推论：运行时只用 classic 脚本；token 只经 `getComputedStyle` 读取；数据内联。
2. **Token**：`design-system/tokens.css` 仍是唯一编辑源。
   - 文件内分 primitive → semantic 两段；组件 token 只在组件作用域声明。
   - 主题：`color-scheme` + `light-dark()`。`[data-theme]` 只切换 `color-scheme`，不重复任何颜色值。
   - 主题相关颜色不得用 `@property` 注册。实测注册后，嵌套暗色区块仍显示浅色。
3. **CSS**：自有文件各自包一层具名 `@layer`；入口先声明层序，再平铺一层 `@import`。第三方 CSS 用 `layer(vendor)` 导入。
   - file:// 下 @import 的成本测不出来。
   - HTTP 下每多一层导入就多一个往返。每个 CSS 加 150 ms 延迟时，首次内容绘制（FCP）实测 180 → 340 → 500 ms。
4. **JS**：core 常驻，可选模块按页 `<script defer>`。
   - 模块以 `HtmlStyle.register` 注册；`DOMContentLoaded` 时 `initAll`。实测 defer 脚本全部先于该事件执行。
   - 初始化方式取 GOV.UK：幂等、逐实例 try/catch、作用域与错误回调。数据属性语法借鉴 Stimulus/Catalyst。
   - 不采纳 Alpine.js。
5. **数学**：输出格式为 MathML Core（手写，或构建期用 Temml 转换），TeX 原文放 `<annotation>`。
   - 禁用 `mfenced`/`menclose`：实测 Chromium 不渲染其括号与边框。
   - KaTeX、MathJax 不进运行时。
6. **代码**：默认纯 `<pre><code>`。需要高亮时用 Shiki 构建期输出，颜色映射到 token。页面内不运行 Prism 或 highlight.js。
7. **图表**：默认手写或生成的 SVG，配 figure、caption 和数据表。
   - 复杂静态图：可在构建期用 Observable Plot SSR 生成。
   - 密集时间序列：才引入本地 vendored uPlot。
   - 不采纳 Chart.js。
8. **字体**：拉丁品牌字体用本地 woff2 + `swap` + `size-adjust` 回退。中文默认用系统字体栈。
   - 品牌中文只做每页标题子集：27 字实测 7.9 KB（WOFF）。
   - 正文 717 字子集实测约 125 KB（WOFF），导出单文件时再 ×4/3。
9. **Lint**：Python 标准库脚本作为门禁，规则见 5.7；stylelint ≥18 作为可选镜像。
   - 当前仓库已能检出真实问题：打印样式里的 `#777`/`white`/`black`；`700px`/`767px`/`1000px` 三套断点；运行时写入的 `--scroll-progress` 尚未登记。
10. **测试**：在现有 4 宽度 × 9 页之上新增：
    - file:// 通道
    - 主题 × 系统偏好 4 组合、forced-colors
    - axe 增加 `wcag21aa`/`wcag22aa`
    - 视觉基线按平台分目录
11. **SKILL.md**：
    - 篇幅：正文目标 ≤150 行（规范上限 500 行 / 5k token）。
    - 描述：写“做什么 + 何时用”，不写流程摘要。
    - 内容：硬规则与 gotchas 留在 SKILL.md。
    - 路由：路由表按“任务信号 → ≤3 个一层深文件 → 验证命令”编排。
    - 能用正则或脚本判定的约束交给脚本。

---

## 1. 方法、证据等级与环境

- **访问状态写法**：
  - `源码/README`：从 raw.githubusercontent.com 或 GitHub 读到原文件。
  - `文档页`：官方文档站。
  - `部分`：被工具截断或有付费墙，只核验已读部分。
  - `不可达`：错误码或超时，按规则不绕行。
  - `本地实测`：在本地浏览器中复现。
- **Star 数**：只记录 `api.github.com/repos/…` 返回的 `stargazers_count`（2026-11-23 读取），写作 ★N；未经 API 读到的一律不写。
- **取证方式**：G、H 两组（Agent Skills）、第 3 节浏览器实测与第 4 节审计为直接核验；A–F、I 组按相同工具与规则抓取原文并摘录，未逐条二次复核。引用均为原文短句，未翻译改写。
- **实测环境**：
  - Linux aarch64；Playwright 1.65.1 自带 Chromium headless shell **159.0.8154.6**。
  - axe-core 4.14.1，@axe-core/playwright 4.14.0。
  - fontTools 4.65.0；缺 brotli，无法输出 woff2。
  - 不同平台、不同浏览器版本的渲染不能共用一份视觉基线。
- **夹具与脚本**：探针夹具与脚本不随仓库发布；第 3 节写明了每项的测法，可据此重建。

---

## 2. 来源日志

### A. Token 与 CSS 架构

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| A1 | [Open Props](https://github.com/argyleink/open-props) ★5,584 | 源码/README（`README.md` 404，实际文件为 `readme.md`）；`src/props.*.js`、`build/props.js`、`package.json`（1.7.23，MIT） | 每类别一个 JS 源，生成 `props.<category>.css`；默认选择器 `:where(html)`；数字阶梯如 `--size-1…15`、`--gray-0…12`、`--font-size-fluid-0…3`（clamp）；`package.json` 按类别导出子集；暗色用 PostCSS `@custom-media --OSdark` 与 `[data-theme="dark"], .dark` 开关文件；另生成 DTCG `open-props.resolver.json`（version 2025.10） | **改造**：采用类别化数字阶梯、`:where()` 零特异性、DTCG 仅作派生导出；不采纳 PostCSS 自定义媒体与 CDN 分发（需构建/联网） |
| A2 | [Radix Colors](https://github.com/radix-ui/colors) + [理解 12 级](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale) ★1,748 | 源码/README + 文档页 | 12 级用途：1 App 背景 … 6 细分隔线、7 UI 边框与焦点环、8 hover 边框、9 实色背景、10 hover 实色、11 低对比文字、12 高对比文字；正文另称“Step 8 … focus rings”，与表格不一致；11/12 在同色阶 step 2 背景上保证 APCA Lc 60/90；每色有 light/alpha/dark/dark-alpha；v3.0.0 用 `@supports` + `@media (color-gamut: p3)` 提供 P3；别名指南反对 “CardBg” 式命名，并称不建议生产环境用 CDN 导入 | **采纳** 12 级用途契约作为品牌色阶语义；**改造**：值由脚本生成后写入 tokens.css，并显式选定焦点环所用级别 |
| A3 | [Utopia](https://utopia.fyi) + [utopia-core](https://github.com/trys/utopia-core) ★141 | 源码 `src/index.ts` + 计算器/博客页 | `calculateClamp`：slope =（maxSize−minSize）/（maxWidth−minWidth），按 16 换算 rem，保留 4 位小数；默认 360→1240 视口、18→20px、比率 1.2→1.25；输出 `--step--2…--step-5`；空间阶 `--space-3xs…3xl` 与跨级对 `--space-s-l`；`checkWCAG()` 报告 200% 缩放失败的步级 | **采纳** 公式与命名；clamp 值预计算写入 tokens.css，参数与 WCAG 1.4.4 检查记录在 tokens 文档 |
| A4 | [Every Layout](https://every-layout.dev/layouts/) | 部分：Stack、Sidebar、Switcher 免费页已读；Cluster 付费 | 13 个原语；Stack 用 owl `* + *`；Sidebar 用 `flex-grow:999` + `min-inline-size:50%`；Switcher 用 `flex-basis: calc((var(--threshold) - 100%) * 999)`；Cluster 机制未确认 | **改造**：用纯 CSS 类重写 Stack/Sidebar/Switcher（不用其自定义元素运行时），不复述付费内容 |
| A5 | [Pico CSS](https://github.com/picocss/pico) + 文档 color-schemes/css-variables ★16,810 | 源码/README + 文档页；API `archived: true` | “Pico CSS is no longer maintained”，v2.1.1 为最终版；有 classless 构建；`--pico-` 前缀 130+ 变量；三态主题：`[data-theme=light], :root:not([data-theme=dark])` + 媒体查询内 `:root:not([data-theme])` + `[data-theme=dark]`；文档承认暗色值要写两遍 | **改造**：沿用三态主题语义（auto/light/dark）；用 `light-dark()` 消除双写；**不采纳**为依赖（已归档、Sass） |
| A6 | [Water.css](https://github.com/kognise/water.css) ★8,657 | 源码/README + 演示页 | classless；auto/dark/light 三份构建；20 个变量（`--background-body`、`--text-main`…）；无手动切换属性；最近推送 2024-02-11 | **不采纳**为基座；其小而语义化的变量集合可作 classless 基线参考 |
| A7 | [Tufte CSS](https://github.com/edwardtufte/tufte-css) ★6,596 | 源码 `tufte.css` + README + 演示页 | 边注：`label.margin-toggle` + `input[type=checkbox]` + `span.sidenote`；CSS 计数器编号；宽屏 `float:right; margin-right:-60%; width:50%`；`max-width: 760px` 以下靠 checkbox 展开；`input.margin-toggle{display:none}` | **改造**：学术页边注组件只取宽屏浮动与计数器。窄屏改用 `<details>` 或 button：`display:none` 的 checkbox 无法键盘聚焦。硬编码值改为 token |
| A8 | [Primer primitives](https://github.com/primer/primitives) ★422 | 源码：`src/tokens/{base,functional,component}`、`fgColor.json5`、`scripts/buildTokens.ts`、`src/platforms/css.ts` | JSON5 + `$value/$type/$extensions`；扩展 `org.primer.llm` 记录用法规则（如 fgColor.muted “Do NOT use for primary content.”）；CSS 名如 `--fgColor-muted`、`--bgColor-accent-emphasis`；14 个主题；`data-color-mode="auto"` + `data-light-theme`/`data-dark-theme`；Style Dictionary `outputReferences: true`、`brokenReferences: 'throw'` | **改造**：属性优先命名、每个 token 附面向 agent 的用法句、断引用即失败；**不采纳** JSON5 + Style Dictionary 工具链 |
| A9 | [IBM Carbon](https://github.com/carbon-design-system/carbon) + 主题/颜色文档 ★9,635 | 文档页 + `packages/themes` README（API 首次 403 限流，重试 200） | 主题 white/g10/g90/g100；token 为“role-based identifier … never change across themes”；layer-01/02/03 分层（浅色交替，深色逐层变亮）；hover 半步、active 两步、selected 一步；源数据为 DTCG 2025.10 + resolver | **改造**：表面层级模型（page → surface → raised）与 `-hover/-active/-selected` 状态后缀；**不采纳** Sass 与四主题全集 |
| A10 | [Spectrum](https://github.com/adobe/spectrum-design-data)（原 spectrum-tokens 已改名）★157 | 源码/README + spectrum.adobe.com 文档 + spectrum-css tokens README | 三层：primitive(global) → semantic → component，且“semantic tokens are the primary way consumers interact”；命名 = 意图–属性–状态（`accent-background-color-hover`）；`sets: {light, dark, wireframe}` 非 DTCG；Spectrum CSS 中颜色主题与尺度（medium/large）是独立两轴 | **改造**：三层词汇、命名语法、主题与密度正交；**不采纳** uuid/sets 文件格式 |
| A11 | [Style Dictionary](https://github.com/style-dictionary/style-dictionary) ★4,889 | 源码/README + 文档 dtcg/formats | “As of version 4, Style Dictionary has first-class support for the DTCG format”；2025.10 在 v5 仍在进行；`outputReferences: true` 输出 `var(--color-red)` 而非解析值 | **不采纳** 依赖；**改造** 其原则：语义 token 必须以 `var()` 引用 primitive，由 lint 强制 |
| A12 | [DTCG Format 2025.10](https://www.designtokens.org/tr/2025.10/format/) + resolver/color 模块 | 部分：格式页被截在约 49K/101K，类型清单改读 GitHub main 分支 markdown（可能与 2025.10 快照不同） | “Final Community Group Report 28 October 2025”；“It is not a W3C Standard nor is it on the W3C Standards Track.”；`$value/$type/$description/$extensions/$deprecated`；别名 `{group.token}` 与 JSON Pointer `$ref`；`.tokens.json`；resolver 模块处理 light/dark；main 分支写 dimension 单位只有 px/rem | **改造**：命名与 DTCG 兼容（不含 `.`、`{`、`}`），必要时从 tokens.css 生成 `.tokens.json`；**不采纳**为编辑源：`clamp()`/`vw`/`ch` 无法表达为 dimension |

### B. 平台能力（MDN 文本与 BCD 版本为摘录；末列为本地实测）

版本列为 Chrome / Firefox / Safari 的 `version_added`（BCD），`false` 表示不支持。

| # | 能力 | MDN Baseline / BCD | Chromium 159 实测 | 结论 |
|---|---|---|---|---|
| B1 | ES module 与 file:// | [MDN Modules on the web](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules/Modules_on_the_web)：“you can no longer view your HTML using the file:// protocol”；“module requests use CORS, and file:// URLs are never same-origin.” | 外链 module 被 CORS 拦截（origin `'null'`）；不含 import 的内联 module 可运行；`import()` 失败 | **采纳**：页面只用 classic 脚本，lint 禁止 `type="module"` |
| B2 | `@import` 及 `layer()` | [MDN @import](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@import)：Widely available（2015-07）；`layer()` 99/97/15.4；“must be defined at the top of the stylesheet, before any other at-rule (except @charset and @layer)”；MDN 未写性能注意。[web.dev](https://web.dev/learn/performance/optimize-resource-loading?hl=en)：“This results in what is known as a request chain”；且无法被 preload scanner 发现 | file:// 下 `@layer` 声明顺序生效；HTTP 瀑布实测见 3.5 | **改造**：只允许一层平铺导入；HTTP 托管时合并或改用多个 `<link>` |
| B3 | `@layer` | Widely（2022-03）；99/97/15.4 | 支持；较早层的 `!important` 胜过较晚层的 `!important`（实测） | **采纳** |
| B4 | `light-dark()` / `color-scheme` | Widely（2024-05），123/120/17.5 / Widely（2022-01），81/96/13 | 支持；主题组合见 3.3 | **采纳**；浏览器下限定为 Baseline 2024 |
| B5 | `oklch()` / `color-mix()` | 均 Widely（2023-05）；111/113/15.4，111/113/16.2 | 支持；相对颜色语法（`oklch(from …)`）也支持，但跨浏览器未核验 | **采纳** oklch/color-mix；相对颜色只在生成脚本里用 |
| B6 | `@property` | Baseline 2024（2024-07）；85/128/16.4 | 支持；但注册为 `<color>` 的 `light-dark()` token 会在声明处解析，嵌套暗区失效（3.3） | **改造**：只注册需插值、与主题无关的运行时属性 |
| B7 | 容器查询、`cqi` | Widely（2023-02）；105/110/16 | 支持 | **采纳**：组件内部响应优先用容器查询 |
| B8 | `@scope` | Baseline 2026 Newly（2026-03）；118/146/26.4，Safari 26–26.4 部分支持 | 支持 | **不采纳**（暂缓）：太新，且类名前缀已足够 |
| B9 | CSS nesting / `:has()` | Widely（2023-12）/ Widely（2023-12） | 均支持 | 共享 CSS **不采纳** nesting：它会增加正则 lint 与导出解析的难度。`:has()` **采纳**，少量用于状态样式 |
| B10 | `text-wrap: balance / pretty` | 属性 Widely（2024-03）；balance 114/121/17.5；pretty 117/**false**/26 | 均支持 | **采纳为增强**：标题用 balance，正文用 pretty，但不依赖它保证排版 |
| B11 | `hanging-punctuation` | Limited availability；false/false/26.5（部分） | `CSS.supports` 为 false | **不采纳** |
| B12 | `text-autospace` / `text-spacing-trim` | 前者 Baseline 2025 Newly（2025-11），140/145/18.4，BCD 注明初始值实现为 `no-autospace`；后者 Limited、Experimental，123/false/false | 均支持 | **改造**：`:lang(zh)` 显式设 `text-autospace: normal` 作增强；子集字体保留 `halt`/`chws` 以支持 trim |
| B13 | 跨文档 `@view-transition` | Limited；126 / preview / 18.2；“need to be on the same origin” | headless 159 下 file:// 两页跳转时，`pagereveal` 事件带 `viewTransition` | **改造**：只作装饰，不承载信息，跨浏览器不保证 |
| B14 | Popover / `<dialog>` / `closedBy` | Popover：Baseline 2025 Newly（2025-01）；dialog：Widely（2022-03）；`closedBy`：Limited | 均支持 | **采纳** dialog + `showModal()`；**改造** popover（特性检测后增强）；**不采纳** `closedby` |
| B15 | `<details>` / `name` / Invoker Commands | details Widely（2020-01）；`name` Baseline 2024（2024-09）；Invoker Baseline 2025 Newly（2025-12） | 均支持；`::details-content`、`interpolate-size` 也支持 | **采纳** details（`name` 不支持时退化为可同时展开）；**改造** invokers（增强 + JS 回退） |
| B16 | MathML Core | [ChromeStatus API](https://chromestatus.com/api/v0/features/5240822173794304)：109 起默认启用。ChromeStatus/[Igalia 博文](https://www.igalia.com/2023/01/10/Igalia-Brings-MathML-Back-to-Chromium.html)资料称“not implementing the complete list of MathML3”；MDN：Widely（2023-01）；`mfenced` 已弃用且非标准；`menclose` 非标准；`semantics`/`annotation` 属于 Core | 见 3.4 | **采纳** |
| B17 | `@font-face` 描述符 | `font-display` Baseline 2020-01；`size-adjust` Baseline 2023-09（Safari 17）；`ascent/descent/line-gap-override`：Limited（Safari 仅 preview） | `FontFace` 上三者均存在 | **采纳** display/size-adjust；**改造** override 系列，只作增强 |
| B18 | `data:` URL | Widely（2015-07）；Chromium/Firefox 上限 512MB，Safari 2048MB；Base64 “roughly a third larger” | 导出实测见 3.7 | **采纳**；体积预算按 ×4/3 计算 |

### C. 数学、代码、图表

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| C1 | [KaTeX](https://github.com/KaTeX/KaTeX) ★20,531 | README + [options](https://katex.org/docs/options.html) + font 文档；v0.19.1，MIT | `output` 可为 `html`/`mathml`/`htmlAndMathml`（默认后者）；`renderToString` 适合服务端；“Make sure to include the CSS and font files”；`trust` 默认 false；`throwOnError` 默认 true；起步模板用 classic `<script defer>`；体积 README 未写 | **改造**：只作构建期兜底，处理 MathML 渲染差的个别式子（需同时内联 CSS 与 woff2）；不进运行时 |
| C2 | [MathJax](https://github.com/mathjax/MathJax) ★10,955 | README + docs.mathjax.org（标为 4.0 文档）；Apache-2.0 | 默认从 cdn.jsdelivr.net 取字体，需配 `loader.paths`/`output.fontPath`；文档称 file:// 有额外跨源限制，建议本地服务器；SVG `fontCache: 'local'/'global'/'none'`；SVG 字形 “can't be copied and pasted” | **不采纳**运行时；构建期 TeX→SVG 仅保留为罕见情况的备选 |
| C3 | [Temml](https://github.com/ronkok/Temml) ★361 | README + temml.org + administration 文档；v0.14.0，MIT | LaTeX → MathML Core；README 体积表：Temml 173 KB，KaTeX 280 KB，MathJax 2.7.5 338 KB（作者自测）；“Chromium has some rendering bugs when using system fonts. It works better with the Latin Modern font, a 380 KB file.”；`annotate` 选项会关闭自动换行；服务端 `renderToString` | **采纳**为构建期转换器（开发依赖，输出提交到仓库）；按其浏览器问题表回归检查根号次数与可伸缩箭头 |
| C4 | [Prism](https://github.com/PrismJS/prism) ★13,078 | README；最新发布 v1.30.0（2025-03-10），默认分支为 v2 但未见 v2 发布 | 用 `language-xxx` 类；基于正则；“We are currently working on Prism v2 and will only accept security-relevant PRs” | **不采纳**运行时（v1 冻结、需运行时计算）；token 类名词汇可作参考 |
| C5 | [Shiki](https://github.com/shikijs/shiki) ★13,948 | README（main 为 v4.x）+ shiki.style 指南 | 基于 TextMate 语法；“ESM-only”；默认输出逐 token 内联 `style="color:…;--shiki-dark:…"`；`createCssVariablesTheme` 输出 `--shiki-token-*`；JS 正则引擎自 3.9.1 起支持全部内置语言；v1.1.6 时 `shiki/wasm` 为 623 KB min | **采纳**为**构建期**高亮：输出静态 span，颜色映射到 `--color-code-*`；不在页面运行（ESM-only，与 classic 规则冲突） |
| C6 | [highlight.js](https://github.com/highlightjs/highlight.js) ★25,019 | README + SECURITY + API 文档；BSD-3 | classic 脚本 + `hljs.highlightAll()`；自动识别语言；`hljs-` 类名；“All HTML to be highlighted should be properly escaped”；只维护 11.x | **不采纳**为默认；需要运行时兜底时才用自定义语言包，并显式指定语言 |
| C7 | [Observable Plot](https://github.com/observablehq/plot) ★5,433 | README + [官方镜像](https://observablehq.github.io/plot/getting-started)（observablehq.com 返回 HTTP 429）；v0.6.19，ISC | UMD 构建作为普通脚本导出 `Plot` 全局；依赖 D3；可用 `document: new JSDOM("")…` 在 Node 渲染；“Server-side rendering is only practical for simple plots of small data” | **改造**：构建期生成静态 SVG（开发依赖）；运行时不加载 |
| C8 | [uPlot](https://github.com/leeoniya/uPlot) ★10,667 | README；MIT | “~50 KB min”；Canvas 2D；“may begin to struggle beyond 100k in-view points”；无动画、无内置平移；未涉及无障碍；其自测表列 uPlot 47.9 KB、Chart.js v4.2.1 254 KB | **改造**：仅用于密集时间序列；本地 vendored IIFE，必须配 ARIA 名称与数据表 |
| C9 | [Chart.js](https://github.com/chartjs/Chart.js) ★67,819 | README + integration/accessibility 文档；MIT | UMD `chart.umd.min.js`；按需注册组件；canvas 内容“will not be accessible to screen readers”，需 `role="img"` + `aria-label` 或回退内容 | **不采纳**：canvas 无障碍成本高、体积大；手写 SVG 已覆盖当前需求 |

### D. 字体（摘录 + 本地测量）

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| D1 | [fontTools subset](https://fonttools.readthedocs.io/en/latest/subset/) ★5,335 | 文档页 + NEWS（检索 MATH）；最新 4.68.0 | `--text-file`、`--unicodes`、`--layout-features`、`--flavor=woff2`（“WOFF2 requires the Brotli Python extension”）、`--no-hinting`、`--desubroutinize`；changelog 有 MATH 表子集修复（#1635、#4096）。**本地**：fontTools 4.65.0 输出 woff2 时报 `ImportError: No module named brotli`，印证文档 | **采纳**为导出期子集工具；运行环境须装 brotli，否则只能输出 WOFF |
| D2 | MDN `@font-face` 描述符 + BCD | 文档页 + BCD JSON | 见 B17；`unicode-range`：页面只要用到范围内一个字符，就下载整个字体文件 | **采纳** `swap` + `size-adjust`；override 系列只作增强 |
| D3 | [Chrome：font fallbacks](https://developer.chrome.com/blog/font-fallbacks) | 文档页（重定向到 zh-CN 机器翻译版） | override 值 = 字体 ascent/descent/lineGap ÷ unitsPerEm；`size-adjust` = 平均字宽之比；提醒许多子集工具不更新 `xAvgCharWidth` | **改造**：在子集化**之前**按原字体度量计算回退参数 |
| D4 | [Capsize](https://github.com/seek-oss/capsize) / [Fontaine](https://github.com/unjs/fontaine) | README | Capsize 的 `createFontStack()` 生成 `local()` 回退 face 及 override；Fontaine 是 Vite/webpack/PostCSS 插件，其 playground 的 CLS 从 0.24 降到 0.054 | Capsize **改造**为一次性生成脚本；Fontaine **不采纳**（依赖打包器） |
| D5 | [Fontsource](https://github.com/fontsource/fontsource) ★6,298 | README + 文档 | 包名 `@fontsource/*` 与 `@fontsource-variable/*`；CSS 用 `unicode-range`；可变字体不提供按子集拆分的 CSS；许可以各包 README 为准 | **改造**：只作 woff2 与许可证的来源（见 NOTICE.md），不用其 CSS |
| D6 | [SIL OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) + [FAQ](https://openfontlicense.org/ofl-faq/) | 正文 + FAQ（截断，读到 1–5 节） | Modified Version 包括“changing formats”；FAQ 2.6：子集化“is considered modification”；有 RFN（Reserved Font Name）时修改版不得沿用该名；`@font-face` 投放属于分发；嵌入文档允许“in full or a subset”。**本地**：Outfit 与 JetBrains Mono 的 LICENSE 首行均未声明 RFN（`grep -c "with Reserved Font Name"` 为 0） | **采纳**：子集保留 name 表版权与许可信息；导出文件附许可注释；当前两款字体子集化无需改名 |
| D7 | [Google Fonts 日文支持博文](https://developers.googleblog.com/google-fonts-launches-japanese-support/) + 当前 Noto Sans SC CSS | 文档页（2018）+ 实取 CSS | 日文前 3,000 字切成 20 片，“resulting in clients downloading 80% fewer bytes”；Noto Sans SC 400 当前 CSS 含 101 个 `@font-face` 切片 | **不采纳**切片方案：导出要内联所有切片，切片的收益在单文件里不存在。改为每页子集 |
| D8 | [CodePlayer/webfont-noto](https://github.com/CodePlayer/webfont-noto)（社区） | README | Noto Sans CJK SC 原始 15.72 MB；4,306 字精简版 woff2 为 0.72 MB | 仅作量级参考 |

### E. 渐进增强与运行时

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| E1 | [GitHub Catalyst](https://github.com/github/catalyst) ★1,437 | README + 指南页 | `data-action="click:hello-world#greetSomeone"`、`data-target="hello-world.output"`；基于 Custom Elements；需要 TypeScript 装饰器；类名被压缩器改写会导致失效 | **改造**：借用 `模块.部件` 的 target 语法；**不采纳**库（需构建，每个组件一个自定义元素） |
| E2 | [Stimulus](https://github.com/hotwired/stimulus) ★13,102 | README + handbook/reference；3.2.2 | `data-controller`；`click->gallery#next`；`data-<id>-target`；Values API；靠 MutationObserver 驱动 connect/disconnect；调用应用代码处包 try…catch；渐进增强章节先用 CSS 隐藏仅 JS 可用的按钮，再在 `connect()` 中揭示 | **改造**：采纳其属性约定、生命周期与“仅 JS 控件后揭示”模式；**不采纳**库（文档以 npm/ESM 为主） |
| E3 | [GOV.UK Frontend](https://github.com/alphagov/govuk-frontend) ★1,484 | README + 设计系统站点文档（v6.x）；`src/govuk/README.md` 404，改读目录页 | “GOV.UK Frontend JavaScript must be run with `<script type="module">`”；内联脚本按 `'noModule' in HTMLScriptElement.prototype` 给 body 加 `govuk-frontend-supported`；`initAll({scope, onError})`、`createAll()`、`data-module`；基类防重复初始化；配置优先级为默认值 < JS 配置 < data 属性（“highest precedence”）；单个组件出错不影响后续组件；Sass 层：core 约 10%、objects 约 5%、components 约 70%、utilities 约 1%、overrides 约 15% | **改造**：采纳初始化 API、幂等、错误隔离、配置优先级与分层顺序；**不采纳** module 强制与 Sass |
| E4 | [Alpine.js](https://github.com/alpinejs/alpine) ★32,036 | README + `evaluator.js` 源码 + CSP/cloak 文档 | 用 `new Function(… "with (scope) {…}")` 求值属性表达式，CSP 文档称“still violate "unsafe-eval"”；CSP 构建需限制语法；`x-cloak` 在 Alpine 加载前隐藏元素；文档默认 CDN | **不采纳**：行为写成标记里的字符串、需 eval、JS 失败时内容被 `x-cloak` 隐藏，违反“JS 可选” |
| E5 | MDN：Popover、dialog、closedBy、details name、Invoker Commands | 文档页 | 状态见 B14、B15；`showModal()` 自带 `aria-modal` 与 inert；对话框动画需 `@starting-style` 与 `transition-behavior: allow-discrete` | 结论见 B14、B15 |

### F. 测试与质量

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| F1 | [Playwright 视觉比较](https://playwright.dev/docs/test-snapshots) ★100,805 | 文档页（class-page 截断，未读到 `page.screenshot` 全部选项） | “Browser rendering can vary based on the host OS, version, settings, hardware…”；快照名带浏览器与平台，如 `…-chromium-darwin.png`；`toHaveScreenshot` 仅在 test runner 内可用，默认 `animations: "disabled"`、`caret: "hide"`、`threshold` 0.2；`emulateMedia({colorScheme, reducedMotion, forcedColors, contrast})` | **采纳**：基线只在固定环境生成，按平台分目录；现有测试用 library 而非 test runner，需自带像素比较或迁到 runner |
| F2 | [axe-core](https://github.com/dequelabs/axe-core) ★7,870 + [@axe-core/playwright](https://github.com/dequelabs/axe-core-npm) | README + API.md + color-contrast 规则源码 | “find on average 57% of WCAG issues automatically”；结果分 passes/violations/incomplete/inapplicable；标签含 `wcag2a wcag2aa wcag21aa wcag22aa best-practice`；对比度落入 incomplete 的原因有 `bgImage`、`bgGradient`、`fgAlpha`、`pseudoContent` 等；“Axe does not test hidden regions” | **采纳**：标签补 `wcag21aa`/`wcag22aa`；打开对话框后再扫一次；导出 incomplete 供人工复核 |
| F3 | [Lighthouse CI](https://github.com/GoogleChrome/lighthouse-ci) ★7,163 | README + getting-started + configuration（关键词检索） | `lhci autorun`；`staticDistDir` 会代起静态服务器；`budgetsFile` 不能与其他 assert 选项同用；上传目标有 `temporary-public-storage`（公开）、`filesystem`；file:// 支持未确认 | **改造**：仅作可选本地性能检查，用 `filesystem` 上传；**禁止**公开存储 |
| F4 | [lychee](https://github.com/lycheeverse/lychee) ★4,155 / [linkinator](https://github.com/JustinBeckwith/linkinator) ★1,291 | README | lychee `--offline`、`--include-fragments`，且承认 JS 生成的锚点可能漏检；linkinator 会起静态服务器，README 未见离线开关 | lychee **改造**为可选复核；现有 Python 检查仍作门禁（无二进制依赖）；linkinator **不采纳** |
| F5 | [stylelint](https://github.com/stylelint/stylelint) ★11,558 + 两个插件（★76、★145） | 各规则 README + CHANGELOG（18.1.0，2026-11-20） | 核心规则 `no-unknown-custom-properties`（15.4.0 起），`referenceFiles` 在 18.0.0 转为稳定；`color-no-hex`、`color-named`、`function-disallowed-list`、`media-feature-name-value-allowed-list`、`declaration-property-custom-property-allowed-list`（18.0.0）；`reportDisables` | **改造**：作为可选开发 lint，与 Python 规则一一对应；有核心规则后插件**不采纳** |
| F6 | [html-validate](https://github.com/html-validate/html-validate) ★19（GitLab 镜像）/ [Nu Html Checker](https://validator.github.io/validator/) | README / 文档页 | html-validate 是“Offline HTML5 validator”；vnu 需 Java 17+，或使用自带运行时的构建 | html-validate **采纳**为可选开发检查；vnu **改造**为第二意见 |

### G. 官方 Agent Skills 资料（直读原文）

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| G1 | [anthropics/skills](https://github.com/anthropics/skills) ★198,910 | README + git tree API（544 项，未截断） | “Skills are folders of instructions, scripts, and resources that Claude loads dynamically”；规范已迁至 agentskills.io；frontend-design 仅含 SKILL.md 与 LICENSE；skill-creator 含 `agents/`、`scripts/`、`references/`、`eval-viewer/`；theme-factory 每个主题一个约 500 B 的 md；canvas-design 附 81 个字体与 OFL 文件 | 结构参考，见下列各项 |
| G2 | [frontend-design SKILL.md](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) | 源码全文（9,390 B） | “Work in two passes”：先写紧凑 token 计划（4–6 个具名 hex、字体角色、布局、原则）并对照 brief 复审，再写代码；“the brief's own words always win”；“Build to a quality floor without announcing it: responsive down to mobile, visible keyboard focus, reduced motion respected”；鼓励截图自评 | **改造**：把“计划 → 对照 brief → 构建 → 截图自评”与“默认样式清单”写进 art-direction 文档；品牌 brief 优先于其通用偏好 |
| G3 | [canvas-design](https://github.com/anthropics/skills/blob/main/skills/canvas-design/SKILL.md) | 源码全文 | 先产出设计哲学 md，再产出作品；字体与各自 OFL 文本成对打包 | **改造**：沿用“字体文件与许可证成对放置”；**不采纳**其反复强调式修辞 |
| G4 | [theme-factory](https://github.com/anthropics/skills/blob/main/skills/theme-factory/SKILL.md) + `themes/ocean-depths.md` | 源码全文 | 10 个预设主题，各为一个小 md（4 个 hex 色、标题/正文字体、适用场景）；要求用户先选择；可即时生成新主题 | **不采纳**多预设（单一品牌）；**改造**：将来若有子品牌，每个变体一个只覆盖语义 token 的小文件 |
| G5 | [web-artifacts-builder](https://github.com/anthropics/skills/blob/main/skills/web-artifacts-builder/SKILL.md) + `scripts/bundle-artifact.sh` | 源码全文 | React 18 + TS + Vite + Parcel + Tailwind + shadcn/ui；打包脚本运行时 `pnpm add -D parcel … html-inline` 再内联；“avoid excessive centered layouts, purple gradients, uniform rounded corners, and Inter font” | **不采纳**技术栈（运行时联网安装、框架化）；**改造**：把“打包为单文件”做成显式脚本步骤并打印体积。紫色约束与本品牌冲突，以品牌 brief 为准 |
| G6 | [webapp-testing](https://github.com/anthropics/skills/blob/main/skills/webapp-testing/SKILL.md) | 源码全文 | “Always run scripts with `--help` first”；“DO NOT read the source until you try running the script first”；按静态/动态分的决策树；示例含 file:// 静态页 | **采纳**：脚本当黑盒用，先看 `--help` |
| G7 | [skill-creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md) | 源码全文 | 三级加载：元数据约 100 词，SKILL.md 理想 <500 行，资源不限；>300 行的参考文件加目录；描述要略“pushy”以防触发不足；带与不带 skill 对照评测；描述优化用 20 条查询、60/40 划分 | **采纳**：评测与描述优化流程用于发布前 |
| G8 | [Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) | 文档页 | Level 1 约 100 tokens/skill；Level 2 “Under 5k tokens”；Level 3 在读取前不占 token；脚本只有输出进入上下文；Claude Code 路径为 `~/.claude/skills/` 与 `.claude/skills/` | **采纳** |
| G9 | [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | 部分（48,893/约 51,320 字节，末尾 Next steps 未读） | “The context window is a public good”；按任务脆弱度设定自由度；name ≤64 字符，不得含 anthropic/claude；description ≤1024 字符、第三人称、同时写做什么与何时用；“Keep references one level deep from SKILL.md”；>100 行的参考文件加目录；清单式工作流；校验反馈循环；避免时效性语句；术语一致；给默认值而非菜单；脚本自行处理错误，不留“voodoo constants”；先写评测；Haiku/Sonnet/Opus 都要测 | **采纳**为 5.9 的主规则 |
| G10 | [Engineering 博文](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)（301 跳转到 /research/…，2025-10-16） | 文档页 | “If certain contexts are mutually exclusive or rarely used together, keeping the paths separate will reduce the token usage.”；要写明代码是要执行还是当文档读；第三方 skill 需审计；2025-12-18 更新为开放标准 | **采纳** |
| G11 | [agentskills.io specification](https://agentskills.io/specification)（anthropics/skills 的 `spec/` 已指向此处） | 文档页 | name：1–64 字符，与父目录同名，不得有连续连字符；description ≤1024；`compatibility` ≤500；`metadata` 为字符串到字符串的映射；`allowed-tools` 为实验字段；正文建议 <5000 tokens、<500 行；“Keep file references one level deep”；`skills-ref validate` | **采纳**：作为 lint T11 的依据 |
| G12 | [agentskills.io best practices](https://agentskills.io/skill-creation/best-practices) | 文档页 | “Add what the agent lacks, omit what it knows”；gotchas 要放在 SKILL.md（agent 未必认得出触发点）；路由写成“Read references/api-errors.md if …”式条件；“Provide defaults, not menus”；重程序轻声明；校验循环；plan-validate-execute；重复写的逻辑打包为脚本 | **采纳** |

### H. 社区 Skill 仓库（直读原文；均经 API 确认存在）

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| H1 | [obra/superpowers](https://github.com/obra/superpowers) ★324,021，MIT | `skills/writing-skills/SKILL.md` + `references/discovery.md` | 描述只写触发条件，以“Use when…”开头；“It never summarizes the skill's workflow, because an agent that reads a workflow summary follows it instead of reading the skill.”；“Mechanical constraints (if it's enforceable with regex/validation, automate it—save documentation for judgment calls)”；超过 100 行的重参考拆成单独文件；脚本要经解释器调用（`bash scripts/x.sh`），不能裸路径；常载 skill 有字数预算（<150/<200/<500 词）；`@` 链接会强制加载；用 TDD 方式写 skill | **改造**：描述只用一句话说能力，其余写触发情境，不写流程（与 Anthropic“what + when”折中）；采纳机械约束脚本化与解释器调用 |
| H2 | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) ★34,731 | README + `web-design-guidelines/SKILL.md` + `react-best-practices/SKILL.md` | web-design-guidelines 把规则快照固定到上游 commit，并记录 SHA-256，写明“Do not fetch rules from the network.”；输出为简洁的 `file:line`；react-best-practices 有 8 类优先级表、规则前缀（`async-`、`bundle-`…）、每条规则一个 `rules/*.md`，另有编译版 `AGENTS.md`；仓库为每个 skill 发不可变 release 与发现索引 | **采纳**：vendored 资源固定版本 + 哈希 + 离线；lint 规则带前缀 ID 与优先级；**改造**：合并文档只作生成物 |
| H3 | [openai/skills](https://github.com/openai/skills) ★28,907 | README + tree + `.system/skill-creator/SKILL.md` + `references/openai_yaml.md` | README 标明仓库已弃用，转向 openai/plugins；`agents/openai.yaml` 是给 harness 读的 UI 元数据，`short_description` 25–64 字符，`default_prompt` 须写出 `$skill-name`；skill-creator 写明不要在 skill 中放 README.md/CHANGELOG.md；信息只放 SKILL.md 或 references 之一，不要两处都写；>10k 词的文件给 grep 模式；正文里的“When to Use”段落无用；“Do not include any other fields in YAML frontmatter” | **改造**：保留现有 `agents/openai.yaml`；README/CHANGELOG 作为人类维护文档保留，但 SKILL.md 不路由、打包时排除。frontmatter 字段以 agentskills 规范为准（与 Codex 要求的冲突待验证） |
| H4 | [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) ★80,061 | README | 列表收录 1000+ 项；其模板在正文放“When to Use This Skill”；复述约 100 tokens / <5,000 tokens 的加载量级 | **不采纳**其模板（与 G9/H3 冲突）；仅作发现入口 |
| H5 | [lackeyjb/playwright-skill](https://github.com/lackeyjb/playwright-skill) ★3,313，MIT | `skills/playwright-skill/SKILL.md`（v5.0.0） | frontmatter 用了 `compatibility` 与 `allowed-tools`；先解析 `SKILL_DIR` 再执行；脚本写入系统临时目录；定位器按 `getByRole` 优先；“Do not claim success without checking the resulting page.” | **采纳**：`compatibility` 字段与“先定位 skill 目录”；**改造**：临时产物写项目 `tmp/<task>/`（见 AGENTS.md） |

### I. 单文件导出与离线（摘录 + 本地审计）

| # | 来源 | 访问 | 核验到的事实 | 结论与理由 |
|---|---|---|---|---|
| I1 | [SingleFile](https://github.com/gildas-lormeau/SingleFile) ★22,982，AGPL-3.0 | README + known-issues | 浏览器扩展 + CLI；HTML 与样式压缩，删除未用的 HTML/CSS；二进制资源 base64；Firefox 下本地页面的外部资源“will not be embedded” | **不采纳**依赖：AGPL，且它归档的是已渲染的 DOM；**改造**：借鉴裁剪未用 CSS |
| I2 | [monolith](https://github.com/Y2Z/monolith) ★15,617，0BSD | README | “embeds all assets as data URLs”；`-j` 去 JS，`-f` 去字体；“doesn't feature a JavaScript engine” | **改造**：作可选外部交叉检查 |
| I3 | MDN [data: URL](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Schemes/data) / [Base64](https://developer.mozilla.org/en-US/docs/Glossary/Base64) | 文档页 | 见 B18 | **采纳**：体积 = 文本 + 二进制 × 4/3 |
| I4 | 本仓库 `exports/comprehensive-demo.html` | 本地审计 | 共 151,480 B；base64 woff2 占 71,280 字符（47.1%）；全部 `<style>` 100,635 B（字体 data URI 在 CSS 内）；`<script>` 26,691 B | 字体是导出体积的主要来源，见 5.10 |

---

## 3. 本地浏览器实测

环境见第 1 节。所有页面经 `file://` 打开，3.5 的 HTTP 组除外。

### 3.1 file:// 行为

| 项目 | 结果 |
|---|---|
| classic `<script defer src>` | 执行；`document.readyState` 为 `interactive`；`document.currentScript.src` 可用 |
| 外链 `<script type="module" src>` | **失败**：控制台报 “Access to script … from origin 'null' has been blocked by CORS policy” |
| 内联 `<script type="module">`（无 import） | 执行 |
| `import('./x.js')` | **失败**：“Failed to fetch dynamically imported module” |
| `fetch('data.json')` | **失败**：“URL scheme "file" is not supported.” |
| 同步 XHR | **失败**（NetworkError） |
| `new Worker('js/worker.js')` | **失败**（SecurityError，“cannot be accessed from origin 'null'”） |
| Blob URL Worker | 成功 |
| 内联 `<script type="application/json">` + `JSON.parse` | 成功 |
| 相对路径 `@font-face`（woff2） | `document.fonts` 状态为 `loaded` |
| `@layer tokens, base, components;` + 三个 `@import … layer()`（导入顺序与层序不同） | 按声明的层序生效：components 胜出 |
| 对外链样式表读 `cssRules` | **SecurityError** |
| `localStorage` | 可写；在另一目录的 file:// 页面读到同一值（`location.origin` 都是 `"file://"`） |
| `isSecureContext` | `true` |
| `@view-transition { navigation: auto }` 两页跳转 | `pagereveal` 事件带 `viewTransition`（仅 headless 159 的观察） |
| 内联 `<script defer>` | `defer` 被忽略，在 body 之前执行；内联 module 则延后执行 |
| 两个 defer 外链脚本 + `DOMContentLoaded` | 顺序：core → module → DOMContentLoaded；注册在事件触发时已全部完成 |
| 层与 `!important` | 早层 `!important` 胜过晚层 `!important`；普通声明是晚层胜出；无层的普通声明输给有层的 `!important` |

### 3.2 CSS/HTML 能力探测（`CSS.supports` 与原型检测，节选）

**支持**：
- 颜色：`oklch()`、`color-mix()`、相对颜色、`light-dark()`、`contrast-color()`
- 规则与选择器：`@property`、`@layer`、`@scope`、`@container`（含 `cqi`）、`@starting-style`、nesting、`:has()`
- 排版：`text-wrap: balance/pretty`、`text-autospace`、`text-spacing-trim`、`text-box`、`font-size-adjust`
- 其他 CSS：`interpolate-size`、`::details-content`、`:open`、`anchor-name`、`animation-timeline: view()`、typed `attr()`、`if()`、`@function`、`display: block math`
- HTML/JS：Popover、`dialog.requestClose`、`closedBy`、`details.name`、Invoker（`commandForElement`）、`interestForElement`
- 字体：`FontFace.display/sizeAdjust/ascentOverride`
- 媒体查询：`(scripting: enabled)`、range 语法

**不支持**：`hanging-punctuation: first`。

注意：这些只是 Chromium 159 的结果，不能推广到 Safari/Firefox，跨浏览器状态以 B 表为准。

### 3.3 主题切换（`color-scheme` + `light-dark()`）

测试 CSS：`:root{color-scheme: light dark; --surface: light-dark(#fff, #111)}`，`[data-theme=light|dark]` 只改 `color-scheme`；另设一个 `@property --reg-surface {syntax:'<color>'}` 作对照。

| 条件 | 根表面 | 嵌套 `<section data-theme="dark">` 内（未注册 token） | 同一嵌套内（已注册 `<color>` token） |
|---|---|---|---|
| 系统浅色，无属性 | #fff | #111 | **#fff（错误）** |
| 系统深色，无属性 | #111 | #111 | #111 |
| 系统深色，`data-theme=light` | #fff | #111 | **#fff（错误）** |
| 系统浅色，`data-theme=dark` | #111 | #111 | #111 |

结论：
- `[data-theme]` 能覆盖系统偏好，且可在局部区块嵌套。
- 用 `@property` 注册的颜色 token 在声明元素（`:root`）上就被解析，嵌套主题因此失效。

### 3.4 MathML Core

| 检查 | 结果 |
|---|---|
| `<math display="block"><mfrac>` | `display: block math`，高 43.7px，按分式排版 |
| `<mfenced><mi>x</mi></mfenced>` 对比 `<mrow><mo>(</mo><mi>x</mi><mo>)</mo></mrow>` | 13.7×11 对 55.7×24：**mfenced 不画括号** |
| `<menclose notation="box">` 对比普通 `<mrow>` | 尺寸完全相同：**不画边框** |
| `<annotation encoding="application/x-tex">` | 0×0，不渲染（适合保存 TeX 原文） |
| `font-family: math` 实际字体（CDP `getPlatformFontsForNode`） | Latin Modern Math（测试环境经 fontconfig 安装）。用户机器上的结果取决于系统安装的 MATH 字体 |
| 中英混排 `'Outfit', system-ui, 'PingFang SC', 'Microsoft YaHei', sans-serif`（未加载 Outfit） | 拉丁字形落到 DejaVu Sans，中文落到 Noto Sans CJK SC，逐字回退 |

### 3.5 `@import` 的请求瀑布

本地 HTTP 服务器对每个 CSS 加 150 ms 延迟，每组 5 次取 FCP 中位数：

| 变体 | 请求时序（样本） | FCP 中位数 |
|---|---|---|
| 3 个 `<link>` | 三者都在 6 ms 发起 | **180 ms** |
| 入口 `<link>` + 平铺 3 个 `@import … layer()` | 入口先到，子文件在 169 ms 才发起 | **340 ms** |
| 三层链式 `@import` | 6 → 170 → 332 ms 依次发起 | **500 ms** |
| 内联 `<style>`（导出形态） | 无请求 | **36 ms** |

同样四个变体经 file:// 打开（7 次中位数）：24–32 ms，差异落在噪声内。

结论：
- file:// 与导出单文件下，@import 无可测成本。
- 一旦托管到 HTTP，每多一层导入就多一个往返。

### 3.6 中文字体子集测量（fontTools 4.65.0，Noto Sans CJK SC Regular，取自 19,484,784 B 的 TTC）

字符集：本仓库全部示例中的 717 个不重复 CJK/全角字符 + 可打印 ASCII。

| 子集参数 | 字形数 | 大小 |
|---|---|---|
| 默认，OTF | — | 303,456 B |
| 默认，WOFF（zlib） | — | 257,784 B |
| `--no-hinting --desubroutinize`，WOFF | — | 210,612 B |
| 同上 + `--layout-features=locl,halt,chws,vhal,vert,kern` | 1,398 | 209,960 B |
| 同上 + `--layout-features=halt,chws,kern`（横排） | 813 | **124,572 B** |
| 标题级 27 字，`locl,halt,chws` | — | **7,884 B** |

WOFF2 未能产出：缺 brotli，印证 D1。

`locl`/`vert` 的字形闭包会把字形数从 813 推到 1,398。横排页面去掉它们，体积几乎减半；保留 `halt`/`chws` 是为了让 `text-spacing-trim` 有字体特性可用。

### 3.7 导出体积构成

现有导出 151,480 B，其中 Outfit（32,292 B）与 JetBrains Mono（21,168 B）两款 woff2 base64 后合计 71,280 字符，占 47.1%。

---

## 4. 早期原型的工程问题（重建依据）

以下是重建前对早期原型的只读检查，记录的是当时的问题；当前实现见第 5 节的建议与仓库本身。

**Token 与 CSS**
- `design-system/tokens.css`：单个 `:root`，约 70 个变量，没有分层，也没有暗色。
- 命名：`--page`、`--ink`、`--accent` 一类短名，没有类别前缀，lint 难以按类别约束。
- `assets/css/system.css`：14,348 B，主体压在单行里。diff 与按规则 lint 都难做。
- `system.css` 经 `@import` 引入 tokens、motion-tokens、labs，深度 1，未用 `layer()`。所有页面都加载 13,004 B 的 `labs.css`。
- 断点有三套：`system.css` 用 `max-width:1000px`、`700px`，`labs.css` 用 `767px`。
- 原始颜色只在打印样式中出现：`#777`、`background:white;color:black`。
- 唯一未在 token 文件定义的变量是 `--scroll-progress`：由 runtime.js 写入，使用处带回退 `var(--scroll-progress,0)`。属于合法的运行时属性，但应登记。

**JS 运行时**
- `assets/js/runtime.js` 共 22,855 B，是一个 IIFE，约 45 种 `data-*` 钩子。
- 加载即遍历初始化，没有注册表、幂等标记或逐实例错误隔离。
- 实验室专用行为（spring-drag、panzoom、model、swipe）与通用阅读增强混在一起，每页都要付全量成本。

**脚本**
- `scripts/export.py`：
  - 只识别 `@import '…';` 形式，**不识别** `@import url("…") layer(x);`。
  - 把所有无属性的 `<script>`（含内联）移到 body 末尾。外链 defer 脚本这样做正确（3.1 实测内联 defer 无效），但会误移首屏前必须执行的主题引导脚本。
- `scripts/check.py`：检查链接、锚点、重复 ID，以及两个 token 文件内的重复定义。没有原色、var 解析、断点、file:// 安全、SKILL 结构这几项规则。

**测试**
- `tests/browser.mjs` 经本地 HTTP 服务器打开 9 个页面（4 个宽度），只有导出单文件走 file:// 离线测试。
- axe 只用 `wcag2a`/`wcag2aa`。
- 没有配色方案和 forced-colors 维度（目前也没有暗色）。

**Skill 包装**
- `SKILL.md` 54 行，描述 101 个中文字符，没有英文触发词。
- 路由表多行指向同一个 `layouts/index.md` / `patterns/index.md`，没有锚点。
- 各索引文件 ≤101 行，粒度尚可。
- `agents/openai.yaml` 已有 `display_name`/`short_description`。

---

## 5. 综合建议

### 5.1 推荐仓库布局

原则：
- `assets/` 放“用于输出的文件”，与 agentskills 规范对 assets 的定义一致。
- 文档按任务拆分，供路由直达。
- 研究记录与人类文档不进路由。

```text
html-style/
├── SKILL.md                  # ≤150 行：硬规则、gotchas、路由表、工作流清单、验证命令
├── agents/openai.yaml        # UI 元数据（harness 读取，非 agent 指令）
├── README.md  CHANGELOG.md  DELIVERY.md  NOTICE.md  LICENSE  AGENTS.md
│                             # 人类维护者文档：SKILL.md 不路由，打包 skill 时可排除
├── design-system/
│   ├── tokens.css            # 唯一视觉 token 源（primitive → semantic，含主题）
│   ├── tokens.md             # token 目录：每个语义 token 一句用法（可由 tokens.css 注释生成）
│   └── philosophy.md typography.md color.md layout.md surfaces.md art-direction.md evolution.md
├── motion-system/            # motion-tokens.css（唯一时间 token 源）+ index.md
├── interaction-system/  components/  patterns/  layouts/   # 路由目标；超过约 100 行时按任务拆文件
├── assets/
│   ├── css/
│   │   ├── html-style.css    # 唯一入口：@layer 顺序声明 + 一层平铺 @import
│   │   ├── reset.css base.css fonts.css layout.css utilities.css
│   │   ├── components/<name>.css   # 一个组件一个文件，组件 token 只在本作用域声明
│   │   ├── patterns/<name>.css
│   │   └── labs.css          # 仅实验室页面单独 <link>
│   ├── js/
│   │   ├── html-style.js     # core：registry、initAll、token()、motion、announce
│   │   └── modules/<name>.js # 可选模块：每页按需 <script defer>
│   ├── vendor/<lib>@<ver>/   # 仅当确有需要：本地文件 + LICENSE；SHA-256 记录在 manifest
│   ├── fonts/                # woff2 与 LICENSE 成对
│   ├── media/                # 原创 SVG（生成物带 generated 注释）
│   └── templates/            # 复制即用的页面骨架（不读入上下文）
├── examples/                 # 真实作品与实验室；需要类似构图时用 grep 定位片段
├── exports/                  # 导出的单文件
├── scripts/                  # check.py（lint 总入口）export.py build_examples.py
│                             # 可选开发脚本：tex2mathml.mjs、highlight.mjs、subset_fonts.py
├── tests/                    # run.mjs、audit.mjs、单元测试与 results.md
└── references/               # 研究与决策记录（本文件在此）；常规任务不读
```

与早期原型的对应：单文件样式表拆成入口 + 分层文件；单文件运行时拆成核心 + 可选模块；领域专用的计算留在示例页自己的脚本里。

### 5.2 Token 文件结构

**分层。**

| 层 | 在哪里声明 | 谁可以引用 | 命名 |
|---|---|---|---|
| primitive（私有） | 只在 `tokens.css` 的 primitive 段 | 只有 `tokens.css` 自己 | `--palette-<色族>-<1…12>`（Radix 12 级用途）、`--step-<n>`（Utopia 字号）、`--space-<3xs…3xl>`、`--space-<a>-<b>` |
| semantic（公共 API） | 只在 `tokens.css` 的 semantic 段 | 所有 CSS、页面、JS（`HtmlStyle.token()`） | `--{类别}-{角色}[-{变体}][-{状态}]`：`--color-page`、`--color-surface-raised`、`--color-text-muted`、`--color-accent-hover`、`--color-data-1`、`--color-code-keyword`、`--text-body`、`--leading-body`、`--space-flow`、`--radius-panel`、`--shadow-raised`、`--z-overlay` |
| component（局部） | 组件自己的选择器内，如 `.callout { --callout-border: var(--color-accent); }` | 仅该组件 | `--<组件>-<属性>`；只能引用 semantic 层 |

类别固定为：color、font、text、leading、tracking、space、size、radius、shadow、z；时间与缓动的 duration、ease 在 motion-tokens.css。

命名要点：
- 全用完整词。不含 `.`、`{`、`}`，便于将来生成 DTCG。
- 语义名表达用途而非外观：不写 `--purple-button`，也不写 Radix 反对的 “CardBg” 式命名。
- 改名时旧名保留一个次版本作为别名，lint 对其报 deprecation 警告，然后删除。这借鉴 Primer 的 `removed.json` 做法（落地规则见 [evolution.md](../../skills/html-style/references/design/evolution.md) §5）。

**骨架。** 浅色值取自现有 tokens.css；暗色阶尚未设计，下面只示意结构，不是新品牌值。

```css
/* design-system/tokens.css —— 唯一可编辑的视觉 token 源；分区标记供 scripts/check.py 识别 */
@layer tokens {
  /* @tier primitive —— 私有，只允许本文件引用 */
  :root {
    --palette-plum-1: #faf1f9;    /* 现 --page；12 级用途按 Radix 复核后补全 */
    --palette-plum-9: #715483;    /* 现 --accent：实色背景级 */
    --palette-plum-12: #452b57;   /* 现 --accent-deep：高对比文字级 */
    --palette-neutral-11: #645d66;/* 现 --muted */
    --palette-neutral-12: #363039;/* 现 --ink */
    /* --palette-plum-dark-1…12：由色阶脚本生成并通过对比度检查后填入 */
    --step-0: clamp(1.0625rem, 1.03rem + 0.15vw, 1.125rem); /* 示意：Utopia 参数写在 tokens.md */
  }
  /* @tier semantic —— 公共 API */
  :root {
    color-scheme: light dark;
    --color-page:       light-dark(var(--palette-plum-1),     var(--palette-plum-dark-1));
    --color-text:       light-dark(var(--palette-neutral-12), var(--palette-plum-dark-12));
    --color-text-muted: light-dark(var(--palette-neutral-11), var(--palette-plum-dark-11));
    --color-accent:     light-dark(var(--palette-plum-9),     var(--palette-plum-dark-9));
    --text-body: var(--step-0);
  }
  /* @tier theme —— 只切换 color-scheme，不重复任何颜色值 */
  :root[data-theme="light"], [data-theme="light"] { color-scheme: light; }
  :root[data-theme="dark"],  [data-theme="dark"]  { color-scheme: dark; }
  @media print { :root { color-scheme: light; } }
}
```

**主题切换机制。** 自动 / 浅色 / 深色三态，取 Pico/Primer 的语义。

1. 默认：`:root { color-scheme: light dark }`，跟随 `prefers-color-scheme`。
2. `<head>` 内放 `<meta name="color-scheme" content="light dark">`，让 UA 画布与滚动条在 CSS 加载前就正确。
3. 用户选择持久化：一段带属性的内联引导脚本，在首绘前设置 `data-theme`。
   - `localStorage` 在全部 file:// 页面间共享（3.1 实测），这正好让离线合集内的选择一致；但键名必须加前缀，避免与本机其他 file:// 页面冲突。

   ```html
   <script data-hs-boot>try{var t=localStorage.getItem('html-style:theme');if(t==='light'||t==='dark')document.documentElement.dataset.theme=t}catch(e){}</script>
   ```

4. 局部暗色舞台（如 creative 页面的深紫区块）直接写 `data-theme="dark"`。3.3 实测嵌套有效，前提是颜色 token 未被 `@property` 注册。
5. `light-dark()` 只接受颜色。非颜色的主题差异（插图、阴影强度）用 `[data-theme]`，或在 `color-scheme` 对应的组件层处理。
6. 回退：自定义属性在解析时不校验，所以“先写 `--x:#fff` 再写 `--x:light-dark(…)`”的双写回退无效，旧浏览器会在使用处得到无效值。这是规范行为推导，未在不支持的浏览器上实测。
   - 处理办法：明确把浏览器下限定为 Baseline 2024（`light-dark()` 2024-05）。
   - 若确需兼容，由脚本从 semantic 段**生成** `@supports not (color: light-dark(#000,#fff))` 浅色块，不手写。
7. 对比度：axe 只检查已渲染节点。另设“颜色对”清单（文字 / 页面、muted / surface-soft、accent 上的 on-accent 文字…），浏览器测试在两种 `color-scheme` 下取计算值，算 WCAG 对比度。

**`@property` 的用法边界。** 只用于需要插值或类型安全的运行时属性，例如 `@property --scroll-progress { syntax: '<number>'; inherits: false; initial-value: 0; }`。这样 lint 能“看见”它，也能做过渡。主题颜色一律不注册。

### 5.3 CSS 分层与导入策略

**层序。** 取 GOV.UK 的 core → objects → components → utilities → overrides，映射如下：

```css
/* assets/css/html-style.css —— 唯一入口；只允许这一层 @import，被导入文件不得再 @import */
@layer tokens, reset, vendor, base, layout, components, patterns, page, utilities;
@import url("../../design-system/tokens.css");          /* 文件内部自包 @layer tokens { } */
@import url("../../motion-system/motion-tokens.css");   /* 同上 */
@import url("reset.css");  @import url("fonts.css");  @import url("base.css");
@import url("layout.css"); /* Stack / Sidebar / Switcher / Center：Every Layout 机制的自写版 */
@import url("components/callout.css");  @import url("components/code.css");  /* …按组件 */
@import url("patterns/evidence.css");   @import url("utilities.css");
/* 第三方 CSS（若有，例如构建期 KaTeX 兜底）：@import url("../vendor/katex@x.y.z/katex.css") layer(vendor); */
```

决策与理由：

1. **自有文件自带层**：每个文件内容只包在一个与其目录同名的 `@layer` 里。文件因此自我描述，实验室页面单独 `<link>` 时层归属不变，导出也不必改写层。只有改不了源码的第三方 CSS 才在导入处用 `layer(vendor)`。
2. **只允许一层平铺**：file:// 与导出下 @import 没有可测成本；HTTP 下链式导入每层多一个往返（3.5：180 / 340 / 500 ms）。如果将来托管到 HTTP，用 `export.py --bundle-css` 生成合并的 CSS 文件，或改写成多个 `<link>`，源结构不变。
3. **层的语义**：
   - `reset` 与 `base` 里放带 `!important` 的无障碍守卫（`prefers-reduced-motion`、`forced-colors`）。按 3.1 实测，早层的 `!important` 会压过页面层的 `!important`。
   - 页面局部 CSS 必须写在 `@layer page { … }`。
   - `utilities` 放最后，保证工具类生效。
   - 共享 CSS 禁止出现无层规则（lint T8）：无层样式会压过一切层。
4. **组件响应**：组件内部用容器查询（`container-type: inline-size` + `@container`，Widely 2023-02）。媒体查询只管页面骨架。
5. **代码可读性**：源 CSS 按正常格式书写，不手工压成单行。导出时才可选压缩。单行文件既妨碍 diff 与 lint，也让 agent 难以只读某个组件。
6. **file:// 读取限制**：运行时与测试**不得**通过 `document.styleSheets[…].cssRules` 枚举规则（file:// 下会 SecurityError）。token 用 `getComputedStyle` 读；规则分析在 Node/Python 中静态完成。

### 5.4 JS 运行时组织

**约定。**
- 根节点：`data-hs="tabs"`，可写多个，空格分隔。
- 部件：`data-hs-target="tabs.panel"`，采 Catalyst 语法，属性名固定、便于 grep。
- 选项：`data-tabs-<option>`，采 Stimulus 写法，按模块命名空间区分；配置优先级为默认值 < JS 配置 < data 属性，同 GOV.UK。
- 状态：优先写 ARIA（`aria-selected`、`aria-expanded`），CSS 从 ARIA 取样式；其余用 `data-state`。
- 仅 JS 可用的控件：在 HTML 中带 `hidden`，由模块初始化时揭示，即 Stimulus 渐进增强章节的做法。不隐藏任何正文，不用 `x-cloak` 式手段。

**core 骨架。** classic 脚本，`defer` 加载，不含 import/export/fetch。

```js
/* assets/js/html-style.js */
(function () {
  'use strict';
  var modules = Object.create(null), booted = false;
  function token(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function initAll(options) {
    options = options || {};
    var scope = options.scope || document;
    var onError = options.onError || function (name, root, error) { console.error('[html-style]', name, error); };
    scope.querySelectorAll('[data-hs]').forEach(function (root) {
      var ready = (root.dataset.hsReady || '').split(' ').filter(Boolean);
      root.dataset.hs.split(/\s+/).filter(Boolean).forEach(function (name) {
        if (ready.indexOf(name) > -1) return;                       // 幂等
        if (!modules[name]) { root.dataset.hsMissing = name; return; } // 测试据此报“页面漏载模块”
        try { modules[name](root, { token: token }); ready.push(name); root.dataset.hsReady = ready.join(' '); delete root.dataset.hsMissing; }
        catch (error) { root.dataset.hsError = name; onError(name, root, error); } // 逐实例隔离
      });
    });
  }
  function register(name, init) { modules[name] = init; if (booted) initAll(); }
  window.HtmlStyle = { register: register, initAll: initAll, token: token };
  document.addEventListener('DOMContentLoaded', function () { booted = true; initAll(); });
})();
```

**模块与页面。**

```html
<section data-hs="tabs" data-tabs-initial="0">
  <div role="tablist" data-hs-target="tabs.list" hidden></div>   <!-- 仅 JS 控件 -->
  <section data-hs-target="tabs.panel"><h3>输入</h3>…</section>  <!-- 无 JS 时依次可读 -->
  <section data-hs-target="tabs.panel"><h3>输出</h3>…</section>
</section>
<script defer src="../../assets/js/html-style.js"></script>
<script defer src="../../assets/js/modules/tabs.js"></script>   <!-- 内部调用 HtmlStyle.register('tabs', …) -->
```

为什么这样能工作：
- **初始化时机**：defer 脚本按文档顺序执行，且都在 `DOMContentLoaded` 之前（3.1 实测），所以 core 在该事件中 `initAll` 时，所有模块都已注册。
- **导出单文件**：脚本被内联并移到 body 末尾，仍在 `DOMContentLoaded` 前执行，走同一条路径。
- **异步加载的模块**：若在事件之后加载，`register` 会补跑 `initAll`。

其余规则：
- **常驻与按需**：阅读进度、复制、对话框、motion 暂停这类多数页面都用的功能放 core 或一个 `reading.js`。panzoom、spring-drag、model、swipe 等实验能力各成模块，只在用到的页面加载。
- **体积预算（建议初值）**：core 约 4–8 KB（未压缩），单个模块约 6 KB 以内。超出时拆分，或说明理由。早期原型的单文件运行时为 22,855 B。
- **file:// 安全**：
  - 模块需要数据时，读页面内 `<script type="application/json" id="…">`。
  - 确需后台计算时，只用 Blob URL Worker。
  - 禁止 `fetch()`、`import()`、文件路径 Worker（3.1 全部失败）。
- **模块清单**：维护 `assets/js/modules/manifest.json`，内容为名称 → 文件 → 依赖 → 体积。它只供 lint 与导出使用：lint 据此检查页面用到的 `data-hs` 名称都有对应 `<script>`；导出据此只内联页面真正引用的模块。运行时不读它，file:// 下也读不到。
- **不采纳 Alpine.js 的理由**（E4）：需要 eval；`x-cloak` 在 JS 失败时会让内容消失；行为写成字符串，lint 与测试无从下手。

### 5.5 数学、代码、图表

**数学：MathML Core 为唯一交付格式。**
- 生成：作者手写 MathML，或用构建期脚本 `scripts/tex2mathml.mjs`（开发依赖 Temml，输出提交到仓库）。读者端不运行任何 TeX 引擎。
- TeX 原文放在 `<semantics>` 的 `<annotation encoding="application/x-tex">` 中：实测不渲染，便于以后改写与检索。Temml 的 `annotate` 选项会关闭自动换行，所以长公式要人工控制断行。
- 字体栈：`--font-math: 'STIX Two Math', 'Cambria Math', 'Latin Modern Math', math`。系统字体优先：macOS 13+ 预装 STIX Two Math，Windows 有 Cambria Math（据 MDN 字体页）。
  - 只有公式密集、且需跨平台一致的页面，才在该页的 CSS 里加本地 MATH 字体 woff2。
  - Temml 称 Latin Modern 文件约 380 KB，导出后约 507 KB。MATH 表的子集化需逐式回归后再启用。
  - Latin Modern 等字体的许可需单独核验，本文未核验。
- 禁用 `mfenced`/`menclose`：3.4 实测不渲染。改用 `<mrow><mo>(</mo>…<mo>)</mo></mrow>` 和 CSS 边框。
- 原始 `$…$`、`\(…\)` 不得出现在正文文本中（lint T9）。
- 不采纳：KaTeX、MathJax 运行时（C1、C2）。KaTeX `renderToString` 只作个别式子的构建期兜底，需注明原因，并内联其 CSS 与 woff2。

**代码：默认纯文本。**
- `<pre><code class="language-xx">`，颜色只用 `--color-code-*`。不支持的语言显示为纯文本，不假称语法高亮。
- 需要高亮时：用 Shiki 构建期脚本 `scripts/highlight.mjs`，选 css-variables 主题；在 `components/code.css` 中写 `--shiki-token-keyword: var(--color-code-keyword)` 等映射。lint 允许值只含 `var(--…)` 的内联 style。
- 短示例可以手写 token span，但必须用同一套变量。
- 不在页面运行 Prism 或 highlight.js（C4、C6）。
- 复制按钮：file:// 下 `isSecureContext` 为 true（3.1）。剪贴板写入本身未实测，失败时须显示可选中文本的提示。

**图表：默认手写或生成 SVG。**
- 结构：`<figure>` + `<figcaption>` + 数据表；可把表放进 `<details>`，也可以表格作为主体。
- SVG 设 `role="img"`，并用 `aria-labelledby` 指向标题与说明。
- 交互：自有小模块直接操作同一 SVG。
- 复杂静态图：构建期用 Observable Plot + JSDOM 输出 SVG（开发依赖），生成后手工核对 token 色与字号。
- 密集时间序列（数万点以上）：`assets/vendor/uplot@<ver>/` 本地 IIFE，加 LICENSE、SHA-256、ARIA 名称和数据表。
- 比例尺或布局确实复杂时：按模块 vendor D3 的 UMD 子集。
- 不采纳：Chart.js（C9）、任何运行时 CDN。

### 5.6 字体策略

| 用途 | 策略 | 依据 |
|---|---|---|
| 拉丁展示/正文 | 保留 Outfit 可变字体 latin 子集 woff2（32,292 B），`font-display: swap`；加一个 metric 回退 face：`local('Arial')` 等配 `size-adjust`（Baseline 2023-09），`ascent/descent/line-gap-override` 只作增强（Safari 不支持）；参数在子集化**前**按原字体度量计算 | B17、D3、D4 |
| 代码 | JetBrains Mono 400 latin（21,168 B）+ `ui-monospace, SFMono-Regular, monospace` | 现状 |
| 中文正文 | 默认系统栈：`"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", sans-serif`；`:lang(zh)` 加 `text-autospace: normal`（增强），`text-spacing-trim` 用默认值 | B12、3.4 |
| 品牌中文（可选） | 只给标题做每页子集：27 字实测 7.9 KB（WOFF）。正文子集 717 字约 124.6 KB（WOFF，横排），导出后约 166 KB，只在用户要求跨平台一致时启用；保留 `halt,chws`，横排页去掉 `locl/vert/vhal` | 3.6 |
| 数学 | 见 5.5：系统 MATH 字体优先，公式密集页按需加本地字体 | B16、C3 |
| 许可 | woff2 与 LICENSE 成对存放；子集保留 name 表（不加 `--obfuscate-names`、不删版权与许可条目）；导出 HTML 写注释：字体名、版权、许可名与 URL；Outfit/JetBrains Mono 未声明 RFN，子集无需改名；新字体入库前查 RFN | D6 |
| 不做 | Google Fonts 式 `unicode-range` 切片内联、运行时 CDN 字体、只靠 `hanging-punctuation` 排标点 | D7、B11 |

### 5.7 Lint 规则

门禁是 `python3 scripts/check.py`：只用 Python 标准库，输出 `path:line RULE-ID 说明`，退出码非零即失败。可选的 stylelint ≥18 配置与之一一对应（F5），供有 Node 环境的维护者使用。

| ID | 规则 | 实现要点 | 当前命中 |
|---|---|---|---|
| T1 | 每个全局 token 只定义一次 | 收集 `tokens.css` 与 `motion-tokens.css` 中的名称；在其他任何文件中声明同名属性即报错；`[data-theme]` 块只允许出现在 tokens.css | 0 |
| T2 | tokens.css 之外不得出现原始颜色 | 检查 CSS、HTML `style=` 与 SVG `fill/stroke` 属性中的 hex、rgb/hsl/hwb/lab/lch/oklab/oklch/color()、命名色；允许 `transparent`、`currentColor`、`inherit`，以及参数全为 `var()`/`transparent` 的 `color-mix()`；`assets/media/*.svg` 若带 `generated from tokens` 注释，则改为核对其 hex 与当前 token 值一致 | 早期原型打印块中的 `#777`、`white`、`black` |
| T3 | 无回退的 `var()` 必须可解析 | 来源可以是 token 文件、同文件内的组件局部声明、`@property` 注册，或运行时属性白名单（建议统一用 `@property` 登记）；stylelint 对应 `no-unknown-custom-properties` + `referenceFiles` | `--scroll-progress` 有回退，可通过；建议登记 |
| T4 | 只用语义层 | `--palette-*`、`--step-*` 等 primitive 只能在 tokens.css 中被引用；组件 token（`--<组件>-*`）只能在其组件文件中声明，且不得写在 `:root` | — |
| T5 | 断点取自固定集合 | `@media` 宽度只能是两个值：建议 `45em`、`64em`，用 range 语法 `(width < 45em)`、`(width >= 64em)` 避免 767/768 差一；`var()` 不能用于媒体查询，所以集合写在 lint 配置与 tokens.md；4 个测试宽度 390/768/1280/1440 刚好覆盖三个区间；容器查询阈值写在组件文件内，只允许 em/rem | 700px、767px、1000px 三套 |
| T6 | 相对链接与资源必须存在 | 扩展现有 check.py：覆盖 `href/src/srcset`、CSS `url()`、`@import`、锚点；禁止 `/` 开头的绝对路径；禁止远程运行时资源（`<script src="http…">`、样式表、字体、`@import url(http…)`），外部 `<a href>` 不限 | 0（现有） |
| T7 | file:// 安全 | 页面禁止 `type="module"`；`assets/js` 中禁止 `import(`、`fetch(`、`XMLHttpRequest`、`new Worker('`（Blob 除外）、`.cssRules`；`localStorage` 键须以 `html-style:` 开头 | 待接入 |
| T8 | CSS 结构 | 入口之外的文件不得 `@import`；自有文件顶层只能有一个具名 `@layer` 块，且名称与目录一致；页面 `<style>` 必须写在 `@layer page`；共享 CSS 不得有无层规则 | 现无层 |
| T9 | MathML | 禁用 `<mfenced>`、`<menclose>`；正文文本节点不得含 `$…$` 或 `\(…\)`；`display="block"` 的公式须带 annotation，或位于有标签的 figure 中 | 待接入 |
| T10 | 钩子已注册 | HTML 中出现的每个 `data-hs` 名称，都必须在 manifest 中有模块，且该页面加载了对应 `<script>` | 待迁移 |
| T11 | Skill 结构 | frontmatter：name 等于目录名，description ≤1024 字符且不含 XML 标签；正文 ≤500 行（警告阈值 150）；路由链接全部存在且一层深；>100 行的参考文件须有目录；README/CHANGELOG 不在路由表中 | 现 54 行 |
| T12 | 体积预算 | 每页统计 CSS、JS、字体字节数，导出文件统计总大小与各类占比；超过阈值时警告或失败 | 151,480 B |
| T13 | vendor 完整性 | `assets/vendor/*` 都须有 LICENSE，且 SHA-256 与 manifest 一致；做法同 H2 的固定快照 | — |
| T14 | 生成物新鲜 | 重新运行生成器后无 diff（例如 SVG 与 tokens.md），否则报“先改生成器” | — |

### 5.8 测试矩阵

| 层级 | 检查 | 工具与参数 | 运行时机 | 门禁 |
|---|---|---|---|---|
| 静态 | T1–T14 | `python3 scripts/check.py` | 每次修改 | 失败即停 |
| 结构 | HTML 合法性 | html-validate（可选，离线） | 共享层修改 | 警告 |
| 渲染 | 溢出、资源、页面错误、截图 | Playwright Chromium；1440/1280/768/390 × 全部页面；**两个通道**：HTTP（现有）+ file://（新增；module/fetch/cssRules 问题只在 file:// 暴露） | 共享层修改 | `scrollWidth ≤ innerWidth+1`、无 pageerror、无 404、无 `[data-hs-error]`/`[data-hs-missing]` |
| 主题 | 配色 | 系统 light/dark × `data-theme` 无/light/dark（取 4 个代表组合）+ `forcedColors: 'active'` | 改 token 或组件 | axe 对比度零违规 + 颜色对比度清单通过 |
| 动效 | 减少动态 | `reducedMotion: 'reduce'`（现有） | 动效相关修改 | 无持续动画，内容完整 |
| 无 JS | 渐进增强 | `javaScriptEnabled: false`（现有，扩展到全部页面） | 共享层修改 | 正文、公式、表格、静态图都可见；没有带 `hidden` 的正文 |
| 离线导出 | 单文件 | export → `setOffline(true)` → file://（现有，扩展到每类页面各一个） | 导出相关修改 | 非 data 请求为 0；`document.fonts` 已加载；交互冒烟通过 |
| 可访问性 | axe | 标签 `wcag2a`、`wcag2aa`、`wcag21aa`、`wcag22aa`；打开 dialog/popover 后再扫一次；`incomplete` 导出到报告 | 每次浏览器测试 | violations 为 0；incomplete 交人工 |
| 视觉回归 | 截图比对 | 基线放 `tests/baselines/<os>-<browser>-<version>/`，只在同一环境生成与比较；`animations: 'disabled'`；动态区域打 mask；用 test runner 的 `toHaveScreenshot` 或自带 pixelmatch | 发布前 | 超阈值须人工确认后才可 `--update` |
| 性能 | 资源字节、DOM 节点、长任务 | Performance API（现有）；可选 LHCI（`staticDistDir` + filesystem 上传） | 发布前 | 预算超出警告 |
| 打印 | 打印样式 | `emulateMedia({media: 'print'})`（现有） | 版式修改 | 无溢出，浅色 |
| Skill | 前向评测 | 3+ 条真实提示，有/无 skill 各跑一次（G7）；记录 agent 读了哪些文件（G9 “Observe how Claude navigates”） | 改 SKILL.md 或路由 | 读取路径符合路由表；产物通过上面各层 |

**保持人工**：
- 屏幕阅读器（VoiceOver/NVDA）。
- Safari 与 Firefox。
- 真机触控。
- axe `incomplete`：渐变或图片上的文字对比度。
- 动效手感。
- 视觉判断：网格、节奏、图注距离。

自动检查通过不等于可用。axe 自称平均只能自动发现 57% 的 WCAG 问题（F2）。

### 5.9 SKILL.md 渐进加载规则与路由表示例

**规则**（括号内为依据）：

1. **三级预算**（G8、G11）：
   - metadata 约 100 tokens。
   - SKILL.md 正文远低于 5k tokens / 500 行，html-style 目标 ≤150 行。
   - 参考文件按需读取，脚本只有输出进入上下文。
2. **description**：
   - 第三人称，≤1024 字符（G9）。
   - 一句话说能力，其余写触发情境与关键词（中英双语，以免英文请求触发不足，G7）。
   - 不写流程摘要（H1）。
   - 正文里不再写“何时使用”（H3）。
3. **硬规则与 gotchas 放 SKILL.md**（G12）：违反即返工的约束都写在这里，包括 file://、token、MathML、JS 可选。能用脚本判定的，正文只写一句并指向脚本（H1：机械约束交给自动化）。
4. **路由表**：
   - 每行写“可观察的任务信号 → 最多 3 个文件 → 要运行的命令 → 完成判据”。
   - 用“当…时读 X”式的条件（G12），不写“详见 references/”。
   - 链接带锚点，直达段落。
5. **一层深**（G9、G11）：agent 需要的内容必须在被路由的文件里。被路由文件只能链接示例或可选深读材料，不能形成“A 指向 B 指向 C”的必读链。
6. **粒度**：
   - 一个文件一个任务域。超过约 100 行时文件顶部加目录（G9），超过约 300 行时按任务拆分（G7）。
   - 同一信息只放一处（H3）。规范数值只在 tokens.css，文档不复制数值表。
7. **脚本是黑盒**（G6、H1）：
   - 写明 `python3 scripts/x.py --help`，经解释器调用，不用裸路径。
   - 输出简短且可直接用于修复（G9：“Solve, don't defer”）。
   - 说明是要执行还是当参考读（G10）。
8. **示例与模板**：
   - `assets/templates/` 放可直接复制的最小骨架，内含 `meta color-scheme`、引导脚本、CSS 入口和 core 脚本，复制即用，不读入上下文。
   - `examples/` 只在需要类似构图时用 `grep -n 'data-hs="timeline"' -r examples` 定位片段，不整页阅读。
   - 每种场景只保留一个好示例（H1）。
9. **默认值，不给菜单**（G9、G12）：例如“公式用 MathML Core；Temml 是转换器”，不要列出四个库让 agent 自己挑。
10. **研究与人类文档不进常规路由**：`references/*`、README、CHANGELOG、DELIVERY 只在“现有模式无法表达”或“维护 html-style 自身”时提及。打包 skill 时可排除它们（H3）。
11. **避免时效性语句**（G9）：版本号写在 metadata 与 CHANGELOG，SKILL.md 不写“某日期之前/之后”。
12. **frontmatter**：
    - 保持 `name: html-style`（与目录同名）。
    - 可加 `compatibility`（≤500 字符），说明“页面只需浏览器；维护需 Python 3；测试需 Node + Playwright”（G11、H5）。
    - `agents/openai.yaml` 的 `short_description` 保持 25–64 字符，并与 SKILL.md 同步（H3）。

**路由表示例**（文件名为拆分后的建议名；当前对应 `layouts/index.md` 等文件中的锚点）：

| 任务信号（何时读） | 读取（≤3，一层深） | 运行 | 完成判据 |
|---|---|---|---|
| 写观点或叙事长文 | `layouts/editorial.md`、`components/index.md#文字与引用` | `python3 scripts/check.py <page>` | 390/1440 无溢出；正文列宽 ≤ `--measure` |
| 论文笔记、定义、推导 | `layouts/academic.md`、`components/math.md` | `node scripts/tex2mathml.mjs <in> <out>`（可选）→ `check.py` | 无 T9 命中；块级公式带 annotation |
| 代码教程、命令与输出 | `layouts/technical.md`、`components/code.md` | `node scripts/highlight.mjs`（可选） | 代码块可键盘滚动；复制按钮只复制代码 |
| 比较数据、探索参数 | `patterns/data.md`、`components/chart.md` | `check.py` | figure + caption + 表格齐全；图中颜色只用 `--color-data-*` |
| 增加动效或叙事运动 | `motion-system/index.md` | `npm test -- --reduced-motion`（建议接口） | reduce 下内容完整，无持续动画 |
| 增加交互控件 | `interaction-system/index.md`、`assets/js/modules/README.md` | `check.py`（T10） | 键盘与触控等价；`[data-hs-error]` 为 0 |
| 修改 token 或主题 | `design-system/tokens.md` | `check.py`（T1–T5）+ 主题矩阵 | 4 个主题组合下对比度通过 |
| 导出或分享单文件 | （不读文档） | `python3 scripts/export.py <in.html> <out.html>` | 断网 file:// 打开，非 data 请求为 0 |
| 现有模式无法表达目标 | `references/content-landscape.md`、`design-system/evolution.md` | — | 实验留在 examples/，未自动升级为组件 |
| 维护 html-style 工程结构 | `docs/research/engineering-research.md`（本文） | `check.py` + `npm test` | 结果写入 `tests/results.md` |

**SKILL.md 骨架示例**（约 40 行；描述与规则为建议文本）：

```markdown
---
name: html-style
description: 粉紫配色的离线 HTML 设计系统，包含 token、分层 CSS、可选 JS 模块、组件与示例。Use when creating, restyling, reviewing or exporting standalone HTML pages in this visual language (long-form essays, academic/math notes, technical tutorials, data stories, interactive explainers), especially pages that must open from file:// or ship as one self-contained HTML file. 适用：写或改 HTML 页面、长文、公式、代码教程、图表、动效交互、单文件导出，以及修改 html-style 自身。
compatibility: 页面只需浏览器（file:// 可用）。维护脚本需 Python 3；浏览器测试需 Node.js 与 Playwright。
metadata:
  version: "x.y.z"
---
# HTML Style
## 硬规则
- 视觉值只用 tokens.css 的语义层（--color-* --text-* --space-*）；页面不写色值，不建第二套主题。
- 只用 classic <script defer>；file:// 下 type="module"、import()、fetch() 都会失败。数据写进 <script type="application/json">。
- 无 JS 时正文、公式、表格、静态图完整可读；仅 JS 控件带 hidden，由模块揭示。
- 公式用 MathML Core，TeX 放 <annotation>；不用 mfenced/menclose。
- 页面局部样式写在 @layer page { }。
## 按任务读取
（路由表：见上）
## 工作流
- [ ] 读路由行 → 从 assets/templates/ 复制骨架 → 写内容与结构
- [ ] python3 scripts/check.py <page>  （失败即修，直到通过）
- [ ] npm test（或单页参数）→ 打开截图检查 → 修正
- [ ] 需要单文件时：python3 scripts/export.py in.html out.html，断网打开
## Gotchas
- file:// 下读 cssRules 抛 SecurityError：读 token 用 HtmlStyle.token('--x')。
- localStorage 在所有 file:// 页面间共享：键名以 html-style: 开头。
- 断点只有 45em / 64em（range 语法）；组件内部用容器查询。
- 生成页先改源与生成脚本，不直接改输出。
```

### 5.10 单文件导出与体积

**机制。** 沿用现有 `export.py`：
- CSS 递归内联，`url()` 转成 data URI。
- 外链脚本内联后移到 body 末尾；这与内联 defer 无效的实测一致。
- 图片转 data URI，跨页链接重写为相对路径。

**需要改造的地方**：
1. 识别 `@import url("x")` 与 `@import url("x") layer(y)`；后者改写为 `@layer y { … }`。
2. 只移动“由外链转来”的脚本。带 `data-hs-boot` 的首屏引导脚本留在 `<head>`。现有正则只匹配无属性的 `<script>`，所以给引导脚本加属性即可避开。
3. 按模块清单只内联页面实际用到的模块。
4. 可选 `--subset-fonts`：用页面文本生成 `--text-file`，调用 fontTools。woff2 需要 brotli，缺失时报错并说明，不要静默降级。
5. 在 `<head>` 写字体许可注释。
6. 输出各类资源体积报告，接入 T12。

**预算。** 公式：导出体积 ≈ HTML + CSS + JS + Σ（二进制 × 4/3）。下列阈值是依据实测量级给出的建议初值：

| 组成 | 实测或估算 | 建议 |
|---|---|---|
| 现有拉丁字体两款 | base64 71,280 字符（占导出 47.1%） | 保留；新增字重前先看用量 |
| 中文标题子集 | 7,884 B WOFF → 约 10.5 KB | 可默认开启（仅限品牌标题） |
| 中文正文子集（717 字） | 124,572 B WOFF → 约 166 KB | 仅在用户要求时开启 |
| 本地 MATH 字体 | Temml 称 Latin Modern 约 380 KB → 约 507 KB | 只用于公式密集、且确需跨平台一致的页面 |
| 导出总量 | 现为 151,480 B | 超过 400 KB 警告；超过 1 MB 失败，除非显式 `--allow-large` |

data URL 的长度上限（Chromium/Firefox 512MB，Safari 2048MB）远高于上述预算，不是约束条件（B18）。

**交叉检查。** 发布前可用 monolith `-j` 生成一份无 JS 副本作对照（I2）。SingleFile 因 AGPL 与归档模型不同，不纳入流程（I1）。

---

## 6. 反模式

1. 页面使用 `type="module"`、`import()`、`fetch()`，或以文件路径创建 Worker。file:// 下全部失败（3.1）。
2. 运行时或测试读取 `document.styleSheets[…].cssRules`。file:// 下抛 SecurityError（3.1）。
3. 链式 `@import`，或在被导入文件中再次 `@import`。HTTP 下每层加一个往返（3.5），也会让导出解析变复杂。
4. 用 `@property` 注册主题相关的颜色 token。嵌套 `[data-theme]` 失效（3.3）。
5. 以为对自定义属性双写可以充当 `light-dark()` 的回退。自定义属性不在解析时校验（5.2）。
6. 在页面 CSS、内联 style 或 SVG 中写原始色值，或在页面里另起一套色板。
7. 加载前隐藏内容（`x-cloak` 式），或用 `display:none` 的 checkbox 充当唯一的展开控件（A7、E4）。
8. 运行时依赖 CDN：MathJax 默认取 jsDelivr 字体，Alpine 与 Plot 文档的示例走 CDN（C2、E4、C7）。
9. 把原始 LaTeX 文本当成公式，或使用 `mfenced`/`menclose`（3.4）。
10. 只有 canvas、没有替代文本与数据表的图表（C9）。
11. 让排版正确性依赖 `hanging-punctuation`（Chromium 不支持），或依赖 `text-wrap: pretty`（Firefox 不支持）。
12. SKILL.md 描述写成流程摘要；正文里写“何时使用”；用 `@` 链接强制加载；多层必读引用链；给 agent 一份库清单让它自选（G9、H1、H3）。
13. 把 bundled 脚本整份读进上下文，而不是先 `--help` 再运行（G6）。
14. 在一种环境生成视觉基线，又在另一种 OS 或浏览器版本上比较（F1）。把 axe 通过当作无障碍验收（F2）。
15. 把全部 CJK `unicode-range` 切片内联进导出文件（D7）。子集化时删去 name 表中的版权与许可信息，或对声明了 RFN 的字体子集化后不改名（D6）。
16. vendored 第三方库不记录版本、哈希与许可证（H2）。
17. `localStorage` 键名不加命名空间：file:// 下所有页面共享同一存储（3.1）。
18. 用像素断点并靠 `max-width: 767px` 一类写法规避差一；断点集合不固定（第 4 节已有三套）。
19. 手工压缩源 CSS，把整套样式写成单行（第 4 节）。
20. SKILL.md 中写“某日期之前/之后”之类的时效性语句（G9）。

---

## 7. 迁移顺序与未决问题

**建议顺序**（每步都可独立验证）：
1. **先上 lint**（T1–T3、T5–T7、T11），把第 4 节已知命中列为首批修复：打印色值改用 token；断点收敛；登记 `--scroll-progress`。
2. **token 分层**：引入 primitive/semantic 与别名过渡；设计暗色阶并接入对比度脚本；再在 tokens.css 中启用主题段。
3. **CSS 拆分**：入口 + 分层文件，组件一文件一组件；export.py 支持 `url()`/`layer()` 并保留引导脚本。
4. **JS 拆分**：core + 模块 + 清单；HTML 钩子从 `data-tabs` 等迁到 `data-hs="tabs"`（T10）；实验室能力只在实验室页加载。
5. **测试扩展**：file:// 通道、主题矩阵、forced-colors、axe 2.1/2.2 标签、各类页面的离线导出、按平台分目录的视觉基线。
6. **重写 SKILL.md**：硬规则与 gotchas、带锚点的路由表、`compatibility`、中英触发词；做一轮有/无 skill 的前向评测。

**未决或未核验**：
- 只测了 Chromium 159 headless shell（Linux）。Safari/Firefox 行为、真实 Chrome 桌面版的跨文档 view transition（file://）均未实测。
- WOFF2 实际体积未测（缺 brotli）。剪贴板在 file:// 下的写入未测。
- KaTeX、Temml、Shiki、Observable Plot 均未在本机安装运行，相关结论来自其文档。
- Latin Modern Math 等 MATH 字体的许可未核验。Every Layout 的 Cluster 机制因付费墙未确认。Lighthouse CI 对 file:// 的支持未确认。
- OpenAI skill-creator 要求 frontmatter 只放 name/description，与 agentskills 规范允许的 `compatibility`/`metadata` 是否冲突，未在 Codex 中验证。
- 断点取值 45em/64em、体积阈值、JS 预算都是建议初值，需在真实内容上校准。

---

## 8. 不可达与受限来源

| 来源 | 情况 | 处理 |
|---|---|---|
| observablehq.com/plot/getting-started | HTTP 429（Vercel Security Checkpoint） | 改读官方镜像 observablehq.github.io/plot |
| chromestatus.com/feature/5240822173794304 | 页面靠 JS 渲染，无文本 | 改读同站 JSON API |
| every-layout.dev Cluster 页 | 付费墙 | 机制未确认，不复述 |
| designtokens.org 2025.10 格式页 | 被截断在约 49K/101K | 类型清单改读 GitHub main 分支源（可能与快照不同） |
| platform.claude.com best practices | 被截断在 48,893/约 51,320 字节 | 末尾 “Next steps” 未读 |
| openlicense FAQ（OFL） | 被截断，读到 1–5 节 | 结论限于已读部分 |
| playwright.dev class-page | 被截断 | `page.screenshot` 全部选项未读 |
| govuk-frontend `src/govuk/README.md` | 404 | 改读目录页 |
| open-props `README.md` | 404 | 实际文件为 `readme.md`，已读 |
| Carbon GitHub API | 首次 403（限流） | 重试 200 |
| developer.chrome.com、web.dev | 重定向到中文版（Chrome 博文为机器翻译） | web.dev 加 `?hl=en` 重取；Chrome 博文按中文版核验 |
| MDN JavaScript Modules 主页 | file:// 注意事项已移出主页 | 改读 Modules_on_the_web 子页 |
| openai/skills | 可达，但 README 声明仓库已弃用 | 结论标注“历史结构参考” |
| 早期调研已记录 | `w3.org/TR/design-tokens/` 404；Observable notebook 内嵌页无可读内容；three.js 旧手册路径 404 | 改读对应的 GitHub 源或新路径 |
