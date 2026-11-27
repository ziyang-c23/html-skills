# 字体排印

## 什么时候读这份文件

选择字体声部、字号、行高、行长，排中文或中英混排，处理数字、长 URL、代码和首字下沉时读。字号与字体栈的唯一来源是 [tokens.css](../../assets/css/tokens.css)；元素默认样式在 `assets/css/base/base.css`，编辑类组件在 `assets/css/components/editorial.css`。

---

## 1. 字体族与回退

| Token | 字体栈（按顺序） | 声部 |
|---|---|---|
| `--font-sans` | `"Outfit"`, `"PingFang SC"`, `"Hiragino Sans GB"`, `"Noto Sans CJK SC"`, `"Source Han Sans SC"`, `"Microsoft YaHei"`, `system-ui`, `sans-serif` | 默认：正文、标题、界面、数字 |
| `--font-display` | `var(--font-sans)` | 标题与展示字（与正文同族，靠字号、字重、字距区分） |
| `--font-serif` | `"Newsreader"`, `"Songti SC"`, `"Noto Serif CJK SC"`, `"Source Han Serif SC"`, `"STSong"`, `"SimSun"`, `Georgia`, `serif` | 沉思声部：导语、引文、摘要、随笔 |
| `--font-mono` | `"JetBrains Mono"`, `"Noto Sans Mono CJK SC"`, `"Sarasa Mono SC"`, `"PingFang SC"`, `ui-monospace`, `"SF Mono"`, `Menlo`, `Consolas`, `monospace` | 只用于代码 |
| `--font-math` | `"STIX Two Math"`, `"Latin Modern Math"`, `"Cambria Math"`, `math`, `serif` | MathML（`math` 元素 1.08em） |

顺序规则是 **拉丁网字 → 中文系统字体 → 通用族**：

- 三款网字的 `@font-face` 都带 `unicode-range`，只覆盖拉丁字符与通用标点，遇到汉字时浏览器继续向后找。
- 中文家族排在 `system-ui` 与系统拉丁字体之前，汉字和全角标点因此总由指定的中文字体渲染，而不是被某个系统拉丁字体（及其各平台不同的隐式中文回退）先接走。tokens.css 注释原话是 “CJK before any system Latin font, so no Latin font can "swallow" Han.”
- 等宽栈在 JetBrains Mono 之后先放中文等宽/黑体，最后以 `monospace` 结尾，避免代码中汉字落到任意系统字体。
- 数学字体全部取系统已装字体，不随仓库分发。

## 2. 加载

`assets/css/base/fonts.css`（`@layer base`）声明四个本地 WOFF2，全部 `font-display: swap`：

| 家族 | 文件 | 字重轴 | 体积 | 许可 |
|---|---|---|---:|---|
| Outfit | `assets/fonts/outfit-latin-wght.woff2` | 100–900（可变） | 32,292 B | SIL OFL 1.1，`assets/fonts/LICENSE-outfit-OFL.txt` |
| Newsreader 正体 | `assets/fonts/newsreader-latin-wght.woff2` | 200–800（光学尺寸固定为 16pt 实例） | 58,084 B | SIL OFL 1.1，`assets/fonts/LICENSE-newsreader-OFL.txt` |
| Newsreader 斜体 | `assets/fonts/newsreader-latin-wght-italic.woff2` | 200–800 | 64,520 B | 同上 |
| JetBrains Mono | `assets/fonts/jetbrains-mono-latin-wght.woff2` | 100–800（只有正体） | 40,404 B | SIL OFL 1.1，`assets/fonts/LICENSE-jetbrains-mono-OFL.txt` |

- 拉丁网字 `Outfit` 与 `Newsreader` 的 `unicode-range` 排除了中文共用的弯引号、破折号、省略号与间隔号（`U+00B7`、`U+2014`、`U+2018–2019`、`U+201C–201D`、`U+2026`），使中文语境下的这些标点交由系统中文黑体 / 宋体以全角宽绘制；`JetBrains Mono` 保留完整 `U+2000–206F` 供代码使用。字体文件实际只含其中一部分字形（Outfit 223 个码位、Newsreader 224、JetBrains Mono 229，用 fontTools 读 cmap 得出），缺的字形逐字回退到栈里的下一个字体。
- 字体版本取自各文件的 name 表（nameID 5）：Outfit 1.100、Newsreader 1.003、JetBrains Mono 2.211；Newsreader 的家族名是 “Newsreader 16pt 16pt”，只有 `wght` 轴，没有 `opsz` 轴。来源与许可见 [NOTICE.md](../../NOTICE.md)。
- 可变字体交付真实字重，避免浏览器合成粗体。
- 中文不下载网字：系统黑体/宋体已覆盖，中文子集动辄上百 KB（`docs/research/engineering-research.md` §3.6）。
- 字体路径相对 CSS 文件解析，`file://` 与单文件导出都可用。模板不做字体 `preload`。
- 新增字体时：WOFF2 与许可证成对放进 `assets/fonts/`，在 `fonts.css` 声明，许可证类型写入 `NOTICE.md`。

