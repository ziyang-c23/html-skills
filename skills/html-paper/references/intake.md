# 多源取材、核验与原图清单

## 什么时候读这份文件

在第 1 阶段（开始精读和写笔记之前）读。精读一篇论文不只是打开 PDF：论文之外往往还有 TeX 源文件、官方项目页、代码仓库、开源权重、公开评审与 rebuttal、作者博客或演讲，以及社区复现与技术报道。这份文件规定怎样完整、克制地采集这些资料，怎样区分不同来源的证据权重，以及怎样用 `scripts/fetch_source.py` 建立可复查的 `source.json` 与 `figure-plan.json`。

取材的通用纪律见 html-style 的 [content-system](../../html-style/references/content-system.md)「取材」与「工作文件与交付」，这里只写论文精读特有的六层取材与原图制备流程。

## 1. 六层资料采集与证据边界

先抓齐一手材料，再向外扩展到评审、作者解读和社区反响；**越往外层走，越只能作背景与语境，不能替代论文或实验的一手证据**。

| 层级 | 来源范围 | 重点核对什么 | 在笔记中的位置与证据边界 |
|---|---|---|---|
| **第 1 层 · 论文原文与版本** | arXiv TeX 源文件包、arXiv PDF、会议 / 期刊终稿 PDF、补充材料（Supplementary） | 定版本号与日期；核对摘要、正文、表格与会议版之间是否有数字出入；确认发表会议与展示类别（Oral / Spotlight / Poster，查不到写未核实） | **主证据**（`cited` / `fact`）。全文基准，所有公式、表、图都指向此层 |
| **第 2 层 · 官方项目页、代码与资产** | 作者或机构发布的项目页、GitHub 代码库、模型权重与数据集卡（如 Hugging Face） | 验证仓库归属；做**代码—论文一致性检查**：默认超参数、归一化位置、数据划分、训练 / 评测脚本、未在正文展开的工程开关；记录查阅时的 commit 或 tag | **主工程证据**。官方代码链接进文首页边；代码与论文不一致之处用 `.hs-callout` 标明，不悄悄替作者抹平 |
| **第 3 层 · 评审、Rebuttal 与勘误** | OpenReview / ARR 公开审稿意见、作者回复（rebuttal）、官方 errata、camera-ready 修订说明 | 审稿人质疑的假设与边界、作者在 rebuttal 补做的消融或澄清、正式勘误修正的数字 | **补充主证据**。区分“已写入终稿的补充实验”与“仅在 rebuttal 阶段口头解释的内容”，后者必须注明出处与状态 |
| **第 4 层 · 作者一手解读** | 官方研究博客、作者个人技术长文、会议演讲录播、官方幻灯片、技术访谈 | 论文因篇幅省略的研究动机、直觉图解、失败尝试与取舍理由 | **作者意图证据**。可放在背景、边注或方法导读中，写作“作者在官方博客 / 演讲中说明”，不替代论文本身的实验证明 |
| **第 5 层 · 社区复现、后续评测与技术媒体** | 第三方高质量复现（写明作者与复现口径）、独立 benchmark 复测、直接继承或挑战本文的后续论文、有据可查的技术媒体深度报道 | 复现是否顺利、常见踩坑、独立榜单表现、在学术与工程社区的真实采用与反响 | **语境与反响，绝不充当论文主数值证据**。第三方复现不放进文首官方代码栏；媒体观点与修辞只作社区反响背景，不把媒体转述当论文实测 |
| **第 6 层 · 原图与许可** | TeX 源包内原图（PDF / EPS / PNG / SVG）、PDF 高分辨率渲染裁切件、原文首页版权或出版方转载声明 | 核对图表复用许可；选最高分辨率件；列出全篇原图清单（`figure-plan.json`）；透明底转白底、只裁空白边 | 支撑正文讲解。每张入页图都必须实际打开看过，图注第一句写“看什么”，`.hs-source` 写清原图编号、版本页码与处理方式 |

## 2. TeX 优先决策门

拿到论文后，先判断能否取得 TeX 源文件，避免对整本 PDF 做低精度 OCR：

