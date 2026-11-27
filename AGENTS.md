# html-skills 维护约定

本仓库是 html-* 技能家族唯一的 Git 仓库：一个视觉底座（`html-style`）加按读者任务划分的领域技能（当前公开 `html-paper`）。所有修改、测试、审计与优化都在这里完成；不建嵌套仓库或子模块。

## 技能与边界

各技能面向的读者任务与交付见 [README.md](README.md)「技能」，那张表是唯一的清单；新增或调整技能时改那里。划分原则：选技能看读者读完要做的动作，不看材料类型；现有领域技能都不覆盖的页面直接用 html-style 的构图。

**依赖只有一个方向**：领域技能都依赖同级目录的 `html-style`，彼此不依赖；`html-style` 不依赖它们。领域技能可以在“不适用时改用谁”里提到兄弟技能，但不读取、不链接兄弟技能的文件来完成自己的工作。`html-style` 自己的页面、样式与脚本在运行时不引用本目录之外的文件，也不加载网络资源。

## 每类规则只有一个权威来源

| 规则 | 唯一来源 | 其他地方怎么做 |
|---|---|---|
| 颜色、字号、间距、圆角、动效时长与曲线等数值 | `skills/html-style/assets/css/tokens.css` | 只引用语义 token；组件局部变量叫 `--hs-*` 且只引用语义 token；领域技能不带 CSS 文件 |
| 共享样式与运行时行为 | `skills/html-style/assets/css/`（入口 `html-style.css` 声明层序）、`skills/html-style/assets/js/`（核心 `html-style.js` + 可选经典模块） | 页面用 `data-hs="名称"` 挂载；领域技能不重写共享样式与行为 |
| 组件、Pattern、构图、动效、交互、设计规范 | `skills/html-style/references/`（`design/`、`components/`、`layouts.md`、`patterns.md`、`motion.md`、`interaction.md`） | 领域技能写“用哪个组件表达哪部分内容”，不重写组件的样式与行为 |
| 讲解写作与证据纪律：读者动作、取材、论断与证据、数字、图的来路、来源、文字、推导深度、工作文件与交付 | `skills/html-style/references/content-system.md` | 领域技能只写本领域特有的方法，链接到它；引用某一节写节名，如 `content-system 「取材」`，不写节号（`check.py` 的 `links/section` 核对节名） |
| 构建（`html-style:` 前缀、引导脚本、TeX → MathML、目录、校验、单文件内联） | `skills/html-style/scripts/build.mjs`（内联由 `export.py` 完成） | 领域技能不重写构建；可以有调用 `build.mjs` 的编排脚本（如 `html-paper` 的 `build_paper.py`） |
| 源码规则、链接、发布卫生、示例新鲜度 | `skills/html-style/scripts/check.py`（`--root` 检查领域技能） | 领域技能不另写同类检查 |
| 浏览器检查（溢出、axe、无 JS、键盘、减少动态、打印、坏图、残留标记） | `skills/html-style/scripts/run_browser.mjs --files` | — |
| 领域结构检查（某类页面必须有哪些部分、部分之间的一致性） | 各领域技能的 `scripts/lint.py`，共用 `skills/html-style/scripts/pagelib.py` | 不复制 pagelib |
| 本领域的方法（读论文、讲课） | 各领域技能的 `SKILL.md` 与 `references/` | — |

## 技能目录约定

```text
skills/html-<名>/
  SKILL.md              入口：定位、何时用 / 何时改用别的技能、输入、工作流与出口判据、命令、Gotchas、文件索引
  README.md             简洁的人类入口说明
  LICENSE               与仓库根目录相同
  references/           按需加载的规范或领域方法；领域技能不重复 content-system 与 html-style 文档
  assets/               页面模板（带 data-template，删掉后能直接构建）；html-style 另含自包含 css/、js/、fonts/
  scripts/              构建、校验或领域工具（领域技能包含 lint.py）
  examples/<名>/        领域技能放一个真实、小而通用的示例：index.src.html → index.html，数字来自同目录脚本（html-style 的大型展示站放在仓库根 examples/）
  agents/openai.yaml    Agent 界面元数据与调用策略
```