## 3. 字号阶梯

根字号为浏览器默认 16px（`html { font-size: 100% }`）。下表由 tokens.css 的 `clamp()` 公式按视口宽度计算（未扣除滚动条），并已在 Chromium 159 中与元素的计算字号核对。

| Token | 公式 | 390 | 768 | 1280 | 1440 | 用于 |
|---|---|---:|---:|---:|---:|---|
| `--text-2xs` | 0.75rem | 12 | 12 | 12 | 12 | 最小注释字号：热图格内数字 `.hm-label` 的下限（页面把 `--hs-fs` 调小也不会更小） |
| `--text-xs` | 0.8125rem | 13 | 13 | 13 | 13 | 仪器标签、表头、元数据标签、`.hs-source`、徽标 |
| `--text-sm` | 0.875rem | 14 | 14 | 14 | 14 | 图注、侧注、脚注、表格、界面控件、`small` |
| `--text-base` | clamp(1rem, 0.95rem + 0.25vw, 1.0625rem) | 16.18 | 17 | 17 | 17 | 正文（视口 ≥720px 时为 17px） |
| `--text-lg` | clamp(1.1875rem, 1.1rem + 0.35vw, 1.3125rem) | 19 | 20.29 | 21 | 21 | h4、`.hs-dek`、`.hs-lead`、`.hs-plate__title`、`.hs-epigraph` |
| `--text-xl` | clamp(1.3125rem, 1.15rem + 0.6vw, 1.625rem) | 21 | 23.01 | 26 | 26 | h3、`.hs-pullquote`、研究问题、`.hs-briefing__verdict` |
| `--text-2xl` | clamp(1.625rem, 1.3rem + 1.3vw, 2.125rem) | 26 | 30.78 | 34 | 34 | h2、`.hs-insight__figure` |
| `--text-3xl` | clamp(2rem, 1.4rem + 2.6vw, 3.25rem) | 32.54 | 42.37 | 52 | 52 | h1、`.hs-title` |
| `--text-display` | clamp(2.75rem, 1.3rem + 6vw, 6.75rem) | 44.20 | 66.88 | 97.60 | 107.20 | `.hs-title--display`（封面；视口 ≥1454px 才到 108px 上限） |
| `--text-mega` | clamp(5rem, 2rem + 13vw, 14rem) | 82.70 | 131.84 | 198.40 | 219.20 | `.hs-poster__big`（巨型章节数字） |

运行文本区只用三档：正文 `--text-base`、辅助 `--text-sm`、小标题 `--text-lg`。展示字号按构图取，不在同一屏堆叠多个展示字号。另有 10 个专用字号 token（`--text-code`、`--text-code-sm`、`--text-figure`、`--text-cover`、`--text-brand`、`--text-brand-sm`、`--text-glyph`、`--text-glyph-sm`、`--text-svg`、`--text-svg-lg`），完整清单见 [tokens.md](tokens.md) §3「字号」。

打印时 `body` 改用 `--text-print`（10.5pt）与 `--leading-print`（1.6），侧注、边注与 `.hs-table` 用 `--text-print-note`（8.5pt）。这三个 token 对所有媒介声明（屏幕上误用时取纸面值，不会让声明静默失效），只在打印规则里使用（[tokens.md](tokens.md) §4，[layout.md](layout.md) §9）。

## 4. 字重

`--weight-light` 300 · `--weight-regular` 400 · `--weight-medium` 500 · `--weight-semibold` 600 · `--weight-bold` 700 · `--weight-black` 800。

