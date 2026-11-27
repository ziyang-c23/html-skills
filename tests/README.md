# 测试与质量门

html-style 有八个可重跑的检查工具。它们回答不同的问题，互不替代；任何一个通过都不等于页面“好看”或“无障碍”，截图仍要人看，辅助技术仍要人测（见文末“不能证明什么”）。

| 工具 | 命令 | 回答的问题 | 用时（参考机实测） | 写入 |
|---|---|---|---|---|
| `skills/html-style/scripts/check.py` | `npm run check --prefix skills/html-style` 或 `python3 skills/html-style/scripts/check.py` | 源码有没有违反系统规则；链接与锚点是否成立；生成页是否与源一致；版本号是否一致；发布卫生；体积多少 | 约 9 s（`--no-builds` 约 2 s） | 不写仓库；`--json FILE` 写到你指定的位置 |
| `tests/export_test.py` | `python3 tests/export_test.py` | `skills/html-style/scripts/export.py` 的解析边界（另有 `--subset-fonts`：装了 fontTools 与 brotli 时测字形保留、确定性与体积，未装时跳过）：引号与大小写、`src =`、注释与 `<!-->`、`textarea` 与脚本里的字符串、`@import` 的 layer / supports / media、CSS 与 `style=""` 里的 `url()` / `image-set()`、`srcset`、脚本顺序与转义、幂等、拒绝远程与缺失文件 | 不到 1 s（25 个用例，只用标准库） | 只写系统临时目录 |
| `tests/build_test.mjs` | `node --test tests/build_test.mjs` | `skills/html-style/scripts/build.mjs`：`html-style:` 前缀、引导脚本、TeX → MathML、目录生成、各项拒绝条件（拒绝时什么都不写）、`--check` 新鲜度、`--no-fonts` | 约 2 s | 系统临时目录 |
| `tests/depth_test.mjs` | `node --test tests/depth_test.mjs` | Layered reading 的 `depth`：两个开关同步、切换时阅读线上的块不动、收起提示与就地展开、链接与地址打开被收起的层、打印全显示 | 约 3 s | 系统临时目录 |
| `tests/datafill_test.py` | `python3 tests/datafill_test.py` | `skills/html-style/scripts/datafill.py`：各种格式、`value=`/`datetime=` 属性、`data-html` 块、错误一并报出且不写文件、`--check` 与 `--list` | < 1 s | 系统临时目录 |
| `tests/pagelib_test.py` | `python3 tests/pagelib_test.py` | `skills/html-style/scripts/pagelib.py`：选择器、文本与行号、容错、统一报告格式 | < 1 s | 无 |
| `skills/html-style/scripts/run_browser.mjs` | `npm run check:browser --prefix skills/html-style` 或 `node skills/html-style/scripts/run_browser.mjs`（`--files` 用当前目录的相对路径，`--out` 改截图目录） | 每个示例页在真实 Chromium 里：溢出、控制台、axe、无 JS、键盘、减少动态、打印 | 约 3 min（9 页） | `tests/results.json`、`tests/results.md`；截图只进 `tmp/tests/`（不入库） |
| `tests/audit.mjs` | `node tests/audit.mjs [--only data,dismiss,print,race,export]` | 把共享层推到曾经出错的状态再断言：退化数据画图、拖动不误关浮层、浮层开着时打印、动画被打断与全局暂停、单文件导出断网打开 | 约 2 min（76 项） | 只写 `tmp/audit/`（导出物、PDF、`audit.json`） |

退出码：0 = 通过，1 = 有失败（`check.py` 只有 error 级才算失败，`--strict` 时警告也算），2 = 用法或环境错误。

## 准备

- Python 3.8+，只用标准库；Node ≥ 22.12（`@axe-core/playwright` 的要求）。
- 浏览器测试依赖：在 `skills/html-style` 下运行 `npm ci` 装回 `skills/html-style/node_modules`（playwright、@axe-core/playwright），`npx playwright install chromium` 安装浏览器。
- Linux 上若 Chromium 启动报缺共享库，用 `npx playwright install-deps chromium`（需要 root）或系统包管理器补齐；无 root 时可以把缺失的 `.so` 解包到本地目录，再用 `LD_LIBRARY_PATH` 指过去。
- `motion-lab` 的新鲜度检查要用 `node`；没有 node 时该项记为 skipped 并给出警告。

