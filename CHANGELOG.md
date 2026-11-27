# Changelog

版本号只写在 `SKILL.md` 的 `metadata.version`、`package.json` 的 `version`、本文件的顶部条目，以及代码里的 `HtmlStyle.version`；`skills/html-style/scripts/check.py` 核对四者一致。规则见 `skills/html-style/references/design/evolution.md` §6。

## 0.3.0 · 2026-11-25

将 `html-style` 重新整理为可独立分发的开源 Agent Skill，并与同仓领域技能（`html-course`、`html-paper`）对齐 `0.x` 版本线（本次重新定基版本号为 `0.3.0`）。

**目录结构与独立分发**
- 技能目录收敛为标准结构：`SKILL.md`、`README.md`、`LICENSE`、`NOTICE.md`、`agents/openai.yaml`、`assets/`、`references/`、`scripts/`、`package.json`。
- `tokens.css` 移入 `assets/css/tokens.css`；原分散的 7 个文档目录统一收拢到 `references/`（含 `design/`、`components/`、`content-system.md`、`layouts.md`、`patterns.md`、`motion.md`、`interaction.md`）。
- 大型多页展示站（`examples/`）、单元测试与对抗性审计（`tests/`）、公开设计调研笔记（`docs/research/`）移出技能目录至仓库根，缩小独立技能分发体积；浏览器验收入口收拢为 `scripts/run_browser.mjs`。
- 清除 `skills/html-style/` 内全部 120 处指向父仓库的相对 Markdown 链接，`check.py` 在独立拷贝（无父仓库 `CHANGELOG.md`）下仅核对技能内三处版本源，独立复制后 `python3 scripts/check.py` 零错误零警告。
- 新增构建源模板 `assets/templates/page.src.html`，修复静态直开模板 `assets/templates/page.html` 的资源路径与起步内容，两者均可直接打开或构建并通过浏览器全矩阵验收。
- 优化 `SKILL.md`（双语触发描述、规划–构建–审视闭环）、独立开源版 `README.md` 与 `agents/openai.yaml`（`html-style` 允许隐式调用；`html-course`、`html-paper` 保持禁止模型隐式调用）。

**样式、脚本与示例修复**
- CSS：`layout.css`、`motion.css` 替换残留原始尺寸/字重字面值为语义 token；`spatial.css` 补全 `data-group="5"`；`editorial.css` 与 `feedback.css` 清理无效暗色/过渡声明。
- JS：`hs-navigation.js`（`CSS.escape` 与三态主题回退）、`hs-reading.js`（JSON 容错与完整 URL 判等）、`hs-code.js`（大小写无关高亮）、`hs-data.js`（表格转义与空序列兜底）、`hs-media.js`（轮播空态守卫）、`hs-feedback.js`（步进与无 id 错误汇总焦点）、`hs-spatial.js`（舞台与 `MutationObserver` 守卫、`GEN.sphere(1)` 修复）。
- 脚本：`contrast.py` 支持 `argparse` / `--help`、修正 `--verify` 透明度小数假阳性并退出非零；`datafill.py` 修正注释遮蔽与属性内 `>`；`section.py` 修正嵌套围栏；`build.mjs` / `export.py` 补齐参数与编码守卫；`gen_token_catalog.py` 补全用法说明。
- 示例：修复 `examples/review/`（排除 `tokens.css` 的原语扫描假阳性、补齐导航名、更新失效文档短语与原始反引号）、`examples/interaction-lab/`（冻结焦点样张、补齐 6 项中文段落名并区分 3 处命令菜单）、`examples/hub/`、`examples/motion-lab/`、`examples/flagship/` 与 `examples/stress/` 的路径、图表编号与构建脚本。

**验证**
- 独立拷贝 `skills/html-style/` 隔离验证：`check.py` 0 errors / 0 warnings、`contrast.py --verify` 0 偏差、`gen_token_catalog.py --check` 通过、`build.mjs` 单文件构建与 `run_browser.mjs` 2/2 通过。
- 全仓验证：`check.py`（底座 + `html-course` + `html-paper`）与领域 `lint.py` 均 0 errors / 0 warnings；单元测试（`build_test.mjs`、`pagelib_test.py`、`datafill_test.py`、`export_test.py`、`depth_test.mjs`、`lint_test.py`）、Chromium 浏览器检查与 `tests/audit.mjs`（76/76）全部通过。

## 1.2.0 · 2026-11-25

让技能更省读取、更容易装、数字更好核对。已有页面、类名与 token 不变。

