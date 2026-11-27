# 设计原则与艺术指导

## 什么时候读这份文件

开始任何新页面、决定构图或判断“这样做是否像 html-style”之前读。这里只讲原则、签名规则、声部、反模式和关键决策的理由；具体数值在 [tokens.css](../../assets/css/tokens.css)，用法分别在 [color.md](color.md)、[typography.md](typography.md)、[layout.md](layout.md)、[graphics-media.md](graphics-media.md) 和 [动效系统](../motion.md)、[交互系统](../interaction.md)。

---

## 1. 使命

html-style 为长文、研究解释、技术教程、数据探索和实验内容提供一套可离线运行的 HTML 设计系统。它统一的是**视觉 DNA**：颜色角色、表面关系、字体声部、间距节奏、线条、动效气质和交互语法。它**不**统一页面结构：同一套 token 和通道网格可以排出随笔、论文笔记、文档外壳、实验台和展览页。

判断一个页面是否属于本系统，看它是否使用同一组语义 token、同一条签名规则（纸面板与发光板）和同一套状态语法，而不是看它是否长得像另一个页面。

## 2. 原则

1. **统一视觉 DNA，不统一页面结构。** 先问读者要完成什么动作（跟随论证、核验、查找、操作、比较），再选通道配置（L1–L10，见 [layout.md](layout.md)）。不要把内容塞进固定的 Hero + 卡片网格，也不要为了“一致”给所有页面套同一组章节。
2. **内容优先，静态即完整。** HTML 本身就要包含完整论证：正文、公式、表格、静态图和结论都写在 DOM 里，`file://` 离线可读，打印可读，关闭 JS 也可读。JS 只增强：所有模块通过 `data-hs="…"` 注册、按元素幂等初始化；隐藏初始态只在 `html.hs-motion-ready` 存在时生效，正文永远不做入场隐藏。
3. **动效与交互是一等公民，但必须服务理解。** 它们各有 token、级别（L0–L5）、状态模型和降级规则，而不是装饰层。只有当“随时间变化”本身是要理解的内容，或交互让读者能提出新问题时才使用。实验室以外，每页最多一个编排过的动效时刻。
4. **克制的色彩与表面锚点。** 画布、纸面、文字、强调色和表面关系基于 Material HCT（hue 315、TonalSpot、spec 2025）方案与明度色阶（见 [color.md](color.md)）；版式、构图、动效和高阶表达围绕可读性与精准度独立构建。
5. **证据可追溯。** 页面上的每个数字都来自随页面交付并实际运行过的脚本、实际运行的代码输出，或可核对的引用。区分事实与判断时用 `.hs-claim[data-claim="fact|measured|cited|inferred|speculation"]`。图注先说比较什么，再给来源。
6. **可访问性写进 token，而不是事后补。** 文字对比度按颜色对计算（见 [color.md](color.md)）；焦点环、目标尺寸（`--target-min` 24px、`--target-comfort` 44px）、减少动态都是 token；任何信息不只靠颜色、悬停或动画传达。
7. **单一来源。** 原始颜色、字体栈、尺寸、间距、圆角、阴影、层级、时长和缓动只写在 [tokens.css](../../assets/css/tokens.css)。页面与组件只引用语义层（`--color-*`、`--space-*`、`--text-*` …），不建第二套色板。

## 3. 艺术指导

目标是四者同时成立：**Editorial Quality + Technical Precision + Distinctive Visual Identity + Rich Digital Expression**。每一项都落在具体机制上：

| 维度 | 含义 | 在本系统中的实现 |
|---|---|---|
| Editorial Quality | 像好的出版物一样可读：行长受控、层级清楚、节奏稳定 | 正文行长 `--measure` 36em / `--measure-cjk` 40em（longform/docs 外壳 `--measure-docs` 44em）；行高 `--leading-body` 1.78；以一行 L = 30px 为单位的间距（`--space-6`）；`text-wrap: balance`（标题）与 `pretty`（段落）；边栏通道承载侧注（`.hs-annotated` + `.hs-sidenote`）；衬线声部用于导语与引文 |
| Technical Precision | 像仪器读数一样精确：数字对齐、记号一致、依据可查 | 表格与读数用 `tabular-nums`；代码按角色着色且每个记号 ≥5.4:1；SVG 图中文字在任何宽度保持设计字号（`HtmlStyle.fitText`）；实验设置卡用 `dd[data-missing]` 显式标出缺失项；数据图自动附数据表 |
| Distinctive Visual Identity | 一眼可辨，但靠结构而不是装饰 | 粉紫画布 `--color-canvas` 上的白色纸面 `--color-surface`（浅色 1.10:1）；藕紫强调色 `--color-accent`（`#715483`）与玫瑰第二色相 `--color-rose`；唯一装饰 ✦；Outfit 与 Newsreader 的双声部；4px 强调竖条 `--border-accent` |
| Rich Digital Expression | 只有网页能做的表达：可操作、可回放、可追踪 | 发光板 `.hs-plate--lit` 上的可探索模型（`HtmlStyle.explorable`）、回放控制器（`data-hs="playback"`）、滚动叙事布局 `.hs-scrolly`、共享元素视图转场、FLIP 重排、平移缩放画布、三维点云、关系图 |

