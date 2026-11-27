---
name: html-style
description: "Use when creating, restyling, reviewing, or exporting a standalone offline HTML page in the html-style visual language — essays, research ideas, technical tutorials, engineering docs, data reports, project reviews, interactive explainers, and labs — or when bundling an HTML page into one self-contained file:// document with layered CSS tokens, MathML Core, WCAG 2.2 AA contrast, and print-first styling. Not for React/Vue SPAs or generic SaaS marketing pages; for dedicated course or paper-reading workflows, use html-course or html-paper (which build on this base). 适用：离线单文件 HTML 长文、随笔、技术教程、工程文档、数据报告、项目复盘、可探索解释与实验台；单文件离线导出；维护 html-style 自身。"
license: MIT
compatibility: "页面只需现代浏览器（Chromium / Safari / Firefox 2024 年以后，支持 light-dark()），可离线从 file:// 打开。维护脚本需 Python 3.8+；单文件构建与浏览器验收需 Node ≥ 22.12，浏览器验收另需 Playwright Chromium。"
metadata:
  version: "0.3.0"
---

# html-style

统一的是**视觉 DNA**（颜色角色、表面关系、字体声部、间距节奏、线条、动效气质、交互语法），不统一页面结构：先判定读者读完要做的动作，再选构图。签名规则：**纸面板 = 静态证据，发光板 `.hs-plate--lit` = 可以操作的活仪器**；✦ 是唯一装饰。

## 硬规则（违反即返工）

1. 视觉值只用 [assets/css/tokens.css](assets/css/tokens.css) 的语义层（`--color-*`、`--space-*`、`--text-*`、`--radius-*`、`--duration-*`、`--ease-*` …）。页面里不写 hex/rgb、px 字号、ms 时长、`cubic-bezier()`；不建第二套主题。原语（`--scheme-*`、`--palette-*` …）只在 tokens.css 内部。
2. 页面局部样式只放一个 `<style>@layer page { … }</style>`；媒体查询只用 480 / 768 / 1024 / 1200 / 1440 px（`max-width` 写 x.98）。
3. 只用经典 `<script src defer>`，核心 `html-style.js` 在前、模块在后；不用 `type="module"`、`import()`、`fetch()`（file:// 下失败）。数据写进 `<script type="application/json">`。
4. 静态即完整：无 JS、打印、减少动态时正文、公式、表格、静态图都在；JS 只增强（`data-hs="名称"` 挂载）。正文不做入场隐藏，不逐字拆分，不劫持滚动；实验室以外每页最多一个编排过的动效时刻。
5. 数字可追溯：页面上的每个数都来自随页交付并实际运行过的脚本、真实运行输出，或确定无误的引用；示意值标“示例 / 假设值”；区分事实与判断用 `.hs-claim[data-claim]`。不编造引文、链接或结果。
6. 公式用 MathML Core（TeX 原文可放 `<annotation>`）；代码等宽字体只用于代码，小号数据标签用无衬线 + `tabular-nums`。
7. 不做模板痕迹：通用 SaaS 首页 + 等大卡片网格、大框套小框与叠用多余分割线、解释显而易见界面的旁白废话、字距拉开的全大写眉题、“A · B · C” 元数据串、链接后加 “→”、只给标题中一个词上色、非序列内容加编号。

## 按任务读取（读路由到的节，不读整篇）

文档按节组织。`python3 <html-style>/scripts/section.py <文件>` 列出各节与约略 token 数，`python3 <html-style>/scripts/section.py <文件> "节名" …` 只打印那几节（节名与 `「」` 里写的一致）。下表每行先读写明的节，确实不够再读同一文件的其他节。

