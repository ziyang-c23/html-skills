# 外部设计研究：从高标准作品提取可实施机制

研究日期：2026-11-23。案例结论覆盖 Distill Momentum、Red Blob A*、Pudding Mowing、Pentagram MIT Media Lab、Bruno Simon 等经典交互与出版站点。

研究目标：从获奖网页、瑞士平面设计、数字出版、交互解释、数据可视化、产品设计系统和中文排版规范中，提取**能在静态、可离线 HTML 中实现**的版式、排印、构图、运动与交互机制。每个来源都记录访问方式、核验状态、观察到的事实，以及“采纳 / 改造 / 不采纳”的判断。粉紫色相 315 只是色彩锚点；设计水准以出版级可读性与交互清晰度为准。

---

## 0. 结论先行

1. **阅读质量可以量化，而名站往往不守行长。** 测量了 15 个阅读型页面（第 3 节），正文行长中位数约 80 字符，最长 110。只有 4 个页面稳定不超过 GOV.UK 建议的 75 字符上限（另有 1 个页面两段分别为 72 和 80）。html-style 要比这些参照更严格：英文不超过 75，中文不超过 40 字（WCAG 1.4.8）。
2. **获奖创意站最强的是编排与动画，最弱的是可访问性与性能。** 在读取的 4 个 SOTD 页面中，开发评分 Animations 为 8.4–9.6，Accessibility 为 7.0–7.8，WPO 为 7.0–8.8。4 个“年度最佳”站点的文档高度都等于视口高度（docH=900，即虚拟滚动），内容主要在 canvas/WebGL 里。**采纳它们的尺度反差与开场编排，不采纳它们的滚动与渲染架构。**
3. **辨识度应来自结构，不靠装饰。** 结构指基线网格、编号体系、边栏通道、等宽注释层、句内图例。这五项都能用 HTML/CSS 实现，也都能在打印、离线、减少动态的条件下保留（第 6 节）。
4. **中文排版有权威底稿。** W3C clreq 给出行长 17–40 字（横排最大 48 字）、段首缩进两字、标题“占行”、中西文间距不超过 1/4 字宽等规则。`text-autospace` 已标为 Baseline 2025，`text-spacing-trim` 仍属实验特性，只能作为渐进增强。

---

## 1. 证据口径与环境

| 代号 | 含义 |
|---|---|
| 【T】 | 用 `web_fetch` 取得服务器 HTML 文本（不执行脚本） |
| 【S】 | 读取源码、CSS 或规范原文 |
| 【R】 | `web_fetch` 可达后，在无头 Chromium（Playwright 1.65，headless，1440×900，DPR 1）打开同一 URL：读取 computed style，统计每行字符数（逐字符取 rect、按换行计数，取段落前 ≤9 行的中位数），并截首屏与指定滚动位置 |
| 【A】 | 另一轮检索用 `web_fetch` 取得文本后摘录；其中关键数值又用 Chromium 文本抓取复核过的，标为【A✓】 |
| 【JS】 | 可达，但服务器 HTML 无正文（内容由脚本生成） |
| 【×】 | 不可达（状态码见各条） |
| 推导 | html-style 自己的设计推断，不是来源事实 |

这批测量有以下限制，读数据时需留意：

- 测量环境为 Linux，没有 PingFang、SF 等 macOS 字体。使用系统字体的站点会被替换为同度量字体，字符数会有 ±2–3 字的出入。
- 截图只覆盖首屏和少量滚动位置，没有评估动画流畅度。外部站点没有做移动端测试。
- 部分截图被 Cookie 横幅遮挡。

测量脚本、截图与一手文本抓取不随本仓库发布；复测方法见第 9 节。

---

## 2. 来源日志

判定的含义：**采纳** 指机制可直接进入 html-style；**改造** 指保留机制但改参数或适用范围；**不采纳** 指与目标冲突。