## `skills/html-style/scripts/check.py`

```sh
python3 skills/html-style/scripts/check.py                 # 全部规则 + 构建新鲜度，打印摘要
python3 skills/html-style/scripts/check.py --no-builds     # 只做静态检查
python3 skills/html-style/scripts/check.py --verbose       # 列出每一条发现（默认每条规则只列前 4 条）
python3 skills/html-style/scripts/check.py --json out.json # 机器可读结果；--json 不带文件名时输出到 stdout
python3 skills/html-style/scripts/check.py --strict        # 警告也算失败
```

范围：共享 CSS（`skills/html-style/assets/css/**`）、每个构建后的示例页（`examples/**/*.html`，不含 `*.src.html`）的 `<style>`、`style=""` 与内联脚本、运行时 JS（`skills/html-style/assets/js/*.js`、`examples/*/*.js`）、全部 Markdown。跳过 `tmp/`、`node_modules/`、`.git/`、`__pycache__/`。`skills/html-style/assets/css/tokens.css` 是唯一允许写原始值的地方。

| 规则 | 级别 | 检查什么 | 为什么是这个级别 |
|---|---|---|---|
| `tokens/single-source` | error | tokens.css 之外声明了 token 名（tokens.css 里已有的名字，或其命名空间 `--color-*`、`--space-*`、`--text-*` …） | 同一个值有两个来源，主题与文档就会分叉 |
| `tokens/component-local` | 共享 CSS error，页面 warning | 局部自定义属性不是 `--hs-*` | 共享层必须守规则 3；页面局部变量（如教程页的 `--tok-*`）不会泄漏到别处，只提示命名。`--i`、`--x`、`--y` 是文档写明的作者/运行时输入，放行 |
| `tokens/primitive-private` | error | tokens.css 之外出现 `--scheme-`、`--palette-`、`--hue-`、`--data-cat-`、`--data-cool-`、`--shadow-ink-`、`--scrim-`（CSS、`style=`、运行时 JS、内联脚本；注释不算） | 原语层一旦被引用就无法再改色 |
| `color/raw` | error | hex、`rgb()`、`hsl()`、`hwb()`、`lab()`、`lch()`、`oklab()`、`oklch()`、`color()`、148 个命名色 | 原始颜色不会随主题切换。`transparent`、`currentColor` 与系统色（`Canvas`、`Highlight` …）会随读者设置变化，放行；`mask` 只用透明度，放行 |
| `color/svg-attr` | warning | 页面 SVG 的 `fill`、`stroke`、`stop-color` 等属性写了原始颜色 | 生成图形应当用 `.ch-*` 类或 `currentColor`；属性值不一定渲染成可见颜色，交给人判断 |
| `motion/raw-duration`、`motion/raw-easing` | error | `ms`/`s` 字面量（`0s` 放行）、`cubic-bezier()`、`linear()` | 时长与曲线由 token 统一，减少动态时才能整体改写 |
| `layout/breakpoint` | error | `@media`（含 `<link media>`）只用 480 / 768 / 1024 / 1200 / 1440 px；`max-width` 必须是 x.98；高度查询为 warning | 断点集合固定，`max-width: 768px` 与 `min-width: 768px` 会在 768 处重叠 |
| `type/font-size` | px error；rem / `clamp()` warning；`var()` 回退里的 px warning | `font-size` 与 `font` 简写里的字面长度 | px 无视读者的浏览器字号设置（WCAG 1.4.4），算错误；rem 会随读者设置缩放，只是绕开了 `--text-*` 字阶，列为待清理；SVG 文字以用户单位缩放，`var(--hs-fs, 12px)` 这类回退列为警告；em / % 放行 |
| `layout/z-index` | ≥ `--z-sticky`（从 tokens.css 读，现为 20）error；更小 warning | 字面量 `z-index`（0、-1、auto 与 `var()`/`calc()` 放行） | 大数会越过页眉、浮层、模态等全局层；小数只排同一层叠上下文里的先后，建议改成 `var(--z-raised)` |
| `css/page-layer` | error | 页面每个 `<style>` 恰好是一个 `@layer page { … }` | 不在层里的页面 CSS 会压过 utilities 与 print 层 |
| `offline/resources`、`offline/js-api` | error | 远程运行时资源、`type="module"`、无 `defer` 的外部脚本；运行时 JS 里的 `fetch(`、`import(`、`XMLHttpRequest`、`importScripts`、`WebSocket`、`EventSource` | 页面必须从 `file://` 离线打开 |
| `links/missing` | error | HTML 的 `href`/`src`/`srcset`/`poster`、CSS 的 `url()`/`@import`、Markdown 链接与图片，相对路径都要指向存在的文件；`/` 开头的绝对路径也算错 | 断链；模板 `skills/html-style/assets/templates/page.html` 的路径相对自身所在目录解析，可直接打开预览 |
| `links/outside-repo` | warning | 相对链接走出了仓库 | 单独克隆 html-style 时会断 |
| `links/section` | error | Markdown 链接后紧跟的 `「节名」` 或 `§N`，以及不带链接的 `content-system 「节名」`，要对得上目标文件里的标题（节名与标题全等，或与标题中冒号、括号、空格前后的部分相等） | 按节号引用在插入新节后会悄悄指错；按节名引用可以机器核对 |
| `links/fragment` | error（Markdown 标题 slug：warning） | 页内 `#id`、`页面.html#id`、`data-hs-open="#id"` 必须有对应 id | Markdown 的 slug 规则依渲染器而定，只给警告 |
| `html/duplicate-id` | error | 一页内重复 id | 锚点与 ARIA 引用会指错 |
| `html/idref` | warning | `aria-labelledby`、`aria-describedby`、`aria-controls`、`for`、`headers` … 指向的 id 不在静态 HTML 里 | 部分目标由 JS 运行时生成，静态检查无法区分 |
| `build/placeholder` | error | 构建页残留 `{{…}}`、`[[name]]`、未配对的 `<!--@…-->` / `<!--x:…-->` | 成对的生成区标记（motion-lab 的 `<!--@gen:…-->`、interaction-lab 的 `<!--x:…-->`）放行；`[[1, 2]]` 这类 JSON 不会误报 |
| `build/fresh` | error | 见下 | 页面与生成它的源不一致，就不能说“数字来自脚本” |
| `version/consistent` | error | `SKILL.md` 的 `metadata.version`、`package.json` 的 `version`、`CHANGELOG.md` 顶部条目与 `HtmlStyle.version` 四处一致（`--root` 模式核对 `SKILL.md` 的 `metadata.version` 存在） | 避免多处版本号漂移 |
| `version/restraint` | error | 正文与页面文本不出现产品版本号（工具、依赖与标准版本号除外） | 版本号只留在清单与变更记录里 |
| `release/private-name`、`release/local-path`、`release/process`、`release/skill-conflict` | error | 核对私有禁用词表（`skills/html-style/scripts/release-denylist.txt`）、本机绝对路径、过程残留与修改叙述，以及目录树内重复的 `SKILL.md` | 保证公开仓库与独立分发卫生 |
| `budget/bytes` | info | CSS、JS、字体、每页 HTML 的字节数与 gzip -9 | 只报告；仓库 `docs/research/engineering-research.md` §5.4 的建议初值（core 4–8 KB、模块 ≤ 6 KB）未强制 |