- 正文 400；标题、`strong`、`b`、`dfn`、基础 `th`、`.hs-term` 600（`.hs-table` 的表头改为 500）。
- 500 用于界面文字：按钮、tabs、`summary`、`.hs-kicker`、`.hs-claim`、当前目录项。
- 300 只用于大号数字：`[data-numbered] h2::before` 的章节号、`.hs-poster__big`。正文和小字不用 Light。
- `.hs-title--display` 用 500：大字号下 600 显得过重。
- `--weight-black` 已定义但没有组件使用。

## 5. 行高

| Token | 值 | 用于 |
|---|---|---|
| `--leading-display` | 1.04 | `.hs-title--display` |
| `--leading-heading` | 1.2 | h2–h6（h1 与 `.hs-title` 用 1.12） |
| `--leading-snug` | 1.45 | 14px 的图注、侧注、脚注、表格、界面块：14 × 1.45 = 20.3px ≈ ⅔L |
| `--leading-body` | 1.78 | 正文：17 × 1.78 = 30.26px ≈ 1L（L = `--space-6` = 30px）；390 宽时 28.79px |
| `--leading-code` | 1.65 | `pre`、代码块 |

组件里另有几处局部行高：`.hs-dek` 1.6、`.hs-lead` 1.68、`.hs-pullquote` 1.42、`[data-voice="serif"]` 段落 1.82、`.hs-terminal pre` 1.7、`.hs-tree` 1.85。

## 6. 字距

| Token | 值 | 用于 |
|---|---|---|
| `--tracking-display` | -0.03em | `.hs-title--display`（`:lang(zh)` 下改为 -0.01em） |
| `--tracking-heading` | -0.012em | 全部 h1–h6（h1 另设 -0.02em，`.hs-title` -0.022em）；中文页面的 h2–h4 改用下一行 |
| `--tracking-cjk-heading` | 0.02em | `:is(h2, h3, h4):lang(zh)`：中文小节标题略放宽，而不是照搬拉丁标题的收紧；中文页面内带 `lang="en"` 的英文小节标题以及 h1、`.hs-title`、h5、h6 不受影响 |
| `--tracking-label` | 0.08em | 已定义，未使用 |
| `--tracking-caps` | 0.12em | 已定义，未使用；不要拿它做全大写眉题 |

正文不加字距。

## 7. 行长

| Token | 值 | 实际宽度 | 用于 |
|---|---|---|---|
| `--measure` | 36em | 17px 正文下 612px | `.hs-article` 文本通道的默认上限（拉丁为主的页面） |
| `--measure-cjk` | 40em | 680px | `:lang(zh) .hs-article` 自动改用（独立文章） |
| `--measure-docs` | 44em | 748px | `.hs-shell--longform` 与 `.hs-shell--docs` 在 ≥1024px 下的正文通道 |
| `--measure-narrow` | 26em | 442px | `.hs-article[data-measure="narrow"]`；滚动叙事步骤 `.hs-scrolly__step > *` |
| `--measure-caption` | 30em | 14px 图注下 420px | `figcaption`、`.hs-caption` |

- 36em ≈ 80 个拉丁字符，40em ≈ 40 个汉字（WCAG 1.4.8 的汉字行长参考上限）。独立随笔保持 40em（680px），带持续左侧目录栏的 `.hs-shell--longform` 与 `.hs-shell--docs` 在 ≥1024px 时放宽到 `--measure-docs`（44em = 748px），为公式、表格与双栏卡片留出充足呼吸空间，同时消除目录栏右侧过宽的居中留白。
- 窄屏下行长由视口决定：390 宽时文本通道为 347px（390 − 2 × 21.3px 的 `--gutter`），约 21 个汉字（347 ÷ 16.2）。
- 其他局部上限：`.hs-title` 22em、`.hs-title--display` 14em、`.hs-dek` 32em、`.hs-section-head__summary` 34em、`.hs-briefing__verdict` 30em、`.hs-epigraph` 26em、`.hs-footer__colophon` 28em。
- 用 em 不用 ch：ch 是数字 0 的宽度，与汉字宽度无关。

## 8. 标题与文头