1. **有 arXiv 编号**：先运行 `scripts/fetch_source.py` 抓取 e-print 包，同时建议加 `--pdf` 留存同版本 PDF（核对排版、页码与矢量图成品），加 `--plan-figures` 生成原图清单骨架：

```sh
python3 <html-paper>/scripts/fetch_source.py 1706.03762v7 \
  --output tmp/attention --pdf --plan-figures
```

2. **看脚本输出的 `SOURCE_KIND`**：
   - `tex_bundle` 或 `single_tex`：直接从 `MAIN_TEX` 出发，顺着 `\input` / `\include` 精读公式、表格原始数值、注释和 `.bib`；PDF 只用于对照排版、查页码和必要时的原图裁切。
   - `pdf_only`（无 TeX 源文件）或非 arXiv 论文：用 `--init-manifest` 初始化本地清单，再从 PDF 提取文字与图表；所有从 PDF 读出的公式与数字都要逐项核对原文页码。

```sh
python3 <html-paper>/scripts/fetch_source.py --init-manifest \
  --output tmp/my-paper --pdf path/to/paper.pdf --plan-figures
```

3. **安全与工作区卫生**：下载的压缩包、解压源码、临时裁图与浏览器截图一律放在页面所属项目的 `tmp/<任务>/` 下；arXiv 源文件包按不可信数据处理（`fetch_source.py` 已拦截绝对路径、`..` 穿越、符号链接与设备文件）。技能目录里不保留任何临时文件。

### 复用上游已准备源码与共享原图

当论文笔记处于多产物工作流（如与全文双语版、幻灯片共享同一论文目录）且上游已备齐同版本 TeX 源码、对照 PDF 与共享原图库时，**直接复用而不重复下载或重复抽图**：

1. **禁止覆写上游根目录清单**：上游流程常在论文目录根部维护自带 schema 的 `source.json` 或 `figure-plan.json`。不要把 `fetch_source.py --output` 指到论文目录根部（脚本也会主动拦截覆盖异构 schema）；若需自动抽取题名、原文摘要、章节提纲与外链线索，将输出写到当前项目的 `tmp/<任务>/` 并以 `--figures-dir` 只读登记共享图库：

```sh
python3 <html-paper>/scripts/fetch_source.py --init-manifest 1706.03762v7 \
  --output tmp/paper-note \
  --src ./paper_src \
  --pdf ./arXiv-1706.03762v7.pdf \
  --figures-dir ./figure-assets
```

2. **核对共享原图覆盖与质量**：若共享图库附带清单（如 `manifest.json`），优先选用已目视核验的完整 PNG；入页前仍须亲自核对版面与清晰度，并在图注 `.hs-source` 写明原图编号、版本页码与处理方式。
3. **相对路径引用与脚手架**：用 `build_paper.py --init paper-note --shared-figures ../figure-assets` 初始化源文件（不额外创建空 `figures/` 目录），页面中直接写 `src="../figure-assets/<图名>.png"`，`build.mjs` 会自动将其内联进单文件离线 `index.html`。仅当页面需要单独重绘概念图或数据图时再放进 `paper-note/figures/`。

## 3. 代码—论文一致性检查清单

只要论文有官方代码或项目页，第 1 阶段就要花 5–10 分钟做一次结构化核对，把结论记进 `source.json` 的 `official_artifacts.code_vs_paper_notes`：

- **默认配置**：代码里的默认层数、学习率调度、dropout、batch size、数据增强或精度（fp16 / bf16 / fp32）是否与正文描述一致。
- **结构细节**：残差与归一化顺序（如 Pre-LN vs Post-LN）、位置编码、掩码或损失权重是否与正文公式完全一致。
- **评测脚本**：官方仓库用的指标脚本、截断长度、去重/后处理或随机种子处理是否影响复现口径。
- **开源完整度**：是否同时给出训练代码、推理代码、预处理脚本与预训练权重；缺哪一项就照实写进阅读状态或局限块。

## 4. `source.json` 与 `figure-plan.json`

`fetch_source.py` 在工作目录生成两份 JSON，作为整个精读过程的可复查底稿：

### `source.json`（多源身份表）