**构建新鲜度**（`build/fresh`）：对 `examples/` 下每个目录运行它自己的只读检查，并行、单项限时 600 s。

| 页面 | 命令 | 依赖与处理 |
|---|---|---|
| flagship、essay、paper-notes | `python3 examples/<页>/build.py --check` | 只读本目录的源与数据，确定性 |
| stress | 同上 | 还读 `skills/html-style/assets/css/tokens.css` 与共享 CSS 的行号：共享层一改就会显示“过期”，这是真的过期（页面引用的行号已经变了）。`measure.json` 是浏览器测量的快照，检查只核对“页面 = 快照 + 源”，不重测 |
| review | 同上 | `data.json` 由 `compute.py` 静态解析仓库文件生成、`measure.json` 来自浏览器，构建检查只核对页面与当前快照一致 |
| tutorial | `python3 examples/tutorial/build.py --check` | 构建会真的运行页面上的每条命令，所以在临时副本里构建，仓库里什么都不写；两处每次运行都会变的值在比较前两边同样归一：unittest 的耗时（`Ran N tests in X.XXXs`）与构建日期。Python 版本与平台是输出的一部分，换解释器会报过期，并提示两边的版本 |
| interaction-lab | `python3 examples/interaction-lab/extract.py --check` | 页面原有 |
| motion-lab | `node examples/motion-lab/build.mjs --check` | 页面原有 |
| hub 及以后新增的页 | 目录里有带 `--check` 的 `build.py` / `extract.py` / `build.mjs` 就自动纳入；没有 `--check` 记为 skipped + warning | |
| `skills/html-style/references/design/tokens.md` | `python3 skills/html-style/scripts/gen_token_catalog.py --check` | 文件存在时纳入 |
| flagship `data.json`、paper-notes `experiment.json` | 重跑 `compute.py` / `experiment.py`，stdout 必须与入库文件逐字节相同 | 两个脚本声明无时钟、无文件 I/O，只写 stdout |