- h1–h6 都用 `--font-display`、600、`--color-text-strong`、`text-wrap: balance`、`overflow-wrap: break-word`。h6 用 muted 色。
- 垂直节奏由 `base.css` 的流式规则统一给出（作用于 `.hs-flow`、`.hs-article`、`.hs-band`、`.hs-annotated > div` 的直接子元素）：普通相邻块之间 `--space-flow`（20px）；h2 之前 `--space-9`（90px = 3L）；h3–h6 与 `.hs-section-head` 之前 `--space-8`（60px = 2L）；标题之后 `--space-4`（16px）；h2 后紧跟 h3/h4 为 `--space-5`；图、代码、表格、板、callout 等块前后为 `--space-block`（30–48px）。
- 文头 `.hs-doc-head`：`.hs-kicker`（栏目，强调色 14px，正常大小写）→ `.hs-title` 或 `.hs-title--display` → `.hs-dek`（衬线导语）→ `.hs-meta`（`dl`，`dt` 13px muted，`dd` 等宽数字）。
- 标题锚点：容器加 `data-hs-anchors` 后，`html-style.js` 给其中的 h2、h3 补 `id` 并追加 `.hs-anchor`（“#”，悬停或聚焦时显示，触屏常显 60%）。
- 章节编号只给真实序列：容器加 `[data-numbered]`，h2 显示 `1`、h3 显示 `1.1`（强调色、等宽数字）；脚注、参考文献与 `[data-unnumbered]` 不计数。

## 9. 段落角色

| 角色 | 类 | 规格 |
|---|---|---|
| 导语（dek） | `.hs-dek` | 衬线，`--text-lg`，行高 1.6，`--color-text`，最宽 32em；每页一次，放在标题下 |
| 引段（lead） | `.hs-lead`（`.hs-lead--serif` 改衬线） | `--text-lg`，行高 1.68，`--color-text-strong`；正文第一段的放大版 |
| 摘要 | `.hs-abstract` + `.hs-abstract__label` | 衬线 1.04em，上下 `--color-line` 细线；标签为无衬线 14px muted |
| 图注 | `figcaption`、`.hs-caption` | 14px，`--leading-snug`，muted，最宽 30em；编号用 `.hs-label`（强调色 600），来源用 `.hs-source`（13px） |
| 脚注 | `.hs-footnotes`；引用号 `a.hs-noteref` | 14px snug muted；引用号 0.72em 上标、强调色、等宽数字 |
| 侧注 / 边注 | `.hs-sidenote`（`data-n` 显示编号）、`.hs-margin` | 14px snug muted；≥1200px 在边栏通道，以下为内联块（见 [layout.md](layout.md)） |
| 引文 | `blockquote`、`.hs-quote`、`.hs-pullquote`、`.hs-epigraph` | 衬线；拉引用 `--text-xl`，左侧悬挂强调色 “ |
| 主张标签 | `.hs-claim[data-claim]` | 无衬线 0.72em、500，符号 + 文字，药丸描边 |
| 标签与读数 | `.hs-kpi__label`（14px）、表头（13px 500 muted）、`.hs-viewport__readout`（13px 等宽数字） | 无衬线；不用等宽体 |
| 行内代码 | `code`（非 `pre` 内） | 等宽 0.875em，`--color-surface-well` 底，`--color-text-strong`，可在任意处断行 |
| 代码块 | `.hs-code pre` | 0.84rem（13.44px），行高 1.65，关闭连字，`tab-size: 2` |

## 10. 中文规则

1. **不用斜体。** `:is(em, i):lang(zh)` 改为正体 + 600；`:is(cite, dfn):lang(zh)` 改为正体（书名用《》）。中文段落里带 `lang="en"` 的英文 `em` / `cite` / `.hs-ref__venue` 保持斜体。证明块标签、参考文献刊名在中文下也取消斜体。
2. **中西文间距交给浏览器。** `body { text-autospace: normal }` 在汉字与拉丁字母、数字之间自动加间距；新内容不要再手打空格。Chromium 对已有显式空格的位置不再插入，但浏览器支持与效果仍应在目标环境检查。
3. **标点。** 中文使用全角标点（，。；：？！、（）《》）；`q` 元素的引号为 “” 与 ‘’。研究块标题 `.hs-block__name` 在中文下自动加全角括号（），英文下为半角 ()。未设置 `text-spacing-trim`，标点挤压取浏览器默认，效果依赖中文字体是否带 `halt` / `chws` 特性，未实测。
4. **混排。** 拉丁单词与数字由 Outfit 排，汉字由系统中文字体排；英文段落加 `lang="en"`，以获得英文的斜体与 `:lang(en)` 规则（例如定理体在英文下为斜体）。不两端对齐，不自动断字。
5. **行长与标题。** 中文正文默认 40em（longform/docs 外壳 44em）；中文 h2–h4 字距 +0.02em（`--tracking-cjk-heading`），中文展示标题字距 -0.01em。
6. **段落样式。** 网页式：不缩进，段距 `--space-flow`（20px）。不要同时用首行缩进和段距。