| 任务信号 | 读取 | 完成判据 |
|---|---|---|
| 任何新页面、判断“像不像 html-style” | [philosophy.md](references/design/philosophy.md)「原则」「签名规则：纸面板与发光板」「反模式」→ [layouts.md](references/layouts.md)「判定表」与命中的场景节 | 主任务、L1–L10 配置、首屏已定 |
| 观点长文、随笔、研究构想 | [layouts.md](references/layouts.md)「编辑长文、随笔」「研究构想」、[editorial.md](references/components/editorial.md)「速查」、[typography.md](references/design/typography.md)「行长」「中文规则」 | 行长 ≤ `--measure`；侧注窄屏内联 |
| 论文笔记、课程笔记、学术文章、推导（专门的论文、课程页面用 html-paper、html-course） | [layouts.md](references/layouts.md)「论文笔记」或「课程笔记」、[research.md](references/components/research.md)「速查」、[patterns.md](references/patterns.md)「速查」 | 定义、假设、设置、结果、局限、参考文献齐全；块级公式不溢出 |
| 技术教程、工程文档、API | [layouts.md](references/layouts.md)「技术教程」「工程文档、API 参考」、[technical.md](references/components/technical.md)「速查」、[navigation.md](references/components/navigation.md)「速查」 | 代码与终端输出来自真实运行；复制只复制代码 |
| 数据报告、复盘、图表、KPI | [layouts.md](references/layouts.md)「数据报告」「项目复盘」、[data.md](references/components/data.md)「速查」、[color.md](references/design/color.md)「数据可视化」 | 每张图有图注、来源、等价数据表；颜色只用 `--color-data-*` |
| 可探索解释、滚动叙事、实验台 | [patterns.md](references/patterns.md)「Explorable 可探索模型」「Scrollytelling 滚动叙事」、[motion.md](references/motion.md)「判据：什么时候动」「级别」、[spatial.md](references/components/spatial.md)「速查」 | 默认视图承载主结论；可暂停、单步、重置 |
| 加动效 | [motion.md](references/motion.md)「判据：什么时候动」「级别」「门控模型」「减少动态矩阵（实现现状）」 | `data-motion="reduce"` 与系统设置下都无持续运动 |
| 加交互控件、状态、键盘 | [interaction.md](references/interaction.md)「原则」「状态表」「组件」「新增交互组件的检查清单」，再读对应组件族的「速查」 | 键盘走通、焦点可见且返回、拖动有单指针替代 |
| 找某个组件 / 类名 / hook | [components/index.md](references/components/index.md)（表格式的总索引），再读对应族文档里那个组件的节 | 用真实类名，不臆造 |
| 图标、示意图、图片、媒体 | [graphics-media.md](references/design/graphics-media.md)「图注」「图片」「可访问性」、[media.md](references/components/media.md)「速查」 | 图不是唯一信息载体；alt 写可见内容 |
| 改 token、颜色、字号、间距 | [tokens.md](references/design/tokens.md)「分层规则」与目录里的那一类、[evolution.md](references/design/evolution.md)「新增 token」 | `python3 <html-style>/scripts/gen_token_catalog.py --write` 后 check 通过 |
| 现有模式表达不了内容 | [evolution.md](references/design/evolution.md)「五个层级」「流程」 | 先页面局部实验；第二个场景复用后才晋升 |
| 写讲解内容：读者动作、取材、论断与证据、数字、图的来路、术语与文字、推导深度 | [content-system.md](references/content-system.md)（整篇，约 4k token） | 每个论断有来源或标签；每个数可追溯；术语首现给原文、缩写与释义 |
| 维护 html-style 自身（在完整多技能仓库中） | 仓库根 `AGENTS.md` 与 `tests/README.md` | check、单元测试、浏览器矩阵、对抗性审计都通过 |

在完整 `html-skills` 仓库中需要构图参考时，可用 `grep -n 'hs-briefing\|data-hs="playback"' -r examples --include=index.html` 定位片段，不整页阅读（展示入口在仓库根 `examples/index.html`；设计决策背后的调研记录在仓库根 `docs/research/`，做页面时不需要读）。本技能可脱离父仓库独立运行。

## 工作流（规划 → 构建 → 审视）

制作任何独立的离线 HTML 页面（随笔、教程、报告、复盘、实验台等）：

1. **先做设计承诺（写代码前定型）**：判定读者主任务（最多两个辅任务）→ 在 [layouts.md](references/layouts.md) 选定通道配置（L1–L10）与首屏形态 → 明确全页唯一的重点发力处（一块可操作发光板或一个编排动效时刻，避免通篇平铺）。
2. **起稿源文件**：复制 [assets/templates/page.src.html](assets/templates/page.src.html) 为 `X.src.html`（写完后删掉 `body` 的 `data-template`）。
   - `<head>` 里紧跟 `<meta charset>` 与 viewport 之后、任何样式和脚本之前保持 `<script data-hs-boot></script>`（构建时替换为 [page.html](assets/templates/page.html) 里的规范引导脚本）。
   - 样式与模块写 `html-style:` 前缀（例如 `html-style:assets/css/html-style.css`、`html-style:assets/js/hs-navigation.js`），只引入用到的模块。
   - 公式写 `data-tex="TeX"`（块级加 `data-display="true"`），构建成 MathML Core 并在 `<annotation>` 保留 TeX；目录写空的 `<ol data-toc>`（`data-toc="3"` 连同 h3），由 `<main>` 的 h2 生成。