四者冲突时的优先级：可读与可核验 > 品牌辨识 > 数字表达。数字表达从来不能以隐藏正文、劫持滚动或只能悬停为代价。

## 4. 签名规则：纸面板与发光板

> **纸面板 = 静态证据；发光板 = 可以操作的活仪器。**

| | 纸面板 | 发光板 |
|---|---|---|
| 类名 | `.hs-plate`（及 `--flush`、`--outline`、`--wide`、`--full`） | `.hs-plate--lit`；`.hs-viewport` 默认同样是夜色舞台（`data-surface="paper"` 时改回纸面） |
| 表面 | `--color-surface`：浅色白纸，深色 `#231e25` | 自身设 `color-scheme: dark`：底色取暗色的 `--color-surface-tint`（`#161217`），顶部叠 17% 强调色径向光，边框为 18% 强调色（显式 `data-theme="dark"` 下 28%），`::before` 画 22px 点阵纹理，不透明度 `--opacity-texture`（0.12） |
| 内容 | 图、表、推导、结果、引文：读者阅读与比较的对象 | 滑杆、回放、拖动、旋转：读者操作后会改变的对象 |
| 打印 | 照常 | `print.css` 一律改为浅色纸面并去掉纹理 |

规则：

1. 发光板里至少要有一个读者能操作的控件或可操作的视口；纯静态内容不放发光板。
2. 夜色表面只有三种合法用途：发光板与视口（可操作）、`.hs-terminal`（机器输出的“机器声部”）、`.hs-lightbox`（放大查看）。不用夜色做装饰带或正文背景。
3. 发光板不需要另一套颜色：它只切换 `color-scheme`，所有 `light-dark()` token 自动取暗色值。板内对比度见 [color.md](color.md) §7（正文对底色 14.75:1，对光晕最亮处 10.92:1，Chromium 159 实测像素）。
4. 同一页可以有多块发光板，但每块都要能操作；动效时刻仍然最多一个。

## 5. ✦ 装饰规则

✦ 是系统唯一的装饰符号，只出现在三处：

- 品牌标记 `.hs-brand__mark`；
- 章节分隔 `hr.hs-asterism`（左右两段 `--color-line` 细线夹一颗强调色 ✦）；
- 目录当前项标记 `.hs-toc a[aria-current]::before`。

不把 ✦ 用作列表符号、标题点缀、背景图案或按钮图标。

CSS 里还有一些符号，它们不是装饰而是编码，并且总与文字同时出现：主张强度标签的 ● ◆ ❝ ◐ ○，对比矩阵的 `.hs-yes` ● / `.hs-no` ○ / `.hs-partial` ◐，证明结尾 ∎，结果表最优值 ▲，`.hs-checkpoint` 与 `.hs-chip[aria-pressed="true"]` 的 ✓。新增符号前先确认它承载信息。

发光板的点阵是纹理，不是装饰，出现在 `.hs-plate--lit::before`，强度上限 `--opacity-texture`。另一处点阵在无限画布 `.hs-infinite .hs-viewport__stage` 上：它随平移与缩放移动，是读者判断位置和比例的坐标参照，属于功能，不是装饰。

## 6. 声部：无衬线与衬线

| 声部 | 字体 token | 用于 | 不用于 |
|---|---|---|---|
| 叙述声部（默认） | `--font-sans` / `--font-display`：Outfit + 系统中文黑体 | 正文、全部标题、界面、标签、数字、图表文字 | — |
| 沉思声部 | `--font-serif`：Newsreader + 系统中文宋体 | `.hs-dek`、`.hs-lead--serif`、`blockquote`、`.hs-pullquote`、`.hs-epigraph`、`.hs-abstract`、`.hs-briefing__verdict`、`.hs-claim-card__claim`、`data-kind="question"` 研究问题、`.hs-ref__title`、`.hs-source-pair__original`、首字下沉 `.hs-dropcap`、海报图注 `.hs-poster__caption`、品牌副标题 `.hs-brand__sub`；整篇随笔用 `[data-voice="serif"]`（标题仍是无衬线） | 界面控件、表格、读数 |
| 机器声部 | `--font-mono`：JetBrains Mono | 只用于代码：`code`、`kbd`、`samp`、`pre`、`.hs-code`、`.hs-terminal`、`.hs-tree`、`.hs-api__sig`、伪代码 `.hs-algorithm ol` | 数据小标签、单位、图号、元数据、眉题 |

## 7. 反模式

**常见模板痕迹**（一律不做）：