## `skills/html-style/scripts/run_browser.mjs`

```sh
npm run check:browser --prefix skills/html-style                           # 全部示例页 + examples/index.html（存在时）
node skills/html-style/scripts/run_browser.mjs --pages essay,review        # 只测几页（结果写 tmp/tests/results-partial.*）
node skills/html-style/scripts/run_browser.mjs --files path/a.html         # 测任意页面，例如新页面或测试夹具
node skills/html-style/scripts/run_browser.mjs --no-shots --full --timeout 200
```

一个浏览器、逐页逐步执行，每步单独限时（默认 150 s）；某步失败或超时只记入该页，继续下一步；浏览器崩溃会重启。每页：

| 步骤 | 配置 | 判定 |
|---|---|---|
| 渲染 | 浅色 1440 / 1280 / 768 / 390，深色 1280 / 1440 / 390，减少动态 1440 / 390；字体就绪后再等 0.8 s | `scrollWidth > clientWidth` 即失败，并列出造成溢出的最内层元素及其所在块（包括文字或伪元素越界）；控制台 error、pageerror、失败请求、`[html-style]` 开头的警告（共享层自己的报错）都算失败；其他控制台警告只提示。浅色 1440 与 390 另查内容：没加载出来的图片、残留的 `data-tex`、可见文字里的 TeX 命令或 `$…$`、Markdown 的 `**粗体**`、链接与标题语法都算失败（代码、终端、数学、表单字段除外）；渲染字号小于 12px（`--text-2xs` 下限）的文字只提示，上下标与脚注号除外 |
| axe | 1280 与 390 × 浅色与深色；标签 `wcag2a wcag2aa wcag21a wcag21aa wcag22aa` | 任何 violation 即失败；incomplete 只记录规则名，交人工。`target-size`（2.5.8）在 axe 4.14 默认关闭，按标签选择时会运行（已用夹具验证）。axe 在 `file://` 下预读样式表会被 CORS 拦截，这部分控制台噪声单独计数，不算页面错误 |
| 无 JS | `javaScriptEnabled: false`，1440 与 390 | `<main>` 至少 200 字且有 `h1`；带文字的元素透明度 < 0.05 即失败（motion.css 的预隐藏状态只在 `hs-motion.js` 加上 `.hs-motion-ready` 后生效，没有 JS 时不应出现）；`visibility: hidden` 是结构状态（如重排列表首项的“上移”），只列出；溢出与错误照常判定 |
| 键盘 | 1280 浅色 | 第一次 Tab 到达跳转链接且它滑入视口；Ctrl/⌘+K 打开命令菜单且焦点在里面；Esc 关闭后焦点回到打开前的位置 |
| 减少动态 | 两个 reduced 配置 | `data-motion-state` 为 `reduce`；`document.getAnimations()` 里没有运行中的无限动画。唯一例外是 `aria-busy` 按钮的旋转指示：动效文档规定它在减少动态时放慢为 4 倍周期、继续转动（它是唯一的进度提示），因此只列为提示 |
| 打印 | 视口宽 = A4 宽 210 mm 减去 `print.css` 里 `@page` 的左右边距（现为 178 mm ≈ 673 px），模拟 print 媒体并派发 `beforeprint` | 文档横向溢出即失败；比页面还宽的滚动容器（纸上会被裁掉）只提示 |

`tests/results.json`（入库）记录环境（Chromium、Playwright、axe-core、Node、平台）、每页每步的原始数值与判定；`tests/results.md` 是一张表加每页的失败清单。路径一律相对仓库，不含本机绝对路径。

## `tests/audit.mjs`

页面矩阵（`run_browser.mjs`）只是把页面打开再看；这里把共享层逼到曾经出错的状态，再断言那里必须成立的事。五组，每组可以单独跑（`--only race,print`）：

