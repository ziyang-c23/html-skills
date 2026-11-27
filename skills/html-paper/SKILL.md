---
name: html-paper
description: "Use when a researcher needs to thoroughly study and explain one academic paper — gathering or reusing multi-source materials (TeX/PDF, shared figure library, project page, official code, peer review/rebuttal, author commentary, and community reproductions with strict epistemic boundaries) — and deliver a standalone three-layer offline HTML reading page (skim, read, deep) plus a deterministically extracted talk draft (talk.md). Not for quick paper Q&A, comparing multiple methods/papers, or course exercises (use html-style or html-course). 适用：论文精读、论文笔记、读论文、讲论文、论文分享稿、论文导读、Beamer 初稿、paper reading、paper deep dive。"
license: MIT
compatibility: "需与 html-style 安装在同一技能目录（视觉、构建与检查都用它）。脚本需 Python 3.8+；构建需 Node ≥ 22.12 与 html-style 的 npm 依赖；浏览器检查另需 Playwright Chromium。"
metadata:
  version: "0.3.0"
---

# html-paper

**读者**：有相关背景、尚未读过这篇论文的研究者，要先快速把握全局、再完整深读细节。**读完能做的事**：向另一位研究者说清论文的问题、机制、证据、工程边界与学术价值，并据此做结构清晰的分享。**交付**：一页三层结构的离线单文件 HTML 阅读页（略读 / 通读 / 细读），以及确定性提取的分享文字稿（`talk.md`）。

## 何时用，何时改用兄弟技能

| 读者读完要做的事 | 用 |
|---|---|
| 全面精读并向他人讲解一篇论文（含多源核验、评审分析与分享稿） | 本技能 |
| 复算课程例题、做变式、日后复习（讲义、教材、录播） | html-course |
| 多方法/多论文横向取舍、快速初筛导读、随笔或数据报告 | html-style 的构图（[layouts](../html-style/references/layouts.md)） |

选技能看读者动作，不看材料类型：若论文只是多方案比较的证据，或读者只需快速判断值不值得读，直接写一页简短的 html-style 页面（content-system 「先写读者动作」）。

## 输入

论文标识（arXiv ID / URL、DOI 或本地文件）、读者语言（默认中文，页面语言与论文语言无关）、目标页面目录。可选：上游已备齐的 TeX 源码目录、对照 PDF 与共享原图目录（多产物流程直接复用，不重复下载与抽图）；项目页、官方代码、OpenReview、作者博客/演讲、指定重点或分享时长。

## 工作流

按阶段加载对应参考文档；上下文紧张时可用 `python3 <html-style>/scripts/section.py <文档> "节名"` 按节读取。

| 阶段 | 做什么 | 参考 | 出口判据 |
|---|---|---|---|
| 0 定位 | 写一句可验收的读者动作，确认本技能适用 | content-system 「先写读者动作」 | 能复述问题、机制、证据、局限与价值并据此分享 |
| 1 多源取材 | 执行六层取材：独立任务用 `fetch_source.py` 抓取 TeX/PDF 与原图计划；上游已有源码与共享图库时用 `--init-manifest --output tmp/<任务>` 只读扫描（绝不覆盖上游根目录清单）。补齐代码—论文核对、评审/rebuttal、作者解读与社区反响 | [intake.md](references/intake.md) | `source.json` 含身份、跨版本对数、代码核对与缺口；拟用原图与许可明确 |
| 2 精读建模 | 执行定向 → 重建 → 组织；建含来源层级的论断—证据表；确定方法单元、实验图谱、局限边界、四维讨论（含 `PC vs Society`）与三层切分 | [reading.md](references/reading.md) | 每条论断指到来源与位置；方法单元、实验组与三层边界定型 |
| 3 构图规划 | 按内容关系选定 html-style 组件、互动预测卡与 `data-layer="read\|deep"` 范围，坚持一节一主组件 | [page.md](references/page.md) | 每个单元的组件、交互与折叠范围清晰 |
| 4 编写源文件 | 用 `build_paper.py --init` 起稿（复用共享图库加 `--shared-figures`），删掉 `data-template`；先写深入层，最后写 TL;DR、全篇主线与关键结果；摘要与核心引文保留原文 | [page.md](references/page.md)、[assets/paper.src.html](assets/paper.src.html) | 各章/节均以可口述导语开头；三档深度均有实质增量；无占位残留 |
| 5 原图核验 | 已有共享图库直接相对引用已核验 PNG（如 `../figure-assets/fig01.png`），仅笔记专用图放 `figures/`；独立任务从 TeX 或高分辨率 PDF 提取并转白底、裁白边。逐张打开核看并用 `<button class="hs-thumb"><img></button>` 接入灯箱 | [intake.md](references/intake.md)、[page.md](references/page.md)「图」 | 每张图已目视核看，无深色反白失真，无本地 `<a href>` 死链，图注有比较目标与出处 |
| 6 构建与门禁 | `build_paper.py` 串联单文件构建（`build.mjs`）、结构门禁（`lint.py`）与分享稿提取（`talk.py`）；再跑真实 Chromium 验收并亲自看 1440（浅/深）与 390 截图，以真实渲染画面核查**对齐、换行、留白、遮挡**四项 | [page.md](references/page.md)「一致性约束（lint.py）」 | 构建、lint、浏览器检查均 0 错误；真实画面无溢出、错位、孤字换行、挤压或遮挡 |
| 7 审校交付 | 通读 `talk.md`，讲不顺处改页面导语后重建再提取（不手改 `talk.md`）；交付 `index.html`、`index.src.html`、原图、`talk.md`、重建命令及已验证/未覆盖清单 | content-system 「工作文件与交付」 | `build_paper.py --check --strict` 通过；读者可离线打开、一键重建并知晓缺口 |