3. **填充脚本数字**：数字来自同目录脚本的 JSON 时，元素写 `data-value="键"`（可加 `data-format="pct1"` 等），运行 `python3 <html-style>/scripts/datafill.py X.src.html data.json`（`--help` 列出格式；`--check` 只核对）。
4. **构建单文件**：`node <html-style>/scripts/build.mjs X.src.html X.html`（`--subset-fonts` 只嵌页面用到的字形，需要 fontTools 与 brotli；`--no-fonts` 用系统字体；`--check` 只核对成品是否新鲜）。构建会拒绝：h1 不是一个、重复 id、页内锚点无目标、未删除的 `data-template`、TeX 错误、找不到的 `html-style:` 资源或本地文件、远程资源。成品为单文件，断网双击可读。
   - 若页面本身直接链接本地静态资源且不用 `data-tex` / `html-style:`，也可用 `python3 <html-style>/scripts/export.py <页面> <输出.html>` 导出单文件。
5. **浏览器验收与视觉审视**：`node <html-style>/scripts/run_browser.mjs --files X.html --out tmp/<任务>/shots`（1440 / 1280 / 768 / 390、深浅色、减少动态、无 JS、键盘、axe、打印）。然后**亲自看截图**，以浏览器真实视觉渲染画面为准核查**对齐、换行、留白、遮挡**四项（不以 CSS 计算值或自动化全绿代替目检），对照反模式与视觉层次修正后复验。
   - 建在本技能之上的领域技能另用 `python3 <html-style>/scripts/check.py --root <技能目录>` 检查源文件、文档链接、发布卫生与示例新鲜度。

依赖方向只有一个：领域技能依赖 `html-style`，`html-style` 不依赖任何领域技能，运行时也不依赖本目录之外的文件或网络资源。

## Gotchas

- file:// 下读取 `cssRules` 会抛 SecurityError：在 JS 里读 token 用 `HtmlStyle.token('--x')`、`HtmlStyle.ms()`、`HtmlStyle.color()`、`HtmlStyle.easing()`。
- `localStorage` 在所有 file:// 页面之间共享：键名一律以 `html-style:` 开头。
- 主题只切换 `color-scheme`；不要用 `@property` 注册颜色 token，否则局部夜色岛屿会失效。
- `data-numbered` 会给容器内所有 h2/h3 编号；小结、版面、对话框里的标题加 `data-unnumbered`。
- 夜色表面只有三种合法用途：可操作的发光板与视口、终端输出、灯箱。
- 中文与英文文章按自身 `lang` 自动选行长（默认 `--measure` 36em、`:lang(zh)` 40em，longform/docs 外壳为 `--measure-docs` 44em）；嵌套其他语言文章时在容器上写 `lang="en"` 或 `lang="zh-Hans"` 即可切换。
- 生成页先改源（`X.src.html`、脚本），再重建；不要直接改生成后的 `X.html`。
- `html-style:` 前缀只出现在交给 `build.mjs` 的源文件里；浏览器不认识它，直接打开源文件不会有样式，看成品。
- 公式里的 `\mathbb`、`\mathcal`、`\mathbf` 由 `build.mjs` 换成 Unicode 数学字母；不要为了“Chromium 不认 mathvariant”改写成 `\mathrm` 或图片。
- 单文件页面里的放大图用 `<button class="hs-thumb" data-full="…">`：`<a href>` 的目标不会被内联，单文件里会指向不存在的文件。
- 页面上由脚本算出的数写成 `<span data-value="键">`，用 `<html-style>/scripts/datafill.py` 从 JSON 填入；手改数字会在下一次填充时被覆盖，`--check` 会报不一致。
- `<html-style>/scripts/run_browser.mjs --files` 的路径相对当前目录；检查别处的页面时加 `--out <项目>/tmp/<任务>/shots`，截图不要写进技能目录。
- 引用 content-system 或其他文档的某一节写节名（`content-system 「取材」`），不写节号；`check.py` 的 `links/section` 会核对。