- `paper`：题名（自动从主 `.tex` 的 `\title` / `\icmltitle` 提取并清理强制换行与致谢脚注）、**原文摘要 `abstract_verbatim`**（自动从主 `.tex`、摘要内的 `\input` / `\include` 或独立分文件如 `abstract.tex` 提取，确保页面保留原文摘要而不意译失真）、**章节提纲 `sections` 与表格计数 `table_count`**（便于按需渐进精读而不盲扫全量源码）、arXiv 编号、版本、发表信息、DOI、原文链接、压缩包与 PDF 的 SHA-256、`source_kind`（`tex_bundle` / `single_tex` / `pdf_only` / `local`）、主 `.tex`、全部 `.tex` / `.bib`、原图文件列表，以及（传入 `--figures-dir` 时）已复用的共享原图目录与清单（`shared_figures_dir`、`shared_figures`）。
- 若目标目录已有其他 schema 的 `source.json` 或 `figure-plan.json`，`fetch_source.py` 默认拒绝覆写（退出码 2），避免破坏上游流程元数据。
- `official_artifacts`：`project_page`、`code_repos`、`models_or_datasets`、**`discovered_urls`**（从 TeX 正文与脚注自动抽取的 GitHub / 项目页 / 外部链接线索）、`code_vs_paper_notes`。
- `peer_review`：`proceedings_url`、`openreview_url`、`rebuttal_or_errata_notes`。
- `author_commentary`：`blogs_or_posts`、`slides_or_talks`。
- `community_and_media`：`reproductions`、`followups`、`technical_media`（固定带 `context_only_never_primary_proof: true` 提醒）。
- `license_and_gaps`：`figure_reuse_license`、`read_scope`、`known_gaps`。

检索不到某类资料（例如近期预印本尚无 OpenReview、未开源权重或训练数据、团队集体署名技术报告无个人主页、无作者博客或未检索媒体报道）时，单轮核实后保持对应字段为空，在 `known_gaps` 与文首「阅读状态」中如实写明“已检索未发现”或“未公开”，不反复空转检索，更不凭印象补写。

### `figure-plan.json`（全篇原图清单）

在动笔写页面之前，先把论文全部重要图表盘点成 `figure-plan.json`：

- 核对 `expected_figures` 与 `reviewed_pdf_sha256`，防止漏掉跨栏主图或用错版本；`caption_snippet` 会自动清理常见 TeX 格式宏以便快速浏览。
- 为每张准备入页的图确定 `recommended_mode`：
  - `source_file`：TeX 源码里已有高分辨率 PNG / JPG / SVG，直接复制并按需转白底、裁空白边。
  - `render_source_vector_or_pdf_crop`：源码里是单张矢量 PDF / EPS，脚本自动给出 `render_hint`（如 `pdftoppm -png -r 200 -singlefile src/main-diagrams.pdf figures/fig-1`）直接渲染为白底高清 PNG；若原图依赖 TeX 宏排多面板，改为从编译好的论文 PDF 对应页高分辨率渲染后裁切。
  - `pdf_crop`：无 TeX 源码时从目标版本 PDF 对应页渲染裁切。
- 完成后把 `license_checked` 与 `visual_review_done` 逐项确认：每张图放进 `figures/` 之后都要实际打开核看文字清晰度、裁切边界与深浅色底表现。

## 5. 第 1 阶段出口判据

满足以下五条再进入第 2 阶段（定向、重建与论断—证据表）：

1. `source.json` 填齐论文身份（题名、全部作者、发表、依据版本与日期、页数与章节清单），以及已检索到的项目页、官方代码、评审记录、作者解读与社区/媒体线索。
2. 关键数字跨版本核对完成（arXiv vN vs 会议/期刊终稿，摘要 vs 正文 vs 表格），已知出入记入笔记。
3. 官方代码（如有）已完成代码—论文一致性核对，明确标注与论文一致或不一致的工程细节。
4. `figure-plan.json` 已列出拟采用的原图、提取方式与图表复制许可。
5. 未核对的附录、未开源的代码或未检索的渠道已如实记入 `known_gaps`（并在页面文首的「阅读状态」透明呈现）。