| 组 | 做什么 | 判定 |
|---|---|---|
| `data` | 在一个空页面上用 `HtmlStyle.chart` 画 21 组退化输入（常数、全零、单点、空数据、无系列、`null` / `undefined` / `NaN` 缺口、带缺口的面积、常数区间带、`±Infinity`、全零柱与零高堆叠、从 10⁻¹² 到 10¹⁵、10⁶ 附近差 10⁻¹⁰、x 跨度 10⁻⁷、显式相同端点、热图常数 / 空洞 / 空表），先首绘，再从普通数据 `update()` 补间过去 | 首绘、补间中途（120 ms）与结束后，SVG 属性和数据表都没有 `NaN` / `Infinity` / `undefined`；无控制台错误；单例 5 s 内返回（死循环即失败） |
| `dismiss` | 灯箱、抽屉、命令菜单：平移放大后的图、短拖、从图上拖到空白或工具栏松开、在空白上拖、滑动切图、在输入框拖选后松开在遮罩上；对照组：单击空白 / 遮罩、单击图片、Esc | 拖动一律不关闭；单击内容以外关闭，单击内容本身不关闭 |
| `print` | 灯箱、模态框、抽屉、命令菜单、脚注预览分别打开后，用 `page.pdf()` 导出并切到 print 媒体；两个轮播在 A4 宽度下打印 | 纸面上没有任何 `dialog` / `[popover]` / `::backdrop`；PDF 页数与什么都没打开时相同；轮播每一项都完整出现、不横滚 |
| `race` | `HtmlStyle.tween` 与 `roll` 进行中切到减少动态；动效实验台的分段柱状图 60 ms 间隔连切 5 次、在两段之间切到减少动态；三维视图自转时切减少动态、开全局暂停、再关掉；每页打开全局暂停 | 补间立即到终值且 `done` 只调用一次；连切后几何与刻度等于最后一组数据的静态结果；切换后再无任何属性变化；自转立即停止且不会自己恢复；暂停时没有无限循环动画（`aria-busy` 忙碌旋转除外）、没有 canvas 在重绘 |
| `export` | 对每个示例页运行 `skills/html-style/scripts/export.py`（随笔另加 `--no-fonts`），在屏蔽除导出文件本身以外所有请求的浏览器里打开，与原页对比 | 0 控制台错误、0 外部请求、0 本地文件请求；挂载的 `data-hs` 数、已加载字体、页面高度与原页相同（`--no-fonts` 只要求不加载随附字体）；没有破图；⌘K 能打开命令菜单 |

结果写在 `tmp/audit/audit.json`（不入库）。

## 不能证明什么

- **只有 Chromium**。Safari（WebKit）与 Firefox 没测；依赖较新特性（如 `interpolate-size`、`::details-content`、滚动驱动动画）的效果在别的引擎上可能走回退路径，回退是否好看没有被验证。
- **不是辅助技术测试**。axe 只覆盖能自动判定的一部分 WCAG 问题（其文档自称平均约 57%，见仓库 `docs/research/engineering-research.md` F2）；VoiceOver、NVDA、TalkBack 的朗读顺序、播报内容与可用性必须人工测。incomplete 里的对比度（渐变、图片背景、半透明）也要人看。
- **不是真实设备**。没有触屏手势、真实 DPR、移动浏览器工具栏、系统字号放大；最窄只测 390 px，WCAG 1.4.10 要求的 320 px 重排与 200%/400% 缩放没有测。
- **不是真实打印**。`run_browser.mjs` 模拟的是 print 媒体下的单一视口，没有分页；`audit.mjs` 另用 Chromium 的 `page.pdf()` 导出并数页数，有分页与 `@page` 边距，但仍只是这一个引擎的 PDF 输出：没有浏览器打印对话框里的“缩放以适合”、页眉页脚设置，也没有真实打印机。
- **不是视觉评审**。截图在 `tmp/tests/`，排版、网格、图注距离和动效好不好，只能看图判断。深入交互只覆盖 audit.mjs 列出的那些状态；其余拖动、滑块、播放组合靠实验台页面手动试。
- `check.py` 用正则和轻量解析读 CSS/HTML：JS 运行时写入的内联样式、JS 里的颜色与时长数字、JS 字符串里的链接都不检查；构建新鲜度只证明“页面 = 当前源 + 入库数据”，不证明数据本身正确。