## 11. 数字

- 正文默认 `font-variant-numeric: proportional-nums`。
- 表格（`table`）默认 `tabular-nums lining-nums`；数值列用 `.hs-num`（右对齐、等宽数字、不换行）；任何元素可加 `.hs-tabular`。
- 有序列表的序号、页码、KPI、时间轴日期、公式编号、读数、滑杆输出、图表刻度与标注都已设为等宽数字。Outfit 的 GSUB 含 `tnum` 与 `pnum`，所以等宽数字在 Outfit 中真实生效。
- 负号写 U+2212 “−”（三款网字都含此字形）；`hs-data.js` 读取单元格数值时同时接受 “−” 与 “-”。
- 单位写在数字之后、用 `.hs-kpi__unit` 之类的小号 muted 文字，不与数字同字号竞争。

## 12. 断行：长单词、URL 与代码

- `body { overflow-wrap: break-word }`：超长单词只在放不下时才断。
- 无类名的链接 `a:not([class])` 与行内代码用 `overflow-wrap: anywhere`，长 URL 与长标识符不会撑破文本通道。行内代码跨行时保持默认的 `box-decoration-break: slice`：`clone` 会让断在空格处的片段把行尾内边距挂到行外（`base.css` 注释记录的实测：Chromium 在 360–414px 宽时溢出 1–3px）。句内图例 `.hs-key` 只有下划线和很小的内边距，用的是 `clone`。
- 标题 `overflow-wrap: break-word`。
- 代码块默认不折行，在 `pre` 内横向滚动。溢出的滚动容器由核心脚本 `html-style.js` 变成键盘可达的具名区域：只要它真的能滚动，就加 `tabindex="0"`，`pre` 与 `div` 另加 `role="region"` 和 `aria-label`（作者写的名称保留），不再溢出时撤掉加上的属性。同一次扫描覆盖代码、终端、输出、`.hs-table-wrap`、`.hs-tree`、`.hs-chart__canvas--scroll`、`.hs-algorithm ol`、`.hs-equation__body`、`.hs-vtimeline` 与块级公式；行内公式比所在行宽时加 `.hs-math-scroll`，在自身盒内滚动。窗口或被观察的盒子尺寸变化、字体加载完成后重新扫描，脚本改了内容后可调用 `HtmlStyle.scanOverflow(scope)`。需要折行时给 `.hs-code` 加 `data-wrap`。
- 不希望断开的短语用 `.hs-nowrap`；引用 `.hs-cite`、表格数值 `.hs-num` 已不换行。
- 打印时代码改为 `pre-wrap` + `overflow-wrap: anywhere`，`.hs-article` 内的外链在链接文字后以 ⟨URL⟩ 打出，URL 可任意处断开。

## 13. 首字下沉

`.hs-dropcap::first-letter`：`initial-letter: 3 2`（三行高、下沉两行），衬线、600、强调色；不支持 `initial-letter` 的浏览器回退为 `float: left` + 3.4em。中文段落中下沉的是第一个汉字。只用于随笔或长文的开篇段，每页最多一次，不与 `.hs-lead` 叠用。

## 14. 衬线声部

- `[data-voice="serif"]`（加在 `main` 或某个 section 上）把正文改为 `--font-serif`，其中 `p`、`li`、`blockquote` 为 1.0625em、行高 1.82；h1–h4 与 `.hs-title` 仍用无衬线展示字。
- 适合文学性随笔、个人推演；不适合教程、文档和数据报告。
- Newsreader 是 16pt 光学尺寸实例，展示字号下不做光学修正；衬线展示标题因此不作为默认做法。
- 中文衬线由系统宋体承担（Songti SC / Noto Serif CJK SC / Source Han Serif SC / STSong / SimSun），各平台差异比黑体大，发布前在目标平台检查。

## 15. 已知缺口

1. Outfit 没有斜体字面，拉丁文的 `em`、`i`、英文定理体是浏览器合成的倾斜；JetBrains Mono 只交付正体，`.tok-c` 注释的斜体同样是合成的。Newsreader 有真斜体。
2. 没有为网字声明度量兼容的回退（`size-adjust` 等），`font-display: swap` 换字时可能有布局位移。
3. `text-spacing-trim`、`line-break: strict`、`hanging-punctuation` 均未设置，中文标点挤压与行首禁则依赖浏览器默认。