- `SKILL.md` 里有 `## Gotchas`：实际踩过、凭常识会做错的事，一条一个具体纠正（不是泛泛的“注意质量”）。代理犯错被纠正之后，把纠正写进这里。
- 源文件一律 `*.src.html`：`<head>` 里 `<meta charset>` 之后、任何样式与脚本之前写 `<script data-hs-boot></script>`；资源写 `html-style:assets/...`；公式写 `data-tex`；目录写 `<ol data-toc>`。成品由 `node skills/html-style/scripts/build.mjs X.src.html X.html` 生成，入库，`check.py --root` 核对新鲜度。
- 页面局部样式只放一个 `<style>@layer page { … }</style>`，值只用 token；不写原始颜色、px 字号、毫秒时长。
- 生成页先改源，再重建；不要直接改生成结果。`skills/html-style/references/design/tokens.md` 的目录表由 `python3 skills/html-style/scripts/gen_token_catalog.py --write` 生成。
- 示例里的数字来自随示例交付、实际运行过的脚本（输出 JSON），用 html-style 的 `datafill.py` 写进源文件（`data-value`、`data-html`、`data-check`），或可核对的引用；示意值标“示例 / 假设值”。数据脚本命名为 `build.py`、`capture.py` 或 `compute.py` 并提供 `--check`，`check.py --root` 就会把它们纳入新鲜度检查；依赖运行环境的测量（如浏览器实测）存成带环境说明的快照，不进 `--check`。
- 脚本找 html-style：环境变量 `HTML_STYLE_ROOT`，否则取本技能目录的同级 `html-style`。
- 示例是演示，不是交付物仓库：具体课程、论文、项目的完整成品与原始素材放在材料所属项目里，不进技能目录。

## 验证

```sh
(cd skills/html-style && npm ci && npx playwright install chromium) # 一次；以下命令都在仓库根目录运行
node skills/html-style/scripts/build.mjs <src> <out>                 # 构建示例
python3 skills/html-style/scripts/check.py                           # 底座 + 仓库根 examples/：0 error
python3 skills/html-style/scripts/check.py --root skills/<领域>       # 领域技能：0 error
python3 skills/<领域>/scripts/lint.py <示例成品或源>                    # 领域结构：0 error
python3 tests/export_test.py                                         # 单文件导出边界用例
node --test tests/build_test.mjs                                     # build.mjs 单元测试
python3 tests/pagelib_test.py                                        # pagelib.py 单元测试
python3 tests/datafill_test.py                                       # datafill.py 单元测试
node --test tests/depth_test.mjs                                     # 分层阅读 Chromium 测试
node skills/html-style/scripts/run_browser.mjs --files <成品,...> --out tmp/shots   # 真实 Chromium，然后亲自看截图
node tests/audit.mjs                                                 # 改了共享 JS 或浮层/打印/动效 CSS 时运行对抗性审计
python3 scripts/check_repo.py [--browser]                            # 全仓：结构、边界、重复、链接、卫生、独立验证、--help，并依次跑以上检查
python3 scripts/check_repo.py --self-test                            # 在副本里给每条结构规则埋缺陷（不含 gate），确认都能抓到
```

`.github/workflows/check.yml` 在推送与合并请求时跑同样的检查（先跑 `--self-test`）。

报告里只写实际执行过的检查，区分“已验证”与“未覆盖”（Safari / Firefox、读屏软件、真机、真实打印机目前都未覆盖）。

## 跨技能修改

- **改底座**（`assets/`、`scripts/build.mjs`、`scripts/export.py`、`scripts/check.py`、`scripts/pagelib.py`、`references/content-system.md`）：先跑 html-style 自己的全部检查、单元测试与审计，再对每个领域技能重建示例、跑 `check.py --root`、`lint.py` 与浏览器检查。文档与代码保持同步；破坏性改动（改名、删除 token 或类名）按 `skills/html-style/references/design/evolution.md` 先经过别名期，并在同一次提交里更新所有领域技能。
- **改领域技能**：只动它自己的目录；需要底座新增能力时，先在页面局部实验，第二个领域也要用时再晋升到 html-style（`evolution.md`）。
- **版本**：html-style 的版本写在 `skills/html-style/SKILL.md` metadata、`skills/html-style/package.json`、仓库根 `CHANGELOG.md` 与 `HtmlStyle.version`（`check.py` 核对四处一致，并禁止产品版本号出现在正文文档）；领域技能只写 `SKILL.md` 的 `metadata.version`（加引号，规范要求字符串）。改底座的提交说明写清对哪些领域技能复验过。

## 卫生

- 临时文件放 `tmp/<任务>/`（任何层级的 `tmp/`、`node_modules/` 都被忽略）；`tmp/` 里不放名为 `SKILL.md` 的文件。
- 仓库里不写个人绝对路径、账号、私有域名、私有项目名或个人开发过程记录（`check.py` 的发布卫生规则逐词核对 `scripts/release-denylist.txt`），不留调试输出、过程记录或带轮次编号的工作痕迹（`check.py` 的 `release/process` 规则核对）。
- 文档描述系统现在的样子，不写修改过程；已知问题写成“已知缺口”。
- 提交在仓库根目录进行，不改 git 配置；提交说明写做了什么、为什么、实际验证了什么。
