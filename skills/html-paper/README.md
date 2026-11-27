# html-paper

为单篇研究论文制作**可离线双击打开的三层 HTML 精读页**与**确定性提取的分享文字稿（`talk.md`）**。既可作为独立 Agent Skill 直接使用，也可无侵入地嵌入多产物论文工作流（如与双语阅读版、Beamer 幻灯片、讲稿视频共用源码与原图库）。

`html-paper` 遵循开放的 [Agent Skills](https://agentskills.io/) 规范，兼容 Claude Code、OpenAI Codex、Cursor 与 Antigravity 等支持 `SKILL.md` 的环境。视觉系统、编辑/研究/数据组件、TeX → MathML Core 渲染、单文件内联与 Chromium 质量门全部复用同级底座技能 `html-style`；本目录保持单向依赖，不包含重复的 CSS、字体或构建器。

## 工作流

```text
  独立模式：arXiv / DOI / 本地 PDF & TeX        复用模式：上游 paper_src/ + PDF + 共享原图库
                    │                                              │
                    ▼                                              ▼
      fetch_source.py（抓包 + 原图计划）         fetch_source.py --init-manifest --figures-dir
                    └──────────────────────┬───────────────────────┘
                                           ▼
                   精读与论断—证据表（reading.md）→ 编写 index.src.html（page.md）
                                           │
                                           ▼
                   build_paper.py <dir>（build.mjs 单文件 + lint.py + talk.py）
                                           │
                                           ▼
                   run_browser.mjs（Chromium 多视口 / 深浅色 / 无 JS / axe / 打印）
```

## 核心特性

- **六层多源取材与证据隔离**（[references/intake.md](references/intake.md)）：依次核查跨版本 TeX / PDF → 官方项目页与代码—论文一致性 → 同行评审与 Rebuttal → 作者解读 → 社区复现与技术报道（严格隔离为语境）→ 原图来源与许可；自动展开摘要内 `\input`，并拒绝覆写外部目录的异构 `source.json` / `figure-plan.json`。
- **三层零复述阅读架构**（[references/page.md](references/page.md)）：页内一键切换 **略读**（主线导语、主图、核心结果、警示、局限与时间线）、**通读**（原文摘录与解读、公式、设置、消融、预测卡、评审与写作矩阵）与 **细读**（推导、手算例题、代码核查与非重叠审稿质询）；无 JS 与打印时三层自动完整呈现。
- **四维正交现代讨论框架**（[references/reading.md](references/reading.md)）：
  - `4.1 贡献边界与可复现性`：有效性威胁（主线层）+ REFORMS（*Science Advances* 2024）核查矩阵
  - `4.2 创新模式与审稿评估`：ResearchStudio-Idea（2026，含表 7 统计与 `PC vs Society` 判定）+ NLPeer / NeurIPS–ICLR 维度 + 审稿质询
  - `4.3 叙事结构与写作分析`：*Troubling Trends*（2018/2019）+ RIGOURATE（ACL 2026）+ ML Communication Norms（*TMLR* 2026）
  - `4.4 研究脉络与后续演进`：SciCite（NAACL-HLT 2019），历史时间线与瓶颈—改进对照表互斥互补
- **页面即讲稿的单一事实源**：`scripts/talk.py` 从页面导语、局限要点、完整评审与 `PC vs Society` 槽位及时间线正文确定性提取 `talk.md`（支持中/英文页），可直接作为口述讲稿或下游幻灯片选材底稿。
- **零第三方 Python 依赖 + 离线单文件**：脚本仅用 Python 3.8+ 标准库；单文件 HTML 内联 CSS、JS、MathML Core、轻量拉丁字体与原图（含相对路径共享图库），内置灯箱放大，断网双击可读。

## 安装与环境要求

将 `html-paper` 与同级底座 `html-style` 放在同一技能目录（软链接或复制均可，或通过 `HTML_STYLE_ROOT` 指定底座路径）：

```text
<skills-dir>/
  html-style/    # 视觉底座、单文件构建器与浏览器门禁（必需）
  html-paper/    # 本技能
```

| 平台 / 场景 | 推荐目录 |
|---|---|
| Claude Code | `~/.claude/skills/` 或项目内 `.claude/skills/` |
| OpenAI Codex | `~/.codex/skills/` 或项目内 `.codex/skills/` |
| Cursor / 通用项目集成 | `~/.cursor/skills/` 或项目内 `.agents/skills/`（或配合 `HTML_STYLE_ROOT`） |

**运行时依赖**：
- **Python 3.8+**：运行本技能全部脚本（可选 `--subset-fonts` 另需 `fonttools` 与 `brotli`）。
- **Node.js ≥ 22.12**：在 `html-style/` 安装一次构建依赖（KaTeX 与 parse5，约 6 MB）：
  ```sh
  npm ci --prefix <skills-dir>/html-style --omit=dev --no-audit --no-fund
  ```
- **Playwright Chromium（可选，用于浏览器视觉与无障碍验收）**：
  ```sh
  (cd <skills-dir>/html-style && npm ci && npx playwright install chromium)
  ```

## 使用方式

### 1. 对话与多技能集成

- **独立精读（中文）**：`使用 /html-paper 精读 arXiv:1706.03762v7，核对官方代码与论文集版本，在 paper-note/ 生成离线三层阅读页与 talk.md。`
- **多产物流程复用**：`使用 /html-paper 在 paper-note/ 生成论文笔记，直接复用同目录已有 paper_src/、对照 PDF 与 figure-assets/ 共享原图（不重复下载与抽图），并在 #value-review 给出 PC vs Society 判定。`
- **英文页面**：`Use /html-paper to build an English (<html lang="en">) three-layer reading page and talk.md for arXiv:2103.00020v1 in paper-note/.`

### 2. 命令行工作流

在页面所属的项目根目录运行（`<html-paper>` 为技能路径，临时文件落项目 `tmp/<任务>/`）：

```sh
# 1a 独立模式：抓取 arXiv 源码与 PDF，生成 source.json 与 figure-plan.json
python3 <html-paper>/scripts/fetch_source.py 1706.03762v7 \
  --output tmp/paper-note --pdf --plan-figures

# 1b 复用模式：上游已备齐 TeX/PDF 与共享图库时只读扫描到 tmp/<任务>/（不覆写根目录清单）
python3 <html-paper>/scripts/fetch_source.py --init-manifest 1706.03762v7 \
  --output tmp/paper-note --src ./paper_src --pdf ./arXiv-1706.03762v7.pdf --figures-dir ./figure-assets

# 2 初始化源文件（独立模式创建 figures/；复用共享图库加 --shared-figures ../figure-assets）
python3 <html-paper>/scripts/build_paper.py --init paper-note --arxiv 1706.03762v7

# 3 填写 paper-note/index.src.html 并删除 <body> 上的 data-template，然后一键构建、门禁与提取 talk.md
python3 <html-paper>/scripts/build_paper.py paper-note --strict

# 4 真实 Chromium 验收（--no-shots 跳过截图）或只做新鲜度与门禁检查
python3 <html-paper>/scripts/build_paper.py paper-note --browser --shots-dir tmp/paper-note/shots
python3 <html-paper>/scripts/build_paper.py paper-note --check --strict
```

## 内置标杆示例

三篇完整构建并经 Chromium 验收的离线示例页（可直接双击 `.html` 浏览）：

| 示例论文 | 会议与版本 | 覆盖亮点 | 交付文件 |
|---|---|---|---|
| **Attention Is All You Need**（Vaswani 等） | NIPS 2017 · `arXiv:1706.03762v7` | 101 处 MathML 公式、3 张原图、跨版本 BLEU 差异（41.8 vs 41.0）、Pre-LN 梯度机理、4 维讨论（含 `PC vs Society`）与 28 条来源 | [index.html](examples/attention/index.html) · [index.src.html](examples/attention/index.src.html) · [talk.md](examples/attention/talk.md) |
| **CLIP**（Radford 等） | ICML 2021 Oral · `arXiv:2103.00020v1` | 43 处 MathML 公式、4 张矢量渲染原图、官方代码 4 处差异核对、InfoNCE 几何与失败剖析、4 维讨论（含 `PC vs Society`）与 28 条来源 | [index.html](examples/clip/index.html) · [index.src.html](examples/clip/index.src.html) · [talk.md](examples/clip/talk.md) |
| **ReAct**（Yao 等） | ICLR 2023 Oral · `arXiv:2210.03629v3` | 39 处 MathML 公式、6 张矢量渲染原图、四项跨领域基准与 200 条人工归因自测卡、官方 GPT-3 代码核对、4 维讨论（含 `PC vs Society`）与 24 条来源 | [index.html](examples/react/index.html) · [index.src.html](examples/react/index.src.html) · [talk.md](examples/react/talk.md) |

## 目录结构

| 路径 | 用途 |
|---|---|
| [SKILL.md](SKILL.md) | 代理入口：定位、触发范围、分阶段工作流、命令、Gotchas 与文件索引 |
| [references/intake.md](references/intake.md) | 六层多源取材、TeX 优先与共享图库复用、代码核对、`source.json` / `figure-plan.json` 规范 |
| [references/reading.md](references/reading.md) | 精读方法：定向/重建/组织、论断—证据表、去重分工、六轴拓展、四维价值分析与学术用语 |
| [references/page.md](references/page.md) | 页面契约：外壳、三层深度、中/英文规则、`lint.py` 约束、组件菜单、分享稿与原图规范 |
| [assets/paper.src.html](assets/paper.src.html) | 开箱即用源文件模板（删掉 `data-template` 后可直接构建） |
| [scripts/fetch_source.py](scripts/fetch_source.py) | arXiv 安全抓包、多文件摘要（含 `\input`）抽取、异构清单防覆写与共享图登记 |
| [scripts/build_paper.py](scripts/build_paper.py) | 一键脚手架（`--init` / `--shared-figures`）与构建编排（`build.mjs` + `lint.py` + `talk.py` + `--browser`） |
| [scripts/lint.py](scripts/lint.py) | 结构门禁（支持 `--strict` 与中/英文页校验） |
| [scripts/talk.py](scripts/talk.py) | 确定性提取分享文字稿 `talk.md`（支持 `--check` 与中/英文分句） |
| [scripts/lint_test.py](scripts/lint_test.py) | 四个脚本的单元测试与示例回归测试 |
| [agents/openai.yaml](agents/openai.yaml) | 跨平台代理元数据 |
| [NOTICE.md](NOTICE.md) | 方法来源与示例原图上游许可声明 |

## 常见问题

- **如何与双语版、幻灯片等流程共用共享原图库？** 用 `build_paper.py --init paper-note --shared-figures ../figure-assets` 初始化，页面中直接写 `<button class="hs-thumb"><img src="../figure-assets/..." ...></button>`，单文件构建会自动 base64 内联且灯箱离线可用；不要将 `fetch_source.py --output` 指向已含其他格式 `source.json` 的目录。
- **非 arXiv 或只有 PDF 怎么办？** 使用 `fetch_source.py --init-manifest --output tmp/<任务> --pdf path/to/paper.pdf --plan-figures`，逐页核对 PDF 数值与原图裁切。
- **没有开源代码、公开评审或个人主页怎么办？** 单轮核实后留空字段，在 `known_gaps` 与文首「阅读状态」如实写明“已检索未发现”或“未公开”，绝不以第三方复现冒充官方代码。
- **找不到 `html-style` 怎么办？** 将 `html-style` 与 `html-paper` 放在同一父目录，或设 `export HTML_STYLE_ROOT=/path/to/html-style`。

## 本地验证（在本技能目录下）

```sh
python3 scripts/build_paper.py examples/attention --check --strict
python3 scripts/build_paper.py examples/clip --check --strict
python3 scripts/build_paper.py examples/react --check --strict
python3 scripts/lint_test.py
python3 ../html-style/scripts/check.py --root . --strict
```

## 许可

代码与文档采用 MIT 许可，见 [LICENSE](LICENSE)；方法来源与内置示例原图的上游许可声明见 [NOTICE.md](NOTICE.md)。
