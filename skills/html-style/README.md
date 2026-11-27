# html-style

一个**离线优先、单文件可读**的 HTML 设计系统与独立 Agent Skill（同时也是 `html-skills` 仓库中 `html-paper` 等领域技能的视觉与工程底座）。

同一套语义 token 统摄颜色、字体声部、通道布局、动效与交互语法，但**不统一页面结构**：长文随笔、研究构想、技术教程、工程文档、数据报告、项目复盘、可探索解释与实验台各按读者动作选择构图，构建为单文件后断网双击即可打开。

- **Agent 入口、硬规则与工作流**：[SKILL.md](SKILL.md)
- **可独立打开的起步模板**：[assets/templates/page.html](assets/templates/page.html)（构建源文件：[page.src.html](assets/templates/page.src.html)）
- **组件总索引**：[references/components/index.md](references/components/index.md)
- **许可与字体声明**：[LICENSE](LICENSE)（MIT）与 [NOTICE.md](NOTICE.md)（SIL OFL 1.1）

## 核心特性

| 维度 | 设计与实现 |
|---|---|
| **单源主题** | 基于 Material HCT（hue 315）与 CSS `light-dark()`；主题只切换 `color-scheme`，支持局部夜色岛屿（可操作发光板 `.hs-plate--lit`、终端、灯箱） |
| **十层 CSS 架构** | `tokens → reset → base → layout → components → patterns → motion → page → utilities → print`；单入口 `assets/css/html-style.css`，页面局部只写 `@layer page` |
| **按需经典脚本** | 核心 `html-style.js` + 8 个可选经典 `defer` 模块（29 个 `data-hs` 注册名），零打包器、零 ESM、零 `fetch()`，`file://` 下完整运行 |
| **内容优先与无障碍** | 无 JS、打印、减少动态下内容均完整可读；WCAG 2.2 AA 颜色对对比度（`scripts/contrast.py` 可复算）；键盘路径、焦点返回与读屏播报内建 |
| **中英双语排印** | 随附 Outfit / Newsreader / JetBrains Mono 可变字体（OFL），中文用系统黑体/宋体，行长区分默认 36em、中文 40em 与长文/文档外壳 44em |
| **单文件离线构建** | `scripts/build.mjs` 一键完成引导脚本注入、KaTeX → MathML Core（保留 TeX `<annotation>`）、目录生成、静态校验与 CSS/JS/字体/图片内联 |
| **按节渐进披露** | `scripts/section.py` 按标题切片读取 `references/`，让 Agent 只加载当前任务命中的设计规范 |

## 快速开始（独立使用）

本目录可以完全独立地复制或安装到任意项目中，不依赖父仓库或网络资源。以下命令在本目录内执行：

```sh
# 1. 安装构建依赖（KaTeX 与 parse5；仅需执行一次）
npm ci --omit=dev --no-audit --no-fund

# 2. 复制模板编写 X.src.html（写完删掉 body 上的 data-template），再构建单文件离线页
mkdir -p tmp
sed 's/<body data-template>/<body>/' assets/templates/page.src.html > tmp/demo.src.html
node scripts/build.mjs tmp/demo.src.html tmp/demo.html

# 3. 静态质量门（源码规则、链接、发布卫生与版本一致性）
python3 scripts/check.py
```

需要真实 Chromium 矩阵验收（1440 / 1280 / 768 / 390、深浅色、减少动态、无 JS、键盘、axe WCAG 2.2 AA、打印）时：

```sh
npm ci && npx playwright install chromium
node scripts/run_browser.mjs --files tmp/demo.html --out tmp/shots
```

其他常用工具命令：

```sh
python3 scripts/datafill.py X.src.html data.json                  # 将脚本产出的 JSON 数字回填进源文件
python3 scripts/export.py page.html out.html                      # 将已有的本地静态页内联为单文件
python3 scripts/section.py references/layouts.md "判定表"          # 按节读取规范文档
python3 scripts/gen_token_catalog.py --write                      # 根据 tokens.css 更新 references/design/tokens.md
python3 scripts/contrast.py --verify references/design/color.md   # 核对 color.md 全部颜色对对比度
```

## 目录结构

```text
SKILL.md                  Agent 入口：硬规则、按任务路由表、规划-构建-审视工作流、Gotchas
agents/openai.yaml        Agent 界面元数据与隐式调用策略
assets/
  css/                    tokens.css、单入口 html-style.css、base/、layout/、components/（8 族）、patterns/、motion/、utilities.css、print.css
  js/                     核心 html-style.js + 8 个可选经典模块（navigation / reading / motion / data / code / media / feedback / spatial）
  fonts/                  随附拉丁可变字体（SIL OFL 1.1）与各自许可文件
  templates/              page.src.html（构建源文件）与 page.html（可离线直开的静态模板）
references/
  content-system.md       讲解写作与证据纪律（读者动作、取材、论断、数字、来源、推导深度）
  design/                 philosophy.md、color.md、typography.md、layout.md、graphics-media.md、tokens.md、evolution.md
  components/             index.md 总索引 + 8 个组件族速查与规范
  layouts.md              L1–L10 构图配置与场景判定表
  patterns.md             高阶阅读与交互组合模式
  motion.md               L0–L5 动效级别、门控模型与减少动态矩阵
  interaction.md          控件状态模型、键盘映射与焦点规则
scripts/                  build.mjs、export.py、datafill.py、section.py、pagelib.py、check.py、run_browser.mjs、gen_token_catalog.py、contrast.py、tokenlib.py
package.json              构建依赖（katex、parse5）与浏览器验收开发依赖（playwright、@axe-core/playwright）
LICENSE / NOTICE.md       代码与文档为 MIT，随附字体为 SIL OFL 1.1
```

## 与完整仓库的关系

在完整的 `html-skills` 仓库中，父目录额外提供多页面展示站（`examples/`）、单元测试与对抗性审计（`tests/`）、领域技能（如 `skills/html-paper/`）、变更日志（`CHANGELOG.md`）以及设计调研笔记（`docs/research/`）。依赖方向始终单一：领域技能依赖 `html-style`，`html-style` 不依赖它们，运行时也绝不引用本目录之外的文件或网络资源。