**读文档的成本**
- 公开设计调研记录移出技能目录，放到仓库的 `docs/research/`：它们是决策依据，做页面时不需要读。
- `scripts/section.py`：按节打印文档（列出各节与约略 token 数，或只打印指定的节）。`SKILL.md` 的任务路由改为指定到节，按路由读一次的量从约 1.1 万–3.0 万 token 降到约 1.4 千–3.8 千 token（找组件的总索引与维护自身两行仍读整篇）。
- `content-system` 的节不再编号，其他文档按节名引用（`content-system 「取材」`）；`check.py` 新增 `links/section`，核对 `[文件](…)「节名」`、`[文件](…) §N` 与 `content-system 「节名」` 都对得上标题。
- 文档只写现状：去掉“某日修复”“此前……”一类的过程叙述，`release/process` 规则会拦下新的。

**数字与构建**
- `scripts/datafill.py`：把数据脚本的结果写进页面源。`data-value`（单个数，可带 `data-format`）、`data-html`（生成的表格或输出）、`data-check`（写在公式或句子里的数，只核对）；出错时列出全部问题且不写文件，`--check` 只核对。测试：`tests/datafill_test.py`。
- `export.py --subset-fonts`（`build.mjs` 同名参数）：只内嵌页面可能显示的字形，结果确定；需要 fontTools 与 brotli，缺少时给出安装提示。五个示例页实测每页少 78.9–83.2 KB，整页高度与字形宽度不变。
- `build.mjs` 按真实路径计算源文件到技能根的相对路径：源文件或技能目录经过符号链接（如 macOS 的临时目录 `/var` → `/private/var`）时，`html-style:` 资源不再被 `export.py` 判为缺失。
- 示例数据只记录 Python 主版本（`3`）：跨 Python 3.x 环境上，`paper-notes` 与 `stress` 不再因解释器版本号不同而被误判为过期。交互实验室的局部变量改名为 `--hs-lab-cols`，符合局部自定义属性的命名规则。
- `build.mjs` 缺少 Node 依赖时退出码 3 并给出一行安装命令，不再抛出模块错误；`--help` 不需要依赖。`build.mjs`、`export.py`、`datafill.py`、`section.py` 的 `--help` 退出码都是 0。

**分发与触发**
- 技能描述改为只覆盖领域技能之外的页面，并点名论文笔记与课程笔记各用哪个技能，避免与 html-paper、html-course 抢同一类请求。frontmatter 加 `license: MIT`，版本号按规范写成字符串。
- `check.py`：指向仓库 `docs/*.md` 的链接不再报“离开仓库”；复盘示例的统计把纸面 token 归入打印层、不再把 `<code>` 里写出的原语名当作泄漏。

## 1.1.0 · 2026-11-25

作为 html-skills 统一仓库里各领域技能的共同底座。新增的都是加法，已有页面、类名与 token 不变。

**给建在 html-style 之上的技能与项目页面**
- `scripts/build.mjs`：把放在任何位置的源文件构建成单文件。解析 `html-style:` 资源前缀，注入引导脚本，把 `data-tex` 渲染成 MathML Core（`<annotation>` 保留 TeX），用 `<ol data-toc>` 生成目录，校验 h1、重复 id、页内锚点、未填模板与 TeX 错误，再交给 `scripts/export.py` 内联；`--check` 核对新鲜度。依赖 KaTeX 与 parse5（`package.json` 锁定版本）。测试：`tests/build_test.mjs`。
- `scripts/check.py --root <技能目录>`：用同一套规则检查另一个技能的源文件（`*.src.html`）、文档链接（`html-style:` 与同级技能可解析）、发布卫生、`SKILL.md` 版本，以及每个 `examples/**/X.src.html` 与成品 `X.html` 是否一致。
- `scripts/pagelib.py`：领域技能 lint 共用的最小 HTML 树、选择器与统一报告格式（仅标准库）。测试：`tests/pagelib_test.py`。
- `hs-reading.js` 的 `depth`（Layered reading）用于长页的读法切换：同一目标的多个开关保持一致；切换时阅读线上的块留在原位；链接、⌘K 结果与地址指向被收起的层时先切换深度再定位；层上加 `data-fold` 时，收起处显示一行 `.hs-fold-note` 并可就地展开。
- 技术族：长 API 签名在自身的空格处换行，参数表的默认值不断行，调试示例的段落限在阅读宽度内；带行号的代码块在脚本接管前（或无 JS 时）保留正常内边距。
- 中文 `.hs-title` 只在 `<wbr>`、空格与标点处换行（`word-break: keep-all`），复盘示例去掉了自己的同名局部规则。
- `.hs-figure__frame[data-fit="natural"]`：位图不拉伸超过原始宽度，`--hs-figure-max` 给高而窄的原图限宽。
- `scripts/build.mjs` 把 `\mathbf`、`\mathbb`、`\mathcal`、`\mathfrak`、`\boldsymbol` 等换成 Unicode 数学字母（MathML Core 只认 `mathvariant="normal"`）；中间文件名每次唯一，同一源文件可以并行构建。
- `tests/run.mjs`：`--files` 按当前目录解析相对路径；新增 `--out` 指定截图目录。
- 文档：单文件页面的放大查看改用 `<button class="hs-thumb" data-full>`（`href` 不会被内联）；content-system 补上受控用词的长度限制、交付前对照读者动作、下载与原图许可、标签用词。
- `scripts/release-denylist.txt` 不再拦 html-course：它现在是同一仓库里的同级技能，名字是公开接口。
- `content-system/index.md`：讲解写作与证据纪律——读者动作、取材、工作笔记、五类陈述与主张标签、数字、图的来路、来源、文字、推导深度、工作文件与交付。领域技能引用它，不再各自抄写。