### 2.1 奖项平台与获奖作品

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| [Awwwards · Sites of the Year](https://www.awwwards.com/websites/sites_of_the_year/) | 【T】列表与 4 个 SOTD 详情页 | 2025 年 SOTY 为 Lando Norris（OFF+BRAND）和 Messenger（abeto）；2024 含 Igloo Inc、Don't Board Me、Opal Tadpole；2023 含 Lusion v3；2022 含 Persepolis Reimagined；2021 含 Pangram Pangram Foundry。SOTD 评分权重为 Design 40% / Usability 30% / Creativity 20% / Content 10%；Developer Award 另评 Semantics/SEO、Animations、Accessibility、WPO、Responsive、Markup | 改造 | 只用作发现入口，同时提供“业界在奖励什么”的数据。评分结构里可访问性不是主权重，所以“获奖”不能当作 html-style 的质量证明 |
| [Persepolis Reimagined](https://persepolis.getty.edu/)（Monks × Getty，SOTD 2022-06-01，7.96） | 【T】只得到标题；【R】首屏截图与测量 | 雾景照片铺满全屏（底色 #252525），中央一句衬线叙事（Maghfirea），下方是圆形“Scroll to continue”，右下角是声音与设置圆钮。docH=900，有 1 个 canvas、2 个 video，是虚拟滚动驱动的 WebGL 场景。开发评分：Animations 9.60、Accessibility 7.40、WPO 7.20 | 改造 | 采纳“章节开场 = 一句话 + 一幅场景 + 明确的继续提示”。不采纳虚拟滚动和整页 WebGL：它们破坏静态可读、打印、离线和键盘导航。开场只占一屏，文本留在 DOM 中，并提供跳过 |
| [Pangram Pangram Foundry](https://pangrampangram.com/)（Locomotive，SOTD 2021-11-11，7.79） | 【T】【R】 | 字体样张就是主视觉：h2 达 169px，行高 1.0（Neue Montreal 600）；卡片里是超大“Aa”加一句 pangram；页面上有 27 个动画在运行；配色 #000 / #9C9C9C / #fff（取自 Awwwards） | 改造 | 采纳“字形即图像”：在展示型页面里，把行高 1.0、约为正文 8–10 倍的大字当作构图主体。不采纳电商卡片墙 |
| [Lando Norris](https://landonorris.com/)（OFF+BRAND，SOTD 2025-11-17，8.18） | 【T】【R】 | 字体为 Mona Sans Variable 和 Brier；h1 为 38/44px、全大写、700 字重；两色 #D2FF00 / #111112；页面有 21 个 canvas、85 个 svg，背景是等高线纹理。文本里有“Please rotate your device, This is a vertical drive.”和“tap to lock / Back to scroll”。开发评分 Accessibility 7.00 | 整体不采纳；局部改造 | 可借鉴“单一高饱和强调色 + 近黑”的强调纪律。强制旋转设备违反 WCAG 1.3.4 Orientation（AA），锁定滚动破坏阅读连续性 |
| [Messenger](https://messenger.abeto.co/)（abeto，SOTD 2025-11-10，7.92） | 【JS】；【R】截图 | 小星球 3D 场景，立体块状字标，只有一个“Begin”按钮；配色 #81BFBC / #C9D5C3；docH=900。开发评分：Animations 9.00、WPO 8.80、Accessibility 7.60 | 不采纳 | 游戏化空间叙事属于作品形态，不适合 html-style 的内容页。沿用早期原型阶段的结论：只有当空间关系本身就是内容时才用 3D |
| [Lusion v3](https://lusion.co/)（SOTY 2023） | 【T】【R】 | 字体为 Aeonik、IBM Plex Mono 和自有的 LusionMono；h1 为 36/39.6px；3D 场景放在大圆角卡片里；栅格交点处有“+”十字准星，并配“SCROLL TO EXPLORE”等等宽小标签；docH=900 | 改造 | 采纳“技术图纸式标注层”（十字准星、等宽小标签），作为精密感的符号来源。不采纳虚拟滚动 |
| [Igloo Inc](https://www.igloo.inc/)（abeto，SOTY 2024） | 【JS】；【R】截图 | WebGL 雪山与冰屋，四角是像素化的等宽 UI 文本；docH=900 | 不采纳 | 文字只是场景的附属，无法离线阅读、打印或检索 |
| [CSS Design Awards](https://www.cssdesignawards.com/) | 【T】 | 每日 WOTD 公开每位评委的 UI、UX、INN（创新）三项分数（例如 2026-11-22 的 WOTD 为 8.25）。未逐个打开获奖作品 | 仅作入口 | 三项分评审结构可以参考；没有作品级证据 |
| [FWA](https://thefwa.com/) | 【T】只拿到页面框架 | 作品列表由脚本加载，文本里只有“Fetch_next”。页面描述称每件作品都有 FWAi 书面点评，并由人类评审定奖 | 不作为证据 | 没有看到任何作品 |
| [Webby Awards](https://www.webbyawards.com/) | 【T】 | 首页和类别目录可达（Websites & Mobile Sites 等）。未检查具体获奖网站 | 不作为证据 | 没有作品级观察 |
| [Godly](https://godly.website/) | 【T】 | 经两次重定向到 recent.design（“Recent — Design Inspiration”） | 不作为证据 | 原 Godly 目录已无法直接访问 |
| [Information is Beautiful Awards](https://www.informationisbeautifulawards.com/) | 【A】 | 由 Data Visualization Society 主办。2024 年共 9 个类别和 7 个特别奖，入围 89 项。展示页可按年份、等级、主题筛选；最新公告是 2024 年获奖名单 | 改造 | 作为数据可视化作品的发现入口；没有逐个打开获奖作品 |

### 2.2 瑞士/国际主义网格及其网页转译

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| Josef Müller-Brockmann《Grid Systems in Graphic Design》（Niggli 1981），[archive.org 全文 OCR](https://archive.org/stream/GridSystemsInGraphicDesignJosefMullerBrockmann/Grid%20systems%20in%20graphic%20design%20-%20Josef%20Muller-Brockmann_djvu.txt) | 【T】+ Chromium 全文抓取后检索 | ① 网格单元（field）高度等于整数行正文，宽度等于栏宽；单元之间的竖向间隔为 1、2 或更多行。② 所有插图、照片、统计图只占 1、2、3 或 4 个单元，原文称“The fewer the differences in the size of the illustrations, the quieter the impression”。③ 经验规则为每行约 7 词，按 7–10 词计算栏宽。④ 对齐算例：2 行 6pt 密排（合计 12pt）对应 1 行“10pt 字 + 2pt 行距”的正文；标题“20pt + 4pt 行距”（24pt）恰好占 2 行；单元内首行贴顶、末行坐底 | 采纳 | 转译为基线单位 L：所有文本样式的行高都取 L 的整数倍或整数分之一，图宽只设不超过 4 档（第 4 节 P1、P4）。本书版权归原出版方，这里只引用规则和短句 |
| Massimo Vignelli《The Vignelli Canon》，[RIT PDF](https://www.rit.edu/vignellicenter/sites/rit.edu.vignellicenter/files/documents/The%20Vignelli%20Canon.pdf) 与 [archive.org 文本](https://archive.org/stream/thevignellicanon/Vignelli,%20Massimo%20%7C%20The%20Vignelli%20Canon_djvu.txt) | PDF 可达但只返回截断的二进制；改读文本版【T】 | ① 栏距与模块间距“ideally the size of a line of type”。② 字号随栏宽变化：栏宽 ≤70mm 用 8/9–10/11pt，≤140mm 用 12/13、14/16pt，更宽用 16/18、18/20pt。③ “no more then two type sizes on a printed page”；标题常为正文的 2 倍（10pt 对 20pt）；各级标题同字号、只加粗，上空一行下空零，或上二下一。④ 分隔线分两级：2pt 分大段，½–1pt 分条目；“Type should always hang from the ruler”。⑤ 批评“stripes and swash of color splashed across pages for no reason” | 采纳 | 以下几条直接进入网格与表格规范：两字号纪律、文字挂在分隔线下、分隔线两级粗细、栏距等于一行 |
| Jen Simmons Experimental Layout Lab · [“A Vignelli Layout”](https://labs.jensimmons.com/2017/01-021.html) | 【T】【R】 | CSS Grid 4 栏，每栏 332px，间距 22.4px；正文 Helvetica 19.2/26.88px（1.4），占 2 栏，每行 77–83 字符；大幅肖像占另外 2 栏，与正文首行顶端对齐 | 改造 | 说明“文字块与图块顶对齐”的瑞士式构图可以用纯 CSS Grid 实现。但行长偏长且不涉及中文，html-style 改用 34–38em 的正文栏，图块跨栏 |

Emil Ruder《Typographie》和 Armin Hofmann：只检索到书商和百科类二手资料，未取得一手文本，不作为证据。

### 2.3 数字出版与学术出版

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| [Tufte CSS](https://edwardtufte.github.io/tufte-css/) | 【T】；【S】[tufte.css](https://edwardtufte.github.io/tufte-css/tufte.css)；【R】 | 根字号 15px，正文 1.4rem/2rem（即 21/30px），`section > p` 宽 55%。侧注用 `float:right; width:50%; margin-right:-60%`，字号 1.1rem、行高 1.3；视口 ≤760px 时侧注隐藏，改用 checkbox + label 切换。页面底色 #fffff8、文字 #111，“reserving color for specific, careful use in figures”。链接与正文同色，只加下划线；用 `newthought` 小型大写开启新段；全宽图占 90%；只支持两级标题，引用 Feynman 讲义作为论据。1440px 宽实测：正文 693px，约 80 字符/行；侧注 347px，16.5/21.45px | 采纳侧注机制、两级标题、颜色留给图；改造窄屏行为 | 窄屏隐藏侧注的做法被 Gwern 评为“defeats the point”，也与“不把信息藏起来”的原则冲突。html-style 在窄屏默认展开侧注，并收紧行长 |
| Distill：[写作指南](https://distill.pub/guide/)、[template 布局源码](https://raw.githubusercontent.com/distillpub/template/master/src/styles/styles-layout.css)、[GNN 文章](https://distill.pub/2021/gnn-intro/) | 【T】【S】【R】 | 具名网格线：screen / page / middle / text / gutter / kicker。视口 ≥1180px 时列宽 60px、列距 32px，各区宽度：text 8 列（实测 704px）、middle 10 列（推算 888px）、page 12 列（推算 1072px）、gutter 2 列（推算 152px）。布局类为 `.l-body / .l-middle / .l-page / .l-screen`，各有 `-outset` 变体，另有 `.side`。aside 为 12px/1.6em，60% 黑。实测正文 16.96/28.83px（1.7），约 90–93 字符/行；图注 13/19.5px，60% 黑。首屏是“Layer 0–3”小多图。引用为数字 [n]，悬停显示详情 | 采纳网格；改造引用与行长 | 具名网格线加有限的宽度档位，是 html-style 图宽规则的工程原型。数字引用不能只靠悬停，要能用键盘和触屏展开；行长收到 ≤75 |
| The Pudding《[The Afterlife of Pi](https://pudding.cool/2026/11/pi/)》（2026-11） | 【T】【R】 | 1440px 宽时正文 32/48px，栏宽 800px，每行 56–58 字符；标题 144px，年份“1853 / 1872 …”作章节标题（115px）。人物肖像缩略图内联在名字旁，点开有简介卡。每个交互图都配有 Play / Restart、速度三档（slow / medium / fast）、Step 滑杆和“Text description”；柱状图下附“Digit / Count”数据表，并注明“Dotted line marks …”；首个动画有“Pause animation”；另有目录和“Skip ahead”跳转 | 采纳交互配套；改造字号 | 采纳“动态图三件套”（控制条 + 文本描述 + 数据表）和“跳过长推导”链接。32px 正文对中文长文过大，“大字号叙事”只用于叙事和展示场景 |
| [Works in Progress](https://worksinprogress.co/issue/accidental-discoveries/) | 【T】【R】 | 暖纸色 #fff7f4；正文 Editor 18/27px，栏宽 728px，每行 83–85 字符；元信息和导航用 GT America Mono。左栏是 330px 的目录，右栏是 252px 的“reference column”（含 Translate）。整幅插画开篇；导航条是细线框住的等宽标签；插画作者署名放在文末 | 改造 | 采纳“衬线叙事 + 等宽元数据”的双声部，以及左导航、右参照的两侧栏结构；收紧行长 |
| [Increment](https://increment.com/planning/planning-with-requests-for-comments/)（Stripe 出版，最后一期为 2021 年 11 月第 19 期） | 【T】【R】 | 6 栏网格，列距 6.67%；正文 Tiempos Text 18/31.5px（1.75），栏宽 819px，每行 91–94 字符。文中某句会再次以蓝色无衬线大字作为引语（pull quote），上下各一条细线。“Also in this issue / From issue 15”卡片插在正文左侧；期号作为导航编号；作者与插画作者并列署名 | 改造 | 把“相关阅读”嵌进边栏，适合课程和系列笔记。引语只在叙事长文中使用，且必须是文内原句 |
| [Quanta Magazine](https://www.quantamagazine.org/what-is-the-metabolism-first-theory-for-the-origin-of-life-20261111/) | 【T】【R】 | 标题 Noe Display 40/46px；正文 Merriweather 16/30px（1.875），栏宽 560px，每行 68–74 字符；三栏为 370 / 560 / 370px。左栏放作者、日期、标签和“View PDF/Print Mode”，右栏放补充内容；头图是全宽视频；另有“Related”块；栏目标签 13px、大写、字距 2.6px | 采纳 | 在所测编辑站点里，它是少数同时做到窄正文（≤75 字符）和宽两侧栏的科学刊物，可作学术与科普文章的直接参照。“打印模式”入口值得保留 |
| [Stripe Press 首页](https://stripe.press/) 与 [Poor Charlie's Almanack 数字版](https://stripe.press/poor-charlies-almanack) | 首页【T】；数字版【JS】+【R】截图 | 首页用方括号和键盘提示做标签：“[Esc] to home”“[ B ]ooks [ M ]ultimedia”“+ More info +”。数字版的目录用巨型窄体衬线数字排出章节号“01/02/03 … 09/10/Eleven”；右侧标题逐级缩进成阶梯；罗马体中插入斜体的“by / and”；等宽 UI 如“[BUY] [LISTEN] [BERKSHIRE MODE]”“[•] AUDIOBOOK [1.5X]”。字体为 Cardinal Fruit 与 Suisse Mono | 改造 | 辨识度最强的参照之一：编号本身就是构图（第 6 节）。但数字版 HTML 没有正文，无法离线检索；html-style 必须把目录和正文都写进 DOM |
| [Bloomberg Graphics](https://www.bloomberg.com/graphics/2026-cop31-climate-change-defies-efforts-to-predict-impact/) | 【T】可达；【R】被 Chromium 403（“Are you a robot?”）拦截 | 从文本可见：图片说明的结构是描述句加“Photographer: … / Getty Images”；三位作者署名加日期；文末列出“Edited by … Photos edited by … With assistance from …” | 改造 | 采纳“先描述、后来源”的两段式图注和文末制作名单。视觉部分未核实 |
| [FT Visual Vocabulary](https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary) | 【T】 | 按数据关系分 9 类：Deviation、Correlation、Ranking、Distribution、Change over Time、Part-to-whole、Magnitude、Spatial、Flow；每类列出图形和使用提醒（例如 Column“Must always start at 0”）。有简体中文 PDF；© FT，保留所有权利 | 改造 | 按“读者要比较的关系”选图，与“图注首句说明比较什么”的规则一致。不复制海报本身 |
| [arXiv HTML 论文（LaTeXML）](https://arxiv.org/html/1706.03762) 与 [官方说明](https://info.arxiv.org/about/accessible_HTML.html) | 【T】【R】 | 左侧是编号目录（1、3.2.1 …）；单栏 800px，正文 16/24px，约 110 字符/行；公式用 MathML（加载了 STIX Two Math），式号 (1) 右对齐；图注带“Figure 1:”前缀；页面有“Report Issue”。官方称 HTML“won't present as compactly… This is by design”，优先保证可访问性 | 采纳结构与 MathML；不采纳行长 | 编号、式号与 MathML 可直接用于论文笔记；110 字符的行长不可取 |
| Gwern.net：[Design](https://gwern.net/design)、[Sidenotes](https://gwern.net/sidenote) | 【T】【R】 | 设计原则：“semantic zoom”（标题 → 摘要 → 边注 → 正文 → 折叠内容 → 弹出预览）；“visual differences should be semantic differences”；“hierarchies & progressions should come in cycles of 3 (eg. bold > italics > smallcaps)”；“you must earn your ornaments”。比较了 17 种侧注实现，推荐 Tufte-CSS 式的静态侧注：默认显示，窄屏改为内嵌展开（pop-in）。正文 Source Serif 4，约 19–20/31–32px，两端对齐加断字；用首字下沉和小型大写 | 采纳语义缩放、三级层次、装饰须有用；改造弹出预览 | 离线单页不需要链接弹出预览；可用 `details` 折叠和附录实现同样的语义缩放 |
| Ink & Switch《[Local-first software](https://www.inkandswitch.com/essay/local-first/)》 | 【A】【R】 | 网格为正文 664px + 间距 32px + 边栏 200px；正文 Merriweather 16/24px，两端对齐；边注和图注同为 13/20px，都放在边栏。表格附“✓ / — / ✗”图例；文首有“Please cite it as”和 DOI；署名 4 位作者，并注明日期 | 采纳 | 研究型长文的直接模板：边栏同时承载边注和图注，引用格式放在文首 |
| [NYT Upshot](https://www.nytimes.com/section/upshot)；Reuters Graphics | NYT【×】403；Reuters [栏目页](https://www.reuters.com/graphics/)【T】可达，文章页【×】401 | — | 未核实 | 没有作品级证据，不引用 |

### 2.4 交互解释

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| Bartosz Ciechanowski《[Moon](https://ciechanow.ski/moon/)》 | 【A】【R】 | 浅灰纸面 #f8f8f8，深灰字 #444；正文 IBM Plex Sans 19.2/30.72px（1.6），栏宽 704px，每行 78–83 字符。进入太空段落时，整段背景转黑、文字转 #ddd，文字栏宽不变。正文里的名词按图中对象着色（截图可见“planet”“another body”“figurine”），等于把图例写进句子。有拖动视角、时间滑杆（“scrub through time”）、播放键、幽灵轨迹和预测路径。作者明确声明夸张处理（“I'm drawing the arrows much larger …”），措辞随输入设备切换（clicking / tapping）。页面共 120 个 canvas | 采纳 | 采纳三点：名词着色即图例、声明夸张、正文栏宽不变的“场景段落”。改造实现方式：canvas 换成 SVG 或预渲染的静态首帧，以满足离线和打印 |
| Red Blob Games《[Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)》 | 【A】【R】 | 正文 Iowan Old Style 20/30px，栏宽 660px；标题用 Avenir。章节标题是带六边形纹理的色带。句中按钮“flat top / pointy top”可直接切换图和代码；288px 宽的图浮在正文右侧。页面提示“File → Save As (preserves interactivity) or File → Print (loses interactivity)”；维护日期写作“Mar 2013 – Apr 2026” | 采纳；章节色带改造 | 采纳句中控件、离线保存提示和长期维护日期。章节色带改为品牌色细带 |
| Bret Victor《[Up and Down the Ladder of Abstraction](https://worrydream.com/LadderOfAbstraction/)》 | 【A】【R】 | 开篇是梯子与小车的插画；导言排成两栏，13px PT Sans 灰字；侧注 11px，#aaa。用时间滑杆代替实时播放（“We must not be slaves to real time”），点击滑杆可锁定参数；悬停下层图时，上层对应轨迹高亮。比例尺含义直接写在正文中（red fast → black → white slow） | 采纳交互；不采纳字号与灰度 | 采纳可拖的时间轴、参数锁定和写进正文的比例尺。11–13px 浅灰正文的对比度不足 |
| [Seeing Theory](https://seeing-theory.brown.edu/basic-probability/index.html)（Brown） | 【A】【R】 | “Flip the Coin / Flip 100 times”这类单次与批量按钮成对出现；真实概率条可以拖动；正文写明颜色角色（估计值为绿色，真值为蓝色）。每章可下载 PDF；站点标注“archived for reference”。浅蓝底，Assistant 18/25.2px | 采纳 | 单步与批量成对的控件，适合统计和课程类内容 |
| Mike Bostock《[Visualizing Algorithms](https://bost.ocks.org/mike/algorithms/)》 | 【A】【R】 | 图宽 960px，宽于 720px 的正文；正文 PT Serif 16/24px，约 104 字符/行；标题 PT Sans 64px、300 字重、字距 −2px。原文称“static displays that show everything at once can be even more effective”，并用连环画式的关键帧排列；图例放在图内；披露动画以“fifty times the speed”播放，也披露了旧版色标的 bug；边注 13px | 采纳机制；不采纳行长 | 采纳动画与小多图并置，以及速度与误差的披露 |
| Nicky Case《[The Evolution of Trust](https://ncase.me/trust/)》 | 【JS】只有“loading…”和 38 个社区翻译链接；[首页](https://ncase.me/)声明作品以 CC0 公共领域开放 | — | 不作为版式证据 | 结构未核实；只记录“社区翻译入口”这一做法 |
| [Explorable Explanations](https://explorabl.es/) | 【JS】列表靠脚本加载，页面写明“there's no tracking code” | — | 仅作入口 | — |

### 2.5 数据可视化实践

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| Datawrapper · Lisa Charlotte Muth《[What to consider when choosing colors](https://www.datawrapper.de/blog/colors)》 | 【A✓】 | “If you need more than seven colors … consider using another chart type”；“Consider the color grey as the most important color in Data Vis”。作者建议文字与底色的对比度大字 ≥2.5、小字 ≥4，低于 WCAG 正文 4.5:1 的要求。渐变在黑白下也要可读；发散色的中点用浅灰而不是白；同一变量跨图同色；做色盲检查 | 采纳；对比度改造 | 采纳总色数 ≤7、灰为默认、渐变黑白可读。对比度下限改按 WCAG 4.5:1 |
| Edward Tufte《[Sparkline theory and practice](https://www.edwardtufte.com/notebook/sparkline-theory-and-practice-edward-tufte/)》 | 【A】 | “small intense, simple, word-sized graphic”；示例 sparkline 只占“14 letterspaces”。正常区间画成灰带，最新值用色点标出并在右侧写数值；按平均 45° 斜率（banking）决定宽高比；不加数据框 | 采纳 | 数据报告和项目复盘里可用句内 sparkline：高 1em，宽约 8–14 字 |
| Our World in Data · [Life expectancy](https://ourworldindata.org/grapher/life-expectancy) | 【A】【R】 | 图表组件有 Table / Map / Line / Bar 标签页；右栏实体列表带数值和勾选框；时间轴滑杆带播放；每条线末端直接标注地区名；图下有“Data source”行以及 Download、Share、全屏按钮。元数据含单位、日期范围、Last updated、Next expected update，提供简短和完整两种引用；下载包含 CSV、JSON 元数据和 README；OWID 自产数据采用 CC BY | 采纳 | 数据报告需要“图—表—来源—引用—下载”闭环；线端直接标注可以替代图例 |
| Nadieh Bremer · [Visual Cinnamon](https://www.visualcinnamon.com/about/) | 【A】 | 流程为“Data + Goals → Sketching + Design → Creation + Iteration”，主张“starting from the actual data … rather than using generic charts” | 采纳为流程原则 | 定制图形应从数据出发，而不是先套图表模板 |
| [Observable Plot](https://observablehq.com/plot/)；[Flourish](https://flourish.studio/)；[Shirley Wu](https://shirleywu.studio/) | Plot【×】429（Vercel 安全检查）；Flourish【A】首页可达；Shirley Wu【JS】 | Flourish 首页称“Flourish stories … multi-step explainers” | 未核实 | 没有足够的作品级证据 |

### 2.6 产品与编辑设计系统

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| GOV.UK Design System：[Type scale](https://design-system.service.gov.uk/styles/type-scale/)、[Layout](https://design-system.service.gov.uk/styles/layout/)、[Paragraphs](https://design-system.service.gov.uk/styles/paragraphs/)、[Spacing](https://design-system.service.gov.uk/styles/spacing/) | 【T】；Spacing 为【A】 | 正文 19px/25px（视口 ≥640px 时）；所有行高都是 5px 的倍数，以形成“consistent vertical rhythm”；导语段 24/30px，每页最多用一次。“三分之二”（two-thirds）布局使每行“no more than 75 characters”；默认最大页宽 1020px；间距刻度为 0/5/10/15/20/25/30/40/50/60，小屏缩减 | 采纳 | 采纳行高取统一倍数、导语每页一次、75 字符上限 |
| IBM Carbon · [Type sets](https://carbondesignsystem.com/elements/typography/type-sets/) | 【T】 | 两套字级：productive 基准 14px，expressive 基准 16px。body-02 为 16/24；code-02 为 14/20（Plex Mono）；label-01 为 12/16，字距 .32px；fluid display-04 为 92/102、Light、字距 −0.64px。容器内用固定字号的标题，页面层级用流式（fluid）标题 | 采纳 | 两套密度分别对应 html-style 的工程文档页和叙事页 |
| IBM Carbon · [Motion](https://carbondesignsystem.com/building-blocks/foundations/motion/overview) | 【A✓】 | 标准曲线：productive 为 cubic-bezier(0.2,0,0.38,0.9)，expressive 为 (0.4,0.14,0.3,1)。进入曲线为 (0,0,0.38,0.9) / (0,0,0.3,1)，退出曲线为 (0.2,0,1,0.9) / (0.4,0.14,1,1)。时长 token 为 70/110/150/240/400/700ms，微交互 90–120ms；“Reserve expressive motion for occasional, important moments”。编排规则【A】：错峰 20ms，总时长 ≤500ms；顺序为外壳 → 静态正文 → 动态内容 → 主操作 → 数据可视化；运动路径沿网格，不走斜线 | 采纳 | 与已有的时长阶梯兼容，补上两族曲线和编排时长上限 |
| Vercel Geist · [Typography](https://vercel.com/geist/typography) | 【A】【R】 | 用类名记录字级：Heading 72 … 14；Label 20 … 12（单行，紧行距）；Copy 24 … 13（多行，较松行距）；另有 Tabular、CAPS 修饰。实测文档页 h1 为 40/48px，字距 −2.4px（−0.06em） | 改造 | 把“Label 单行行高”和“Copy 多行行高”分成两个角色，让控件标签与正文分开 |
| Linear：[首页](https://linear.app/)、《[How we redesigned the Linear UI](https://linear.app/now/how-we-redesigned-the-linear-ui)》 | 【A】【R】 | 主题只由 base、accent、contrast 三个变量在 LCH 空间生成（原先是 98 个变量）；标题用 Inter Display。实测：近黑底 #08090a；h1 64/64px，字重 510，字距 −1.408px（−0.022em），h2 48/48px 字距同比例。Berkeley Mono 小号大写标签；线框插图编号“FIG 0.1 / 0.2 / 0.3”；标题句分两色（白色主句 + 灰色续句） | 改造部分；不采纳 Hero | 改造采用三变量主题、FIG 编号和两色标题。不采纳“产品截图 Hero + 客户 Logo 墙”用于内容页 |
| Apple HIG · [Typography](https://developer.apple.com/design/human-interface-guidelines/typography) | HTML 为【JS】；读取页面所链的 .md 版本【A】 | iOS 正文 17/22pt，Large Title 34/41pt；macOS 正文 13/16pt。SF Pro 的字距随字号变化（17pt 时为 −0.43pt）。原文“avoid Ultralight, Thin, and Light font weights” | 采纳 | 正文不用 Light 字重；展示字号随字号调整字距 |
| Material Design 3 · [Motion tokens](https://m3.material.io/styles/motion/easing-and-duration/tokens-specs) | 【JS】 | 正文取不到，数值只出现在搜索摘要里 | 未核实 | 不引用其数值 |

### 2.7 中文排版

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| W3C《[中文排版需求 clreq](https://www.w3.org/TR/clreq/)》（2026-11-04 Group Note Draft） | 【T】+ Chromium 全文抓取后检索 | ① 书籍正文行长参考 17–40 字；最少不宜少于 10 字，横排最多不宜超过 48 字。② 段首缩进标准为两个汉字，多栏窄栏可缩一字。③ 传统上段落之间不加间距，空一行表示一节结束；如果不缩进而改用段距，就不宜再用空行分节。④ 汉字与西文、数字之间的间距不超过 1/4 字宽，行首行尾不加。⑤ 按 GB/T 15834，行尾全角点号缩为半宽；相邻两个标点合计 2 字宽时压缩为 1.5（风格允许时可压到 1）。⑥ “孤字不成行”：段落末行至少两字。⑦ 标题按“占行”设计：例如单行标题占三行，取行的整数倍。⑧ 横排时图宽尽量等于版心或栏宽。⑨ 中国大陆横排用弯引号。⑩ 大多数中文出版物不悬挂行尾点号 | 采纳 | 作为中文规则的权威底稿 |
| WCAG 2.2 · [SC 1.4.8 Visual Presentation](https://www.w3.org/TR/WCAG22/#visual-presentation)（AAA） | 【T】 | 要求提供机制，使得：“Width is no more than 80 characters or glyphs (40 if CJK)”；不两端对齐；行距 ≥1.5；段距 ≥1.5 倍行距。Note 2：不同书写系统可以按自身惯例处理 | 采纳 | 中文每行 ≤40 字作为硬上限。依据 Note 2 和 clreq，中文段落可以两端对齐，英文段落左对齐 |
| [heti 赫蹏](https://github.com/sivan/heti)，`lib/_variables.scss` 原始源码 | 【A✓】（变量文件已复核） | `$line-length: 42em`；正文 16px、行高 1.5，块单位 24px；h1–h6 为 32/24/20/18/16/14px，行高 48/36/36/24/24/24px（都是 12 的倍数）；段首缩进 2em；字距分 0.01 / 0.02 / 0.05em 三档。以下为【A】：中文正文字距 0.02em，h1–h3 为 0.05em；中文斜体改成加粗；默认引号「」；标点挤压和中西文间距依赖 `heti.autoSpacing()` 脚本；MIT 许可 | 改造 | 采纳“块单位等于正文行高，标题行高取其倍数”和中文正文的微正字距。42em 行长偏长（≈42 字，超过 WCAG 的 40），html-style 改用 34–38em；不依赖 JS 间距脚本 |
| [Han.css](https://github.com/hanzipro/han.css) | 【A】 | 分三层：语义样式标准化、文字设计、高阶排版；按 `:lang` 修正样式，JS 可选；最后修改于 2016-03-19；MIT 许可 | 参考 | 采纳“用 lang 属性驱动样式，而不是滥用 !important”。项目已停止更新 |
| [中文文案排版指北](https://github.com/sparanoid/chinese-copywriting-guidelines) | 【A】 | 中英文之间、中文与数字之间加空格；数字与单位之间加空格（° 和 % 除外）；全角标点与其他字符之间不加空格；不重复使用标点；数字用半角 | 改造 | 作为写作规范。渲染层优先用 `text-autospace`；与手工空格同时使用时，是否会出现双重间距需要实测 |
| MDN [`text-autospace`](https://developer.mozilla.org/en-US/docs/Web/CSS/text-autospace) / [`text-spacing-trim`](https://developer.mozilla.org/en-US/docs/Web/CSS/text-spacing-trim)；[Chrome i18n 博客](https://developer.chrome.com/blog/css-i18n-features) | `text-autospace` 为【A✓】；其余【A】 | `text-autospace`：MDN 标注“Baseline 2025 … Since November 2025”；`normal` 等于 ideograph-alpha + ideograph-numeric。Chrome 博客称，已有显式空格的位置不再插入。`text-spacing-trim`：MDN 标注“Limited availability … Experimental”；Chrome 123 起提供 normal、space-all、space-first、trim-start 四个值；字体必须含 OpenType `halt` 或 `chws` 特性才生效 | 采纳为渐进增强 | 需要在 macOS 的 Safari/Chrome 和目标中文字体上实测；不在 HTML 里手工插入半宽标点 |

### 2.8 运动、滚动与可访问性规范

| 来源 | 核验 | 观察（事实） | 判定 | 理由（推导） |
|---|---|---|---|---|
| WCAG 2.2 · [2.2.2 Pause, Stop, Hide](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)（A）与 [2.3.3 Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)（AAA） | 【A】 | 自动开始、持续超过 5 秒、并与其他内容同时呈现的运动，必须能暂停、停止或隐藏；因滚动进入视口而开始的内容也算“自动开始”。由交互触发的运动动画应当可以关闭，除非它是必要的；视差通常被视为非必要 | 采纳 | 作为硬约束 |
| NN/g《[Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)》 | 【A】 | 多数受试者“at least mildly disoriented”；改变滚动速度或方向、同时又在变换文字时，可用性最差；移动端更严重。结论：“scrolljacking leads to more user pain than benefits” | 采纳 | 作为反模式的依据 |
| The Pudding · [Scrollytelling 系列](https://pudding.cool/process/how-to-implement-scrollytelling/)（2017） | 【A】 | 原文称 scrollytelling“does not alter scroll behavior, but simply monitors it”。sticky 图在若干步骤内固定，之后释放；触发线设在视口 50% 处；Scrollama 用 IntersectionObserver 实现。移动端建议“keep it scrolly, or stack it”，并提醒“don't use vh” | 采纳 | 允许“监视滚动”的步进叙事，禁止“劫持滚动” |

---

## 3. 横向测量与本地实验

### 3.1 阅读型页面的正文实测（1440px，首屏正文段落）

| 页面 | 正文字体 | 字号/行高 px | 行高比 | 正文宽 px | 字符/行（中位） | 纸/墨 |
|---|---|---|---|---|---|---|
| Tufte CSS | ET Book | 21 / 30 | 1.43 | 693 | 80 | #fffff8 / #111 |
| Distill GNN | 系统无衬线 | 16.96 / 28.83 | 1.70 | 704 | 90–93 | 白 / 黑 80% |
| Pudding · Pi | Times（系统） | 32 / 48 | 1.50 | 800 | 56–58 | 白 / 黑 |
| Works in Progress | Editor | 18 / 27 | 1.50 | 728 | 83–85 | #fff7f4 / 黑 |
| Increment | Tiempos Text | 18 / 31.5 | 1.75 | 819 | 91–94 | #f2f2f2 / 黑 |
| Quanta | Merriweather | 16 / 30 | 1.875 | 560 | 68–74 | 白 / #1a1a1a |
| arXiv HTML | rival-sans | 16 / 24 | 1.50 | 800 | 110–111 | 白 / 黑 |
| Gwern（首段，目录框旁） | Source Serif 4 | 19 / 31 | 1.63 | 481 | 54–56 | 白 / 黑 |
| Ink & Switch | Merriweather | 16 / 24 | 1.50 | 约 664（p 元素 864 含边栏） | 79–81 | #fcfcfc / 黑 |
| Ciechanowski · Moon | IBM Plex Sans | 19.2 / 30.72 | 1.60 | 704 | 78–83 | #f8f8f8 / #444；太空段为黑 / #ddd |
| Red Blob · Hexagons | Iowan Old Style | 20 / 30 | 1.50 | 660 | 78（首段） | 白 / #333 |
| Bostock · Algorithms | PT Serif | 16 / 24 | 1.50 | 720 | 104 | #fcfcfa / #333 |
| Seeing Theory | Assistant | 18 / 25.2 | 1.40 | 490 | 56–64 | #d6effa / 黑 |
| Bret Victor · Ladder | PT Sans | 13 / 21.45 | 1.65 | 400（两栏） | 72–80 | 白 / #696969 |
| Jen Simmons · Vignelli | Helvetica | 19.2 / 26.88 | 1.40 | 686 | 77–78 | 白 / #222 |

读法（推导）：

- 字号 16–21px、行高比 1.4–1.9 是主流。阅读质量的差距主要不在字号，而在行长。
- 15 个页面里只有 4 个稳定不超过 75 字符（Pudding、Quanta、Gwern 首段、Seeing Theory），Bret Victor 两段分别为 72 和 80。行长纪律是 html-style 可以“高于参照”的地方。
- 纸面普遍不用纯白（#fffff8、#fff7f4、#f8f8f8、#fcfcfa、#fcfcfc），说明 Blog 的 #faf1f9 粉紫纸面符合高水准出版的通行做法。

### 3.2 本地实验：Outfit 17px 下行宽与字数的换算

方法：在 Chromium 中加载仓库自带的 `outfit-latin-variable.woff2`，中文回退到 Noto CJK SC，字号 17px，行高 1.8，按 em 设定 max-width 后统计每行字数。

| max-width | px | 英文字符/行（中位） | 中文字/行 |
|---|---|---|---|
| 32em | 544 | 70 | 32 |
| 34em | 578 | 75 | 34 |
| 36em | 612 | 81 | 36 |
| 38em | 646 | 85 | 38 |
| 40em | 680 | 89 | 40 |
| 42em | 714 | 94 | 42 |

结论（推导）：

- Outfit 字面偏窄，同一个 em 宽度下，英文字符数大约是中文字数的 2.2 倍。
- 当前 token `--measure: 42rem` 等于 672px，在 17px 正文下约 39.5em，对应英文约 88 字符、中文约 39 字：英文偏长，中文接近 WCAG 40 字的上限。
- **34em 能同时满足“英文 ≤75”和“中文约 34 字”。** 纯中文叙事可放宽到 36–38em。

---

## 4. 综合：html-style 的 15 条可实施原则

数值都是推导出的建议，附注来源依据；正式写入 `tokens.css` 之前，需要在真实页面的 1440 / 1280 / 768 / 390 四种宽度下验证。

**P1 基线单位 L 统一垂直节奏。**

- 取 L = 30px（`--line: 1.875rem`），配合 17px 正文，行高比约 1.765。依据：Blog 实测 16/28 为 1.75；Quanta 1.875；Increment 1.75。
- 小号文字（图注、侧注、标签）行高取 20px，即 2/3 L：3 行小字等于 2 行正文。这是 Müller-Brockmann“6pt 两行对 10/12 一行”的同构关系。
- 间距刻度用 10px 的倍数：10 / 20 / 30 / 60 / 90 / 120。GOV.UK 用 5px 倍数、heti 用 24px 块单位，原理相同。
- 单行标题的标题块（上空 + 行高 + 下空）取 L 的整数倍，对应 clreq 的“占行”。例：h2 32/40px，上空 60、下空 20，合计 120 = 4L；h3 21/30px，上空 30，合计 60 = 2L。

**P2 行长双约束。**

- 正文 `max-inline-size: 34em`：按本地实测，英文约 75 字符、中文 34 字。纯中文叙事允许 36–38em。
- 中文一律 ≤40 字（WCAG 1.4.8），且不少于 17 字（clreq 书籍下限的参考值）。英文 ≤75（GOV.UK）。
- 用 `em` 而不用 `ch`：`ch` 是“0”的宽度，与中文字宽不对应。
- 侧栏和图注的宽度不受此约束。

**P3 两字号纪律加展示字号跳跃。**

- 运行文本区只用三个字号：正文 17px、辅助 14px、小标题 21px（约 1.25 倍）。h2 约 32px（约 1.25³ 倍）。依据 Vignelli“每页不超过两个字号，标题为正文 2 倍”。
- 展示字号不放在模数上，按构图取正文的 4–6 倍（约 68–104px），行高 1.0–1.05。参照比例：Pudding 标题与正文为 144:32 = 4.5；Bostock 为 64:16 = 4；Pangram 样张标题 169px。
- 西文展示字距取 −0.02 至 −0.045em（Linear −0.022em，Geist −0.06em @40px，现有 token −0.045em）；中文标题取 0 至 +0.05em（heti）。
- 正文不用 Light 字重（Apple HIG）。

**P4 具名网格线与不超过 4 档的图宽。** 仿照 Distill 的具名网格线：

```css
grid-template-columns:
  [screen-start] minmax(var(--gutter), 1fr)
  [page-start] minmax(0, 8rem)
  [wide-start text-start] minmax(0, 34em)
  [text-end] var(--line)
  [margin-start] minmax(0, 14rem)
  [margin-end wide-end] minmax(0, 8rem)
  [page-end] minmax(var(--gutter), 1fr)
  [screen-end];
```

图只能落在 text / wide / page / screen 四档，对应 Müller-Brockmann“图只占 1–4 个单元，尺寸差异越少越安静”。栏距等于 L（Vignelli）。

**P5 边栏是第二阅读通道。**

- 视口 ≥1200px 时，边栏宽 200–240px，文字 14/20px，墨色取 `--muted`。边栏承载编号侧注、无号边注（段落提要，Gwern 用法）、图注、定义、引文和“另见”。
- 侧注顶端与引用所在行对齐。依据：Tufte、Distill、Ink & Switch、Quanta、WIP。
- 视口 <1200px 时，侧注改为紧随段落的内联块，默认展开，不隐藏，也不依赖悬停（Gwern 对 Tufte CSS 窄屏隐藏的批评）。
- 只用 CSS 定位（`grid-column: margin`，或 Tufte 式 float 加负外边距），不用 JS 排布。单条侧注超过约 8 行时，改写进正文或附录。

**P6 图宽与图注规则。**

- 图宽取满足下面两个条件的最小一档：最小标签在屏幕上的实际字号 ≥12px（viewBox 字号 × 缩放比），关键数据可分辨。
- 图注分两段：首句说明读者该比较什么，末行写来源、方法和许可。依据：Bloomberg、OWID、Ink & Switch。
- text / wide 宽的图，图注放在图下，与正文左缘对齐，宽度不超过正文栏。page 宽的图如果旁边有边栏，图注放进边栏，与图顶对齐（Tufte、Ink & Switch）。
- 数据图提供可展开的数据表（Pudding、OWID）。

**P7 编号体系。**

- 用 CSS counters 编号。章节最多两级，再配合 newthought 式段首（Tufte 引 Feynman 讲义作依据）。
- 图、表、公式按章编号（如 2.3）；式号右对齐（arXiv）。
- 引用用数字 [n]，可以点击和聚焦展开（改造 Distill 只靠悬停的做法）。
- 叙事长文可以用年份、地点等“内容型编号”作章节标题（Pudding 的 1853）。
- 系列和课程用两位数章节号“01”作为视觉符号（Stripe Press，见第 6 节）。

**P8 色彩：纸、墨、单强调，灰为默认。**

- 保留粉紫纸面 #faf1f9 和正文 #363039。颜色首先留给图（Tufte）。
- 数据配色：灰色作语境，加 1 个主题色和不超过 5 个类别色，总数 ≤7（Datawrapper）。渐变在黑白下可读；发散色中点用浅灰。
- 正文对比度 ≥4.5:1（WCAG 1.4.3）。
- 主题由三个输入生成：base（色相 315 的低彩度纸色）、accent（#715483）、contrast。这借用 Linear 的 LCH 思路，在 tokens.css 内用 OKLCH / `color-mix()` 推导；浏览器支持需实测。

**P9 着色名词即句内图例。**

- 正文提到图中对象时，名词使用与该对象相同的颜色，并加下划线或色块，以免只靠颜色区分（WCAG 1.4.1）。
- 聚焦或悬停该词时，图中对应对象高亮。
- 比例尺的含义写进正文。依据：Ciechanowski、Seeing Theory、Bret Victor。

**P10 交互图配套与诚实标注。**

- 每个动态或可操作的图都配三样东西：
  - 控制条：播放/暂停、单步、重置、速度、时间或参数滑杆（Pudding、Ciechanowski、OWID）；
  - 文本描述（Pudding）；
  - 数据表或源数据下载（OWID）。
- 统计类操作把单步与批量按钮成对提供，如“抛 1 次 / 抛 100 次”（Seeing Theory）。
- 控件可以嵌在句子里，也可以用链接设置预设（Red Blob、Ciechanowski）。
- 操作提示的措辞随输入方式切换（点击 / 轻点）。
- 夸张、加速、近似都要明示，例如“为清晰起见，箭头放大约 10 倍”“以 50 倍速播放”（Ciechanowski、Bostock）。
- 静态首帧必须已经在 HTML 里表达出结论。

**P11 运动分两族，编排有上限。**

- productive 族（反馈与状态）：90–150ms，曲线 cubic-bezier(0.2,0,0.38,0.9)。
- expressive 族（章节开场、关键揭示）：240–400ms，曲线 (0.4,0.14,0.3,1)。背景变暗用 700ms。
- 一次编排错峰 20ms，总时长 ≤500ms。入场顺序：框架 → 静态正文 → 动态内容 → 主操作 → 图（Carbon）。
- 解释类动画由读者控制，不自动循环。自动播放超过 5 秒的必须能暂停（WCAG 2.2.2）。
- `prefers-reduced-motion` 下直接显示终态，同时保留单步控制（WCAG 2.3.3）。
- 与已有的时长 token 合并为两族，不另建一套。

**P12 滚动只监视，不劫持。**

- 步进叙事用 IntersectionObserver，触发线设在视口 50% 处；sticky 图在若干步骤内固定后释放（Pudding / Scrollama）。
- 不改变滚动速度或方向，不做虚拟滚动（NN/g）。四个 docH=900 的年度最佳站点的做法不采纳。
- 移动端改为“图在上、步骤在下”的堆叠结构。不用 `vh` 定高，改用 `dvh` 或 px，并给浏览器工具栏留出空间。

**P13 中文排版规则。**

- 设置 `lang="zh-Hans"`。
- 段落样式二选一，全站统一（Tufte“pick one”；clreq）：
  - 网页式：不缩进，段距 20px（2/3 L）；
  - 书籍式：缩进 2em，段距 0。
- 中西文间距用 `text-autospace: normal`，新内容不再手打空格。
- 标点挤压用 `text-spacing-trim: normal`，作渐进增强。
- 行首禁则用 `line-break: strict`。这一条与上一条的浏览器表现都需要实测。
- 对齐：中文叙事段落可两端对齐；混排、含长 URL 或代码的段落左对齐（WCAG Note 2；clreq）。
- 强调用加粗或着重号 `text-emphasis`，不用斜体（heti）。
- 横排引号用“”（clreq，大陆）。
- 字距：中文正文 0–0.02em，标题 0.02–0.05em（heti）。
- 段落末行不少于 2 字（clreq）；`text-wrap: pretty` 的支持情况未核实。

**P14 字体双声部。**

- 叙事声部：Outfit 加系统中文字体。
- 技术注释声部：JetBrains Mono，12–13px，大写或方括号，字距 +0.04–0.08em。用于图号、单位、状态、键盘提示 `[R] 重置`、来源行和章节元数据。
- 参照：WIP 的 GT America Mono、Stripe Press 的 Suisse Mono、Linear 的 Berkeley Mono、Lusion 的 IBM Plex Mono、Quanta 的 13px 大写标签（字距 0.2em）。
- 这个声部是 html-style 区别于 Blog 柔和气质的“技术精密”来源（推导）。

**P15 语义缩放与离线完整。**

- 读者可以分层阅读：标题 → 导语或要点（每页至多一次，GOV.UK） → 边注提要 → 正文 → `details` 折叠的推导 → 附录与数据（Gwern 的 semantic zoom）。
- 页面自带打印样式（Quanta 的 Print Mode，Red Blob 的“另存为”提示）。
- 所有正文、目录、数据表都写在 DOM 中，不依赖弹窗预览或运行时请求。

---

## 5. 内容类型与构图机制

| 内容类型 | 主构图 | 关键机制（对应第 4 节） | 主要参照 |
|---|---|---|---|
| 博客随笔 | 单栏 34–36em，叙事开场 | P1 P2 P3，newthought 段首，偶用 pull quote | Tufte、WIP、Increment |
| 研究构想 | 正文加边栏的语义缩放 | P5 P15，边注提要，“开放问题”附录 | Gwern、Ink & Switch |
| 论文笔记 | 左目录、正文、右边栏 | P5 P7，MathML，式号右对齐，引用格式置顶 | arXiv HTML、Ink & Switch、Quanta |
| 学术文章 | Distill 式具名网格 | P4 P6 P7，四档图宽，数字引用可展开 | Distill、Tufte |
| 技术教程 | 正文加宽代码/结果舞台 | P4 P10，句中切换控件，单步执行 | Red Blob、Carbon productive |
| 工程文档 | 高密度 productive 字级，侧导航 | P3（14/16 基准）P14，表格两级分隔线 | Carbon、Geist、Vignelli |
| 课程笔记 | 章节两位数编号，“另见”嵌入边栏 | P7 P10（单步与批量） | Seeing Theory、Increment |
| 数据报告 | 图—表—来源—引用—下载闭环 | P6 P8 P9，线端直标，句内 sparkline | OWID、Datawrapper、FT VV、Tufte |
| 项目复盘 | 时间线编号，前后对照 | P7（内容型编号）P6 | Pudding（年份章节） |
| 交互 / 叙事 / 展示 | 有界场景段落，scrollytelling 步进 | P10 P11 P12，开场一屏、可跳过 | Ciechanowski、Pudding、Persepolis（改造） |

---

## 6. 五个最值得做进视觉识别的构想

1. **编号即构图。** 系列、课程和长报告的开篇，用 Outfit 展示字（tabular 数字）排出巨型两位数章节号，以斜线分隔成“01 / 02 / 03”目录；标题逐级缩进成阶梯，与之对位。正文中的章节号、图号沿用同一套数字。来源：Stripe Press 数字版、Pudding 年份章节、瑞士网格。这是让页面“一眼可辨”的最低成本结构，打印和离线都保留。
2. **句内图例。** 正文名词带上图中对象的颜色和下划线，聚焦时联动高亮；比例尺写进句子。来源：Ciechanowski、Seeing Theory、Bret Victor。它把“技术精密”变成阅读体验本身，而不只是装饰。
3. **方括号等宽注释层。** 图号“图 2.3 / FIG 2.3”、单位、状态、键盘提示 `[Space] 播放`、来源行，以及网格交点的十字准星，用 JetBrains Mono 构成一层统一的“仪器读数”声部，与 Outfit 的圆润叙事形成对位。来源：Stripe Press、Linear、Lusion、WIP。
4. **粉紫纸面上的边栏第二通道。** 宽屏时右侧 200–240px 边栏同时放侧注、图注、定义和“另见”，窄屏转为内联展开；配合 30px 基线与 2/3 行高的小字，形成可识别的版心节奏。来源：Tufte、Ink & Switch、Quanta、Müller-Brockmann。
5. **场景段落（观测室）。** 需要沉浸感的章节，局部切到深紫 `--code-bg` 系的暗场：正文栏宽不变，图形在暗场中运动；进入时有一句开场，可以跳过；减少动态时显示静帧。来源：Ciechanowski 的太空段落和 Persepolis 的开场，二者都经过改造，去掉了虚拟滚动和整页 WebGL。

---

## 7. 反模式（附依据）

1. **SaaS 通用首页套到内容页**：大标题、产品截图、客户 Logo 墙、三张功能卡片。Linear 首页属于产品营销，这套结构不适用于文章；SKILL.md 已禁止固定的 Hero 加卡片。
2. **劫持滚动或虚拟滚动**：docH 等于视口高度，内容在 canvas 里（Persepolis、Lusion、Igloo、Messenger）；改变滚动速度或方向（NN/g；Pudding 称之为 bad practice）。
3. **自动循环运动无法暂停**：超过 5 秒（WCAG 2.2.2）；视差和非必要的交互动画无法关闭（WCAG 2.3.3）。
4. **强制横竖屏或锁定滚动**（Lando Norris 的“Please rotate your device”；WCAG 1.3.4）。
5. **正文只存在于脚本或 canvas 中**（Messenger、Igloo、Poor Charlie's 数字版、Nicky Case Trust）：离线、打印、检索、读屏都会失效。
6. **行长失控**：英文超过 75 字符或中文超过 40 字（arXiv 110、Bostock 104、Increment 94、Distill 93；WCAG 1.4.8）。
7. **侧注或引用只能悬停查看，或窄屏直接隐藏**（Distill 的悬停引用；Tufte CSS 窄屏隐藏侧注；Gwern 的批评）。
8. **彩虹类别色或超过 7 种颜色；只靠颜色区分**（Datawrapper；WCAG 1.4.1）。
9. **低对比的小号灰字正文**，以及 Light、Thin 字重的正文（Bret Victor 的 11–13px 灰字；Apple HIG）。
10. **无意义的装饰性色块和渐变**（Vignelli：“stripes and swash of color … for no reason”；Gwern：“you must earn your ornaments”）。
11. **未声明的夸张、加速、近似**：会让解释图失去可信度（Ciechanowski 和 Bostock 的反例做法是主动披露）。
12. **中文排版的照搬错误**：中文用斜体强调；同时混用缩进和段距；手打空格与 `text-autospace` 叠加；把中文行长套成西文的 `ch` 单位。

---

## 8. 不可达、未核实与研究边界

- **不可达**：
  - NYT Upshot（403）；
  - Reuters 文章页（401，栏目页可达）；
  - Bloomberg 视觉层（文本可达，但 Chromium 遇到 403 机器人验证）；
  - Observable Plot 文档（429）；
  - neugraphic.com 的 Müller-Brockmann 节选页（返回验证页）；
  - Godly（重定向到 recent.design）。
- **可达但无正文（JS 渲染）**：
  - Messenger、Igloo、Persepolis、Stripe Press 数字版只有截图证据；
  - FWA 作品列表、Explorable Explanations 列表、Nicky Case Trust、Shirley Wu；
  - Material 3 动效 token 页（数值未核实，未引用）；
  - Apple HIG 的 HTML 版（改读官方 .md 版）。
- **未核实，需在后续实验中补测**：
  - `text-autospace` 在 Chrome 中正式默认启用的版本；
  - `text-spacing-trim` 在 macOS 中文字体上的效果；
  - `line-break: strict`、`text-wrap: pretty` 的跨浏览器表现；
  - OKLCH 相对颜色语法在目标浏览器的支持情况。
- **未研究**：Emil Ruder 与 Armin Hofmann 的一手文本、Apple Newsroom、stripe.com 主站、CSSDA 与 Webby 的具体获奖作品。外部站点的移动端表现和动画流畅度都未测。
- **摘录来源**：标【A】的条目来自文本摘录。其中 heti 变量、Carbon 动效数值、Datawrapper 规则、MDN `text-autospace` 状态已复核（【A✓】）；其余【A】按摘录引用，没有逐字复核。

## 9. 方法与可复现性

- 页面测量：Chromium（Playwright 1.65，headless，1440×900，DPR 1）打开公开 URL，读取 computed style；行长按“逐字符取 rect、按换行计数、取段落前 ≤9 行的中位数”统计；截首屏与指定滚动位置。
- 一手文本：用 `web_fetch` 取得服务器 HTML 文本（不执行脚本），只摘录与结论相关的段落。
- 本地实验：在 Chromium 中加载仓库自带的 Outfit 字体，中文回退到系统 CJK 字体，按 em 设定 max-width 统计每行字数（第 3.2 节）。
- 截图、测量 JSON、文本抓取与采集脚本不随仓库发布。外部站点会改版，复测时数值可能变化。