- 通用 SaaS 首页结构：大标题 + 产品截图 + 三张功能卡片 + Logo 墙；内容页上的同尺寸卡片网格（仪表盘用 `.hs-dash` 的不等跨度，KPI 用 `.hs-kpis` 的横线行而不是卡片）。
- **大框套小框与多余分隔**：禁止在纸面板或卡片内再嵌套带边框的子卡片，也不在同一边界同时叠用明显底色差、外框与分割线。一组内容只用留白、表面色差、发丝线三者之一建立层级。
- **用文字解释界面**：不写“点击列头可排序”“点按放大”等解释显而易见控件的界面旁白与装饰性标语；界面层级靠对齐与间距表达，说明性文字只留给承载论证的导语、图注、主张标签与复杂画布的键盘提示。
- 字距拉开的全大写眉题。`.hs-kicker` 是正常大小写的强调色短语；`--tracking-caps` 与 `--tracking-label` 虽然存在，但不为眉题使用。
- “A · B · C” 式的元数据串；元数据用 `.hs-meta` 的 `dl`。
- 在链接或按钮文字后追加“→”。
- 只给标题里的一个词上强调色。
- 用等宽字体排小号数据标签。
- 给不是序列的内容加编号；`[data-numbered]`、`.hs-steps`、`.hs-derivation`、`.hs-rq-list`、`.hs-storyboard` 只用于真实顺序。
- 实验室以外的页面出现多于一个编排动效；把大胆的处理分散到每一屏。一页只在一个地方用力。

**内容与交互**：正文等滚动才出现；内容文字逐字拆分；劫持或改变滚动方向；只能悬停才看到的信息；只靠颜色区分；伪加载；编造数字、引文或链接。

**颜色与 token**：页面里写原始 hex/rgb；建第二套主题；用 `@property` 注册主题颜色；把 `--color-text-faint` 用于必须读的文字（它只适合装饰性文字，见 [color.md](color.md) §10）。

## 8. 决策记录

| # | 决策 | 理由 |
|---|---|---|
| D1 | 主题用 `light-dark()` 单源书写；主题只切换 `color-scheme`（`:root[data-theme]`、局部 `[data-theme]`、`.hs-plate--lit` 等） | 每个颜色只写一次，不存在两份需要同步的色表。未注册的自定义属性在使用处才解析 `light-dark()`，所以局部夜色岛屿自动取暗值；一旦用 `@property` 注册，值会在 `:root` 计算成固定颜色，岛屿失效。代价是浏览器下限为 `light-dark()` 可用（Baseline 2024） |
| D2 | 减少动态时**保留时长**，把位移、缩放、错开归零，弹簧换成 standard（tokens.css 末尾两段覆写） | 状态变化变成同时长的淡化，读者仍能察觉“变了”；避免 `0ms` 过渡不触发 `transitionend`（`docs/research/motion-research.md` T6）和全局 `0.01ms` 写法关掉颜色反馈的问题（同文 P6） |
| D3 | 等宽字体只用于代码 | 拒绝 `docs/research/design-research.md` P14 提议的“等宽注释声部”：小号等宽标签是模板化痕迹，也会稀释“机器声部”的含义。单位、图号、读数改用无衬线 + `tabular-nums` |
| D4 | 编号只给真实序列 | 编号暗示顺序与完整性；滥用会让读者误以为可以跳读或有遗漏 |
| D5 | 代码块是纸面，终端是夜色 | `--color-code-surface` 取 `--color-surface`，保持浅色主题中正文与代码区的连续阅读感；夜色只留给终端（机器输出）和可操作发光板，让夜色本身成为明确信号 |
| D6 | 行长用 `em` 而不是 `ch`；默认 36em、中文 40em、longform/docs 外壳 44em | `ch` 是数字 0 的宽度，与汉字宽度无关；`em` 直接对应字身宽，在宽屏带目录栏的外壳下也能给正文留出舒适阅读宽度 |
| D7 | 类别色错开明度 | 五个基准色相若等明度，色觉模拟下玫瑰与青绿几乎重合；错开后最差 ΔE_ok 为 11.9（浅）/ 10.7（深），见 [color.md](color.md) §5 |
| D8 | 中文字体放在系统 Latin 字体之前，且不下载中文网字 | 防止系统 Latin 字体抢先渲染汉字与全角标点；中文字体子集动辄上百 KB，系统黑体/宋体已足够 |
| D9 | 窄屏不隐藏侧注，改为紧随段落的内联块 | Tufte CSS 窄屏隐藏侧注的做法被 Gwern 批评为“defeats the point”；信息不能因为屏幕变窄而消失 |
| D10 | 打印是一等输出 | 学术与课程内容的打印重要性高；`print.css` 把发光板改成纸面、展开折叠内容、打印外链 URL |
| D11 | token 分私有原语层与公共语义层 | 原语（`--scheme-*`、`--palette-*`、`--hue-*`、`--data-cat-*`、`--data-cool-*`、`--shadow-ink-*`、`--scrim-*`）只描述“是什么颜色”，语义层描述“做什么用”；组件只认语义名，换色不改组件 |