**组件与打印修复**
- 补齐数据图表、导航、通知与表单、空间与代码、媒体、打印各组件修复，以及新增的代码字号、KPI 数字、线宽、打印纸面 token。`tests/run.mjs` 9/9、`tests/audit.mjs` 76/76 在 Chromium 159 上通过。
- 补齐这些改动留下的文档与生成物：token 目录为 18 个新 token 与 6 个组件变量补写用途；打印 token 改为对所有媒介声明后按名称归类；交互实验室的摘录脚本改读新的写法。

## 1.0.0 · 2026-11-24

首次发布。

**基础层**
- `design-system/tokens.css` 是唯一数值来源：语义层 227 个 token（另有 5 个打印专用），私有原语层基于 HCT 色阶（hue 315、TonalSpot）。浅色与深色用 `light-dark()` 写一次，主题只切换 `color-scheme`。
- 动效 token 覆盖时长、曲线、错开、位移与缩放（含 `--duration-loop` 循环下限 8 s、`--stagger-lead`、`--scale-hover|grow|pop`）；减少动态时位移、缩放与错开归零，时长保留。打印 token：`--text-print`、`--text-print-note`、`--leading-print`、`--border-print`、`--border-print-note`。
- 设计文档：原则与艺术指导、颜色、字体、布局与打印、图形与媒体、token 目录（由 `scripts/gen_token_catalog.py` 生成）、演进机制。

**动效与交互**
- `motion-system/index.md`：L0–L5 级别、门控模型（系统设置、页眉开关、环境动效暂停、离屏暂停）、组件内置动效、JS 接口、滚动驱动、视图转场、减少动态矩阵。
- `interaction-system/index.md`：状态模型、各组件键盘映射、焦点管理、命令菜单与目录联动、筛选、直接操纵及其单指针替代、播报与撤销、表单校验、触控目标。

**组件、Pattern 与场景**
- 17 个 CSS 文件，按 10 个层叠层组织（分层入口 `html-style.css`）；核心 `html-style.js` 加 8 个可选模块，共 26 个 `data-hs` 挂载点。
- 8 个组件族文档，以及组件、Pattern、场景三个索引。组件索引写明需求中尚未实现的组件和最接近的替代组合。

**示例**
- 入口页 `examples/index.html`；综合 Demo `review/`（设计系统对自身的复盘）；场景样板 `flagship/`（可探索解释）、`essay/`（随笔与研究构想）、`paper-notes/`（Adam 论文笔记）、`tutorial/`（BPE 教程）；实验页 `motion-lab/`、`interaction-lab/`；对抗性测试页 `stress/`。
- 每个生成页都有自己的构建脚本和 `--check` 模式。页面上的数字来自随页面交付并实际运行过的脚本。

**工程与验证**
- `scripts/check.py`：token 单一来源、原始值、断点、离线、链接与锚点、占位符、构建新鲜度、版本一致与版本克制、发布卫生（本地路径、私有名称、过程残留、重复 `SKILL.md`）、体积。
- `scripts/export.py`：导出单文件离线页，基于 HTML 词法解析内联 CSS、JS、字体与图片，拒绝远程资源；`tests/export_test.py` 覆盖解析边界用例。
- `scripts/contrast.py`：从 `tokens.css` 重算文档中的对比度、亮度与色差数值。
- `tests/run.mjs`（`npm test`）：在真实 Chromium 中测溢出、控制台、axe、无 JS、键盘、减少动态、打印。
- `tests/audit.mjs`（`npm run audit`）：对抗性审计，76 项：图表的退化数据、浮层的拖动与轻触关闭、浮层开着时打印与导出 PDF、动画被打断与全局暂停、单文件导出断网打开。
- 公开研究记录：内容图谱、设计 / 动效 / 交互 / 工程研究。

**已知限制**：只在 Chromium 上做过自动化测试；读屏软件、真机触控、真实打印机都没有实测。各文档末尾的“已知缺口”逐条列出未解决的问题。