## 命令

`<html-style>` 与 `<html-paper>` 安装在同级目录（或设 `HTML_STYLE_ROOT`）。以下命令在页面所属项目根目录执行；临时文件与截图一律放当前项目 `tmp/<任务>/`（建议设置 `TMPDIR=tmp/<任务>`）。

```sh
# 1a 独立模式：抓取 arXiv 源码与 PDF，生成 source.json 与 figure-plan.json
python3 <html-paper>/scripts/fetch_source.py 1706.03762v7 --output tmp/paper-note --pdf --plan-figures

# 1b 复用模式：上游已备齐 TeX/PDF 与共享原图库时只读扫描到 tmp/<任务>/（不覆写根目录清单）
python3 <html-paper>/scripts/fetch_source.py --init-manifest 1706.03762v7 \
  --output tmp/paper-note --src ./paper_src --pdf ./arXiv-1706.03762v7.pdf --figures-dir ./figure-assets

# 4 初始化源文件（复用共享图库加 --shared-figures ../figure-assets 跳过空 figures/；写完删掉 data-template）
python3 <html-paper>/scripts/build_paper.py --init paper-note --arxiv 1706.03762v7
python3 <html-paper>/scripts/build_paper.py --init paper-note --arxiv 1706.03762v7 --shared-figures ../figure-assets

# 6–7 一键构建单文件 HTML + lint + 提取 talk.md（可选 --subset-fonts / --no-fonts / --strict）
python3 <html-paper>/scripts/build_paper.py paper-note --strict

# 真实 Chromium 验收（--no-shots 跳过截图）与新鲜度校验
python3 <html-paper>/scripts/build_paper.py paper-note --browser --shots-dir tmp/paper-note/shots
python3 <html-paper>/scripts/build_paper.py paper-note --check --strict
```

底层脚本可按需单独调用：`node <html-style>/scripts/build.mjs`、`python3 <html-paper>/scripts/lint.py --strict`、`python3 <html-paper>/scripts/talk.py`、`node <html-style>/scripts/run_browser.mjs`。维护本技能另跑 `python3 <html-paper>/scripts/lint_test.py` 与 `python3 <html-style>/scripts/check.py --root <html-paper> --strict`。

## Gotchas

- **TL;DR 不翻译摘要，原文引文不意译。** TL;DR 读完全文后写（150–250 字，标 `inferred`）；`<details id="original-abstract">` 与 `.hs-source-pair` 保留论文原文（标 `lang` 与节号），紧邻再写中文精读解读。
- **跨版本对数、代码实查与证据边界。** 核对摘要、正文、表格与会议版数字，有出入照实并列；官方代码差异用 `.hs-callout` 明示；作者解读只证动机，Rebuttal 区分“进终稿”与“仅回复”，社区复现与媒体只作语境，绝不充当主数值证据。
- **复用上游源码与共享图库严守隔离与灯箱语法。** 不重复下载与抽图，绝不把 `fetch_source.py --output` 指向含其他格式 `source.json` / `figure-plan.json` 的目录；原图直接相对引用共享 PNG，放大一律用 `<button class="hs-thumb"><img></button>`，绝不在 `<figure>` 内写指向本地图/PDF 的 `<a href>`（`lint.py` 拦截 `figures/local-link`）。
- **三层深度增量展开且各自连贯。** 仅使用 `data-layer="read"` 与 `data-layer="deep"`，绝不折叠核心结构、导语段或局限块，也不在层外写指向折叠内文的悬空衔接；`deep` 层的 `.hs-block` 外包 `.hs-flow[data-layer="deep"]`，宽表/作者卡加 `.hs-lane-wide`。
- **「总结与讨论」四节正交、一点只写一次。** 固定 `#value-contribution` / `#value-review` / `#value-writing` / `#value-lineage`（详见 [reading.md](references/reading.md)「价值分析」），一节一主载体，跨节用 `§n.m` 互指；`PC vs Society` 判定须基于论文实质证据与 `ΔOH` 方向，无依据写“未定”，不把模式占比当录用概率；拓展沿 [reading.md](references/reading.md)「有依据的纵深拓展」六轴绑定实证来源。
- **同名同序、锚点与互动卡卫生。** 全篇主线 = 方法 h3、实验图谱 = 实验 h3 同名同序；原文位置写“原文 §3.2、原文表 2”，本页链接写“§2.1”；公式一律 `<span data-tex="...">`，编号边注配 `.hs-noteref`；`.hs-predict` 仅用于未被剧透的反直觉消融（选项 ≤10 字、`__reveal` 不加 `hidden`）；含 `colspan` 的表不加 `data-hs="table"`。
- **客观学术语体与规范英文术语。** 禁用营销与口语比喻（如“惊艳”“破局”“杀手锏”“涨点”“配方”）；国际顶会术语在最早可见层首现以英文原文附括号中文，后文统一英文（见 [reading.md](references/reading.md)「论文特有的行文与用语」）。
- **版式细节、单一边界与去界面废话。** 始终在 `build_paper.py --init` 产出的 `index.src.html` 上原位增量编辑，保留 `.hs-segmented`、`data-target="#paper"`、`.hs-block__body`、`dl > div`、`<details><summary>` 与无括号 `.hs-cite` 等组件契约；遵循 html-style 单一边界原则，禁止大框套小框或多余分割线，也不在图注、表题里写“点击列头可排序”“点按可放大”等界面操作旁白（`lint.py` 的 `layout/nested-box` 与 `editorial/ui-chatter` 会告警）；中文 `h3` ≤10 字保侧栏单行，长 `h1` 加 `<wbr>`；时间线仅本文用默认强调徽章；删 `data-template` 前清净 `0000.00000`、`{{...}}` 与页脚/标题模板引导句；作者分工只依贡献声明，查不到写“本页未核实”。
- **分享稿由页面单向生成，临时文件留在当前项目。** 改讲稿只改页面导语后重跑 `build_paper.py`，不手改 `talk.md`；`talk.md` 完整保留评审/PC vs Society 槽位与时间线脉络，可直接供下游幻灯片或口述使用；`--browser` 必传 `--shots-dir tmp/<任务>/shots`。

## 规则从哪里来

讲解写作与证据的通用纪律只在 html-style 的 [content-system](../html-style/references/content-system.md)（「先写读者动作」「取材」「解构与工作笔记」「论断与证据」「数字」「图」「来源」「写成什么样的文字」「解释的深度」「交付前对照读者动作」「工作文件与交付」）。视觉、组件、分层阅读与构建以 html-style 为准：[SKILL.md](../html-style/SKILL.md)「工作流」、[layouts](../html-style/references/layouts.md)「论文笔记」、[components](../html-style/references/components/index.md)、[patterns](../html-style/references/patterns.md)「Layered reading」。

## 文件

| 文件 | 何时读 / 用途 |
|---|---|
| [references/intake.md](references/intake.md) | **第 1 步**：六层多源取材、TeX 优先与共享图库复用、代码核对清单、`source.json` / `figure-plan.json` 规范 |
| [references/reading.md](references/reading.md) | **第 2 步**：定向/重建/组织、论断—证据表、论文类型、去重分工、六轴拓展、四维价值分析（含 `PC vs Society`）、作者与用语 |
| [references/page.md](references/page.md) | **第 3–6 步及排错**：外壳、首屏、固定章节、三层深度契约、`lint.py` 规则、组件菜单、分享稿提取、图与局部样式 |
| [assets/paper.src.html](assets/paper.src.html) | **第 4 步模板**：含三层阅读、公式、评审/写作矩阵与作者卡示范（删 `data-template` 后可构建） |
| [scripts/fetch_source.py](scripts/fetch_source.py) | 零依赖 arXiv 安全抓包、多文件 TeX 标题/摘要（含 `\input` 展开）抽取、异构清单防覆写与共享图登记 |
| [scripts/build_paper.py](scripts/build_paper.py) | 一键脚手架（`--init` / `--shared-figures`）与编排（`build.mjs` + `lint.py` + `talk.py` + 可选 `--browser`） |
| [scripts/lint.py](scripts/lint.py) | 结构门禁（支持 `--strict` 与中/英文页）：契约、同步、分层、预测题、图链接与引用编号 |
| [scripts/talk.py](scripts/talk.py) | 从页面确定性提取分享文字稿 `talk.md`（支持中/英文分句、`--check` 核对） |
| [scripts/lint_test.py](scripts/lint_test.py) | 四个脚本的单元测试与内置示例回归测试 |
| [examples/attention/](examples/attention/index.html) | 标杆示例一：《Attention Is All You Need》（NIPS 2017）及 [talk.md](examples/attention/talk.md) |
| [examples/clip/](examples/clip/index.html) | 标杆示例二：《CLIP》（ICML 2021 Oral）及 [talk.md](examples/clip/talk.md) |
| [examples/react/](examples/react/index.html) | 标杆示例三：《ReAct》（ICLR 2023 Oral）及 [talk.md](examples/react/talk.md) |
| [agents/openai.yaml](agents/openai.yaml) | 跨平台代理元数据 |

## 已知缺口

- 只在 Chromium 上做过浏览器检查；Safari、Firefox、读屏软件与真实打印未覆盖。
