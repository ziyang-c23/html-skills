# Token 目录

## 什么时候读这份文件

需要查某个 token 是否存在、取值是什么、该用在哪里，或准备新增 token 时读。§1、§3、§4、§5、§6 中 `<!-- gen:… -->` 标记之间的内容由 `scripts/gen_token_catalog.py` 解析 [tokens.css](../../assets/css/tokens.css) 与共享层代码生成：颜色给出解析后的浅色与深色值，“共享层未引用”由脚本扫描 `assets/` 得出。改动 tokens.css 或组件变量后运行 `python3 scripts/gen_token_catalog.py --write`；`--check` 在本文件过期、或有 token / `--hs-*` 变量缺少用途说明时以退出码 1 结束。用法细节见 [color.md](color.md)、[typography.md](typography.md)、[layout.md](layout.md)、[graphics-media.md](graphics-media.md) 与 [动效系统](../motion.md)。

---

## 1. 分层规则

tokens.css 是唯一包含原始视觉值与时间值的文件，内部分三段：

<!-- gen:tiers -->
| 层 | 标记 | 数量 | 内容 | 谁可以引用 |
|---|---|---:|---|---|
| 原语（私有） | `@tier primitive` | 95 | `--scheme-l-*`（19）、`--scheme-d-*`（18）、`--palette-plum-*`（14）、`--palette-rose-*`（7）、`--palette-neutral-*`（5）、`--palette-nv-*`（6）、`--hue-*`（6）、`--data-cat-*`（10）、`--data-cool-*`（6）、`--shadow-ink-*`（2）、`--scrim-*`（2） | **只有 tokens.css 自己** |
| 语义（公共 API） | `@tier semantic` | 245 | §3 目录中除“打印专用”外的全部 token | 所有 CSS、页面局部样式、JS |
| 主题与覆写 | `@tier theme` | 5 个打印专用 + 33 条覆写 | `[data-theme]` 只切换 `color-scheme`；两段减少动态覆写（各 16 条，见 §4）；不限媒介 `:root` 声明 5 个打印专用 token，`@media print` 覆写 `--header-height` | 打印专用 token 只在打印规则里引用 |
<!-- /gen:tiers -->

1. 页面和组件只写语义 token（`var(--color-*)`、`var(--space-*)`、`var(--text-*)`、`var(--radius-*)`、`var(--duration-*)`、`var(--ease-*)` …），不写原语，不写原始颜色、px 字号或 ms 时长。
2. 组件局部变量用 `--hs-` 前缀，声明在组件选择器上，颜色只引用语义 token；页面可以设置的参数和脚本写入的运行时变量见 §5。
3. 颜色用 `light-dark()` 写一次；主题只切换 `color-scheme`。**不要用 `@property` 注册主题颜色**：注册后值在 `:root` 计算成固定颜色，局部夜色区域（`.hs-plate--lit`、`[data-theme]`）会失效。共享层唯一的 `@property` 是表格滚动阴影的两个 `<number>`（§5）。
4. 打印专用 token 对所有媒介声明（屏幕上误用时取纸面值，不会让声明静默失效），只在打印规则里引用。
5. 新增或改名 token 的流程见 [evolution.md](evolution.md) §4。

## 2. 在 JS 中读取

- `HtmlStyle.token('--space-5')`：返回计算后的字符串（自定义属性未注册，所以是声明时的写法，如 `1.25rem`）。
- `HtmlStyle.ms('--duration-scene')`：返回毫秒数字（`400`）；以 `s` 结尾的值乘以 1000。
- `HtmlStyle.easing('--ease-in-out')`：把缓动 token（或任何 CSS 缓动字符串：关键字、`cubic-bezier()`、弹簧 token 用的 `linear()`）变成进度函数，供 rAF 动画使用；`HtmlStyle.tween` 的 `'in-out'`（默认）、`'out'`、`'linear'` 分别读 `--ease-in-out`、`--ease-enter`、`--ease-linear`，读不到时退回内置曲线。
- `HtmlStyle.color('--color-accent', el)`：在 `el` 所在的 color-scheme 下解析颜色，返回浏览器序列化后的颜色字符串，可直接给 canvas 使用；夜色区域里取色必须传入该区域内的元素。
- 断点 `--bp-*` 只能在 JS 中读取或作文档参考；CSS 媒体查询只能写字面值 480 / 768 / 1024 / 1200 / 1440 px。

## 3. 目录

<!-- gen:catalogue -->
### 按类别计数

| 类别 | 数量 | 类别 | 数量 |
|---|---:|---|---:|
| 画布与表面 | 8 | 间距 | 16 |
| 文字 | 6 | 通道与页框 | 9 |
| 强调与玫瑰 | 12 | 断点 | 5 |
| 链接、线条、焦点、选区 | 10 | 圆角 | 7 |
| 状态 | 12 | 线与焦点 | 6 |
| 数据与图表 | 29 | 阴影 | 4 |
| 代码 | 12 | 不透明度 | 2 |
| 字体 | 5 | 层级 | 8 |
| 字号 | 20 | 图形与媒体 | 16 |
| 字重 | 7 | 时长 | 15 |
| 行高 | 5 | 缓动 | 7 |
| 字距 | 5 | 错开 | 4 |
| 行长 | 5 | 位移与缩放 | 10 |
| **语义层合计** | **245** | 另：打印专用 | 5 |

### 画布与表面（8）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-canvas` | `#faf1f9` | `#100d11` | 页面底（`html`、`body`）与页眉；表头和冻结列在没有 `--hs-surface` 时的底 |
| `--color-surface` | `#ffffff` | `#231e25` | 纸面：板、摘要、研究块、设置卡、表单控件、命令菜单 |
| `--color-surface-raised` | `#ffffff` | `#29242c` | 浮层：popover、modal、drawer；拖动中的重排项、画布卡片、关系图节点 |
| `--color-surface-tint` | `#fff7fd` | `#161217` | 轻抬升区（窄屏侧注、`.hs-aside`、行内目录、`.hs-output`）；夜色表面（发光板、视口、终端）的底 |
| `--color-surface-well` | `#f5ebf4` | `#1c181e` | 凹陷：行内代码、代码标题栏、进度轨道、开关与分段控件底、媒体占位 |
| `--color-surface-band` | `#efe5ef` | `#302a33` | 表头与分组带（共享层未引用） |
| `--color-surface-inverse` | `#332f34` | `#e8e0e6` | 反色表面：提示框、通知、跳转链接 |
| `--color-scrim` | `#110b13 α0.32` | `#000000 α0.62` | 模态遮罩：对话框、抽屉、灯箱、命令菜单的 `::backdrop` |

### 文字（6）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-text` | `#363039` | `#ede2ee` | 正文 ink |
| `--color-text-strong` | `#1f1a22` | `#f9edf9` | 标题、`strong`、表头、读数、图表直接标注 |
| `--color-text-muted` | `#645d66` | `#b2a8b3` | 图注、元数据、侧注、坐标标签、来源行、占位符 |
| `--color-text-faint` | `#7d747f` | `#978e98` | 只作装饰性文字：排序箭头、分隔符、引用括号、代码行号；浅色下 <4.5:1（见 color.md §10） |
| `--color-text-inverse` | `#f7eef5` | `#332f34` | 反色表面上的文字；深色格内标签与 halo（`HtmlStyle.chart`） |
| `--color-text-on-accent` | `#fff6fd` | `#4d385a` | 实心强调色上的文字：主按钮、当前页码、热点编号、完成的步骤号 |

### 强调与玫瑰（12）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-accent` | `#715483` | `#d9bde7` | 品牌强调：链接、焦点环、主按钮、当前指示、数据焦点系列 |
| `--color-accent-strong` | `#573c69` | `#f3daff` | 悬停/按下：主按钮底、quiet 按钮文字；引理与推论块 |
| `--color-accent-container` | `#ebc8ff` | `#604a6e` | 不定进度条的光带；深读层 `[data-layer="deep"]` 的竖线 |
| `--color-on-accent-container` | `#593e6c` | `#f4dbff` | accent-container 上的文字（共享层未引用） |
| `--color-accent-quiet` | `#efdcf5` | `#43374a` | 选中/当前的安静底：选中行、按下的 chip 与按钮、徽标、横幅、命令当前项、示意图焦点节点 |
| `--color-on-accent-quiet` | `#5a4d61` | `#cbb9d1` | accent-quiet 上的文字 |
| `--color-accent-wash` | `#715483 α0.07` | `#d9bde7 α0.07` | 悬停状态层（7% 半透明）：表格行、quiet/ghost 按钮、导航链接、tabs |
| `--color-accent-wash-strong` | `#715483 α0.13` | `#d9bde7 α0.13` | 当前项光晕（13% 半透明）：时间轴当前点、当前步骤、滑杆拇指焦点 |
| `--color-rose` | `#825064` | `#ffd1e1` | 第二色相：key callout、洞见研究块；代码类型名经 `--color-code-type` 使用 |
| `--color-rose-container` | `#fdbdd5` | `#66394c` | 玫瑰容器（共享层未引用） |
| `--color-on-rose-container` | `#65374b` | `#ffd9e5` | 玫瑰容器上的文字（共享层未引用） |
| `--color-accent-surface` | `#f0e5f0` | `#1b171d` | 强调底（accent 7% 混入画布）：默认 callout、`.hs-equation:target`、结果表基线行 |

### 链接、线条、焦点、选区（10）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-link` | `#715483` | `#d9bde7` | 链接文字（= accent）；`.hs-cite` |
| `--color-link-hover` | `#573c69` | `#f3daff` | 链接悬停文字（= accent-strong） |
| `--color-link-underline` | `#c09fd3` | `#705382` | 链接静止下划线 |
| `--color-link-visited` | `#815064` | `#f4b5cc` | 已访问链接（共享层未引用） |
| `--color-line` | `#b9afba` | `#4c464f` | 装饰线：分隔线、引用竖线、浮层边框、时间轴竖线、打印线框 |
| `--color-line-subtle` | `#dcd1dd` | `#342e37` | 纸面内发丝线：表格行线、KPI 分隔、面板与代码块边框；图表网格经 `--color-chart-grid` |
| `--color-line-strong` | `#807882` | `#7b737d` | ≥3:1 的控件边框（输入框、开关、chip、quiet 按钮）、表头下边线、示意图节点与连线 |
| `--color-focus` | `#715483` | `#d9bde7` | 焦点环（= accent）：`:focus-visible`、表单控件、滑杆、分段控件、图内焦点环 |
| `--color-selection` | `#ebc8ff` | `#604a6e` | `::selection` 底色 |
| `--color-mark` | `#f3daff` | `#4b305d` | `<mark>` 底色 |

### 状态（12）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-info` | `#005798` | `#67b3ff` | 说明 callout、引用类主张、info 徽标与 alert、假设块；代码函数名经 `--color-code-function` |
| `--color-success` | `#006457` | `#00c9b1` | 完成、实测类主张、检查点、对比矩阵 ●；代码字符串经 `--color-code-string` |
| `--color-warning` | `#8a4b00` | `#ee9748` | 警示、推测类主张、局限与假说块、缺失字段；代码数字经 `--color-code-number` |
| `--color-danger` | `#a8364b` | `#f97386` | 错误、反例与失败块、校验错误、删除 |
| `--color-info-surface` | `#e7e4f2` | `#171820` | info 底（8% 混入画布）：callout、徽标、alert |
| `--color-success-surface` | `#e8e5eb` | `#15191c` | success 底（8%）：callout、徽标、成功状态、例子块、检查点 |
| `--color-warning-surface` | `#f0e1e4` | `#201817` | warning 底（9%）：callout、徽标、横幅、alert、局限块 |
| `--color-danger-surface` | `#f5e2ea` | `#1f1419` | danger 底（8%）：callout、出错的输入框、alert、错误状态、反例与失败块 |
| `--color-info-line` | `#7b9cc5` | `#406289` | info 装饰边框（55% 混入画布）：引用类主张描边、info alert |
| `--color-success-line` | `#7ea29c` | `#266c63` | success 装饰边框（55%）：实测类主张、成功状态、`.hs-output` |
| `--color-warning-line` | `#bd947a` | `#805432` | warning 装饰边框（55%）：推测类主张、横幅、alert、假说块 |
| `--color-danger-line` | `#d28c95` | `#86434e` | danger 装饰边框（55%）：alert、错误状态 |

### 数据与图表（29）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-data-1` | `#a871c9` | `#dcaff8` | 类别色 1：藕紫 312°（`.ch-s1`、`.hs-key`、关系图组 1） |
| `--color-data-2` | `#008777` | `#83f6e1` | 类别色 2：青绿 180°（`.ch-s2`、关系图组 2） |
| `--color-data-3` | `#9a5505` | `#de9a60` | 类别色 3：琥珀 60°（`.ch-s3`、关系图组 3） |
| `--color-data-4` | `#085491` | `#5b97d3` | 类别色 4：蓝 250°（`.ch-s4`、关系图组 4） |
| `--color-data-5` | `#76254c` | `#b9698b` | 类别色 5：玫瑰 354°（`.ch-s5`） |
| `--color-data-focus` | `#715483` | `#d9bde7` | 唯一突出的系列：`--hs-series` 的默认值 |
| `--color-data-context` | `#888287` | `#888287` | 语境灰系列 `.ch-context`；必须直接标注 |
| `--color-seq-1` | `#fbecff` | `#341a45` | 顺序色阶 1（最低；只作面积）：`.hm-1` |
| `--color-seq-2` | `#ebc8ff` | `#4b305d` | 顺序色阶 2（只作面积）：`.hm-2` |
| `--color-seq-3` | `#c6a4d9` | `#664a78` | 顺序色阶 3（只作面积）：`.hm-3`；三维点云 |
| `--color-seq-4` | `#aa8abd` | `#7d5f8f` | 顺序色阶 4（对纸面 ≥3:1 的起点）：`.hm-4`；三维点云 |
| `--color-seq-5` | `#7d5f8f` | `#af8fc3` | 顺序色阶 5：`.hm-5`；三维点云 |
| `--color-seq-6` | `#664a78` | `#ceace2` | 顺序色阶 6：`.hm-6`；三维点云 |
| `--color-seq-7` | `#4b305d` | `#ebc8ff` | 顺序色阶 7（最高）：`.hm-7`；三维点云 |
| `--color-div-n3` | `#66394c` | `#f4b5cc` | 发散负端 3（玫瑰，最深） |
| `--color-div-n2` | `#9d687d` | `#b98196` | 发散负端 2 |
| `--color-div-n1` | `#d69bb1` | `#815064` | 发散负端 1 |
| `--color-div-0` | `#e8e0e6` | `#3e3a3f` | 发散中点（浅灰，不是白） |
| `--color-div-p1` | `#84b3e4` | `#3b648e` | 发散正端 1（冷蓝） |
| `--color-div-p2` | `#527eab` | `#6b98c7` | 发散正端 2 |
| `--color-div-p3` | `#254c72` | `#a7cef6` | 发散正端 3（最深） |
| `--color-data-hc-1` | `#363039` | `#ede2ee` | 高对比数据组 1（= text）（共享层未引用） |
| `--color-data-hc-2` | `#715483` | `#d9bde7` | 高对比数据组 2（= accent）（共享层未引用） |
| `--color-data-hc-3` | `#006457` | `#00c9b1` | 高对比数据组 3（= success）（共享层未引用） |
| `--color-data-hc-4` | `#8a4b00` | `#ee9748` | 高对比数据组 4（= warning）（共享层未引用） |
| `--color-data-hc-5` | `#005798` | `#67b3ff` | 高对比数据组 5（= info）（共享层未引用） |
| `--color-chart-grid` | `#dcd1dd` | `#342e37` | 图表网格 `.ch-grid`（= line-subtle） |
| `--color-chart-axis` | `#807882` | `#7b737d` | 图表坐标轴 `.ch-axis`（= line-strong） |
| `--color-chart-label` | `#645d66` | `#b2a8b3` | 刻度与轴文字 `.ch-tick`（= text-muted） |

### 代码（12）

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-code-surface` | `#ffffff` | `#231e25` | 代码块底 `.hs-code`（= surface） |
| `--color-code-text` | `#363039` | `#ede2ee` | 代码正文 |
| `--color-code-comment` | `#645d66` | `#b2a8b3` | 注释 `.tok-c`；伪代码注释 |
| `--color-code-keyword` | `#715483` | `#d9bde7` | 关键字 `.tok-k`；伪代码关键字 |
| `--color-code-string` | `#006457` | `#00c9b1` | 字符串 `.tok-s` |
| `--color-code-number` | `#8a4b00` | `#ee9748` | 数字 `.tok-n` |
| `--color-code-function` | `#005798` | `#67b3ff` | 函数 `.tok-f` |
| `--color-code-type` | `#825064` | `#ffd1e1` | 类型与属性 `.tok-t`、`.tok-a`；参数表类型 |
| `--color-code-line-number` | `#7d747f` | `#978e98` | 行号（装饰） |
| `--color-code-highlight` | `#f1eff4` | `#312a34` | 高亮行 `.hs-line[data-mark]` |
| `--color-code-inserted` | `#e5edeb` | `#292e33` | 插入行 `.hs-line[data-diff="+"]` |
| `--color-code-deleted` | `#f8ebec` | `#36262e` | 删除行 `.hs-line[data-diff="-"]` |

### 字体（5）

| Token | 值 | 用途 |
|---|---|---|
| `--font-sans` | `"Outfit" …` | 叙述声部：正文、标题、界面、图表文字 |
| `--font-display` | `var(--font-sans)` | 标题与展示字（= sans） |
| `--font-serif` | `"Newsreader" …` | 沉思声部：导语、引文、摘要、`[data-voice="serif"]` 随笔 |
| `--font-mono` | `"JetBrains Mono" …` | 机器声部：只用于代码 |
| `--font-math` | `"STIX Two Math" …` | MathML、记号表 |

### 字号（20）

| Token | 值 | 用途 |
|---|---|---|
| `--text-2xs` | `0.75rem` | 最小注释字号；热图格内数字的下限 |
| `--text-xs` | `0.8125rem` | 仪器标签、表头、元数据标签、来源行、徽标、提示框 |
| `--text-sm` | `0.875rem` | 图注、侧注、脚注、表格、界面控件、`small` |
| `--text-base` | `clamp(1rem, 0.95rem + 0.25vw, 1.0625rem)` | 正文 |
| `--text-lg` | `clamp(1.1875rem, 1.1rem + 0.35vw, 1.3125rem)` | h4、导语、引段、板标题 |
| `--text-xl` | `clamp(1.3125rem, 1.15rem + 0.6vw, 1.625rem)` | h3、拉引用、研究问题、结论句 |
| `--text-2xl` | `clamp(1.625rem, 1.3rem + 1.3vw, 2.125rem)` | h2、洞见数字 |
| `--text-3xl` | `clamp(2rem, 1.4rem + 2.6vw, 3.25rem)` | h1、`.hs-title` |
| `--text-display` | `clamp(2.75rem, 1.3rem + 6vw, 6.75rem)` | 封面标题 `.hs-title--display` |
| `--text-mega` | `clamp(5rem, 2rem + 13vw, 14rem)` | 巨型章节数字 `.hs-poster__big` |
| `--text-code` | `0.84rem` | 代码块、终端、输出、文件树、API 签名与算法伪代码里的等宽正文 |
| `--text-code-sm` | `0.8rem` | 代码块文件名栏、终端标题栏与命令菜单快捷键等等宽小字 |
| `--text-figure` | `clamp(1.75rem, 1.2rem + 1.4vw, 2.5rem)` | `.hs-kpi` 数值（28 → 40px） |
| `--text-cover` | `clamp(2.75rem, 1.6rem + 3.8vw, 5.25rem)` | `.hs-cover--split` 封面标题（44 → 84px） |
| `--text-brand` | `1.375rem` | 页头 `.hs-brand` 字标 |
| `--text-brand-sm` | `1.125rem` | 窄屏页头的 `.hs-brand` 字标 |
| `--text-glyph` | `1rem` | 单个控制符号：对比滑杆 ⟷、重排把手 ⠿ |
| `--text-glyph-sm` | `0.75rem` | 小号标记符号：目录当前项 ✦、章节分隔 ✦ |
| `--text-svg` | `12px` | SVG 图表与示意图里的刻度、标注文字（固定 12px，按 SVG 缩放） |
| `--text-svg-lg` | `14px` | SVG 节点标签与大号标注（固定 14px，按 SVG 缩放） |

### 字重（7）

| Token | 值 | 用途 |
|---|---|---|
| `--weight-light` | `300` | 大号数字：章节号、海报数字 |
| `--weight-regular` | `400` | 正文；单位与元数据标签 |
| `--weight-medium` | `500` | 界面文字、表头、展示标题、当前项 |
| `--weight-semibold` | `600` | 标题、`strong`、`dfn`、标签 |
| `--weight-bold` | `700` | 少量强调符号（✓、!） |
| `--weight-black` | `800` | 特粗（共享层未引用） |
| `--weight-shift` | `640` | `.hs-weight-shift` 悬停 / 聚焦时的字重 |

### 行高（5）

| Token | 值 | 用途 |
|---|---|---|
| `--leading-display` | `1.04` | 展示标题 |
| `--leading-heading` | `1.2` | h1–h6 基础行高（h1 另设 1.12） |
| `--leading-snug` | `1.45` | 14px 辅助文字（≈20px） |
| `--leading-body` | `1.78` | 正文（17px 时 ≈30px = 1L） |
| `--leading-code` | `1.65` | 代码块 |

### 字距（5）

| Token | 值 | 用途 |
|---|---|---|
| `--tracking-display` | `-0.03em` | 展示标题（中文改为 -0.01em） |
| `--tracking-heading` | `-0.012em` | h1–h6（h1 另设 -0.02em） |
| `--tracking-cjk-heading` | `0.02em` | 中文 h2–h4：`:is(h2, h3, h4):lang(zh)` |
| `--tracking-label` | `0.08em` | 标签字距（共享层未引用） |
| `--tracking-caps` | `0.12em` | 全大写字距；不用于眉题（共享层未引用） |

### 行长（5）

| Token | 值 | 用途 |
|---|---|---|
| `--measure` | `36em` | 拉丁正文行长（≈80 字符） |
| `--measure-cjk` | `40em` | 中文正文行长（≈40 字） |
| `--measure-narrow` | `26em` | 窄栏：`data-measure="narrow"`、滚动叙事步骤 |
| `--measure-caption` | `30em` | 图注最大宽度 |
| `--measure-docs` | `44em` | longform 与 docs 外壳的正文通道宽（44em） |

### 间距（16）

| Token | 值 | 用途 |
|---|---|---|
| `--space-0` | `0` | 零（共享层未引用） |
| `--space-1` | `0.25rem` | 4px：极小间隙 |
| `--space-2` | `0.5rem` | 8px：控件内部 |
| `--space-3` | `0.75rem` | 12px：图注与图、单元格 |
| `--space-4` | `1rem` | 16px：标题之后、卡片内边距 |
| `--space-5` | `1.25rem` | 20px = ⅔L：段距 |
| `--space-6` | `1.875rem` | 30px = 1L：基本单位 |
| `--space-7` | `2.5rem` | 40px：元数据项、时间轴缩进 |
| `--space-8` | `3.75rem` | 60px = 2L：h3 之前 |
| `--space-9` | `5.625rem` | 90px = 3L：h2 之前、分隔符上下 |
| `--space-10` | `7.5rem` | 120px = 4L：字体封面顶部 |
| `--space-11` | `11.25rem` | 180px = 6L（共享层未引用） |
| `--space-flow` | `var(--space-5)` | 流式容器中相邻块的默认间距 |
| `--space-block` | `clamp(1.875rem, 1.2rem + 2vw, 3.75rem)` | 图、代码、表、板等块的前后间距（流式） |
| `--space-section` | `clamp(3.75rem, 2rem + 6vw, 7.5rem)` | 章节与色带上下（流式） |
| `--gutter` | `clamp(1.25rem, 0.6rem + 3vw, 3.5rem)` | 页面两侧留白（流式） |

### 通道与页框（9）

| Token | 值 | 用途 |
|---|---|---|
| `--lane-rail` | `12.5rem` | 外壳导航栏宽 |
| `--lane-margin` | `13.5rem` | 边栏通道宽（≥1200px） |
| `--lane-gap` | `clamp(1.25rem, 0.9rem + 1vw, 2.25rem)` | 外壳列距；text 与边栏之间 |
| `--lane-bleed` | `6rem` | ≥1200px 时 wide 通道的单侧外扩 |
| `--lane-bleed-sm` | `3rem` | 768–1199px 时宽通道两侧各外扩的距离 |
| `--lane-toc` | `13rem` | docs 外壳 ≥1440px 时本页目录栏的宽度 |
| `--container-max` | `86rem` | 外壳、页眉与页脚最大宽 |
| `--header-height` | `3.75rem` | 页眉高度，sticky 偏移的基准（打印时为 0） |
| `--scroll-offset` | `calc(var(--header-height) + var(--space-5))` | 锚点与焦点滚动的顶部留白（`html` 的 `scroll-padding-top`） |

### 断点（5）

| Token | 值 | 用途 |
|---|---|---|
| `--bp-sm` | `480px` | 断点 480（只作文档与 JS 参考，媒体查询写字面值）（共享层未引用） |
| `--bp-md` | `768px` | 断点 768（共享层未引用） |
| `--bp-lg` | `1024px` | 断点 1024（共享层未引用） |
| `--bp-xl` | `1200px` | 断点 1200（共享层未引用） |
| `--bp-2xl` | `1440px` | 断点 1440（共享层未引用） |

### 圆角（7）

| Token | 值 | 用途 |
|---|---|---|
| `--radius-xs` | `0.25rem` | 焦点环、行内代码、kbd、mark、复选框 |
| `--radius-sm` | `0.5rem` | 侧注、提示框、tab、重排把手 |
| `--radius-md` | `0.75rem` | 输入框、callout、表格包裹、命令项、读数 |
| `--radius-lg` | `1rem` | 卡片、代码块、图片、摘要、窄屏的板 |
| `--radius-xl` | `1.75rem` | 板、对话框、视口、命令菜单 |
| `--radius-2xl` | `2.5rem` | 海报 `.hs-poster` |
| `--radius-full` | `999px` | 胶囊按钮、chip、徽标、进度条 |

### 线与焦点（6）

| Token | 值 | 用途 |
|---|---|---|
| `--border-hairline` | `1px` | 1px 发丝线宽：常规细边框、表格线、冻结列分隔线 |
| `--border-rule` | `1.5px` | KPI 带顶线、图表基线、决策记录上缘等 1.5px 强调线 |
| `--border-strong` | `2px` | 粗线宽 |
| `--border-accent` | `4px` | 4px 强调竖条（callout、定理、洞见） |
| `--focus-width` | `2px` | 焦点环线宽 |
| `--focus-offset` | `2px` | 焦点环偏移 |

### 阴影（4）

| Token | 值 | 用途 |
|---|---|---|
| `--shadow-ink` | `light-dark(var(--shadow-ink-l), var(--shadow-ink-d))` | 阴影墨色；表格横向滚动阴影 |
| `--shadow-raised` | `0 1px 2px var(--shadow-ink), 0 4px 12px -6px var(--shadow-ink)` | 轻浮起：回到顶部、热点、分段控件选中项、滑杆拇指 |
| `--shadow-overlay` | `0 2px 6px -1px var(--shadow-ink), 0 16px 40px -12px var(--shadow-ink)` | 浮层：popover、通知、提示框、浮动导航 |
| `--shadow-modal` | `0 10px 30px -8px var(--shadow-ink), 0 40px 90px -20px var(--shadow-ink)` | 模态：对话框、抽屉、命令菜单 |

### 不透明度（2）

| Token | 值 | 用途 |
|---|---|---|
| `--opacity-disabled` | `0.45` | 禁用控件 |
| `--opacity-texture` | `0.12` | 纹理强度上限（发光板点阵） |

### 层级（8）

| Token | 值 | 用途 |
|---|---|---|
| `--z-below` | `-1` | 装饰底层：发光板点阵 `::before` |
| `--z-raised` | `1` | 局部抬起：粘性表头与冻结列、视口叠加控件、滚动叙事舞台 |
| `--z-sticky` | `20` | 回到顶部、浮动导航 |
| `--z-header` | `30` | 页眉 |
| `--z-overlay` | `40` | popover、提示框 |
| `--z-modal` | `50` | 模态层（共享层未引用） |
| `--z-toast` | `60` | 通知区 |
| `--z-skip` | `70` | 跳转链接 |

### 图形与媒体（16）

| Token | 值 | 用途 |
|---|---|---|
| `--ratio-golden` | `1.618` | `.hs-split` 两栏比例（共享层未引用） |
| `--graphic-stroke-hair` | `1px` | 图表网格、坐标轴与注释线 |
| `--graphic-stroke` | `1.5px` | 示意图节点与连线 |
| `--graphic-stroke-line` | `2.25px` | 图表数据线 |
| `--graphic-stroke-bold` | `2.5px` | 强调连线、激活节点 |
| `--icon-sm` | `1rem` | 16px 图标 |
| `--icon-md` | `1.25rem` | 20px 图标：图标按钮、页眉切换、回到顶部 |
| `--icon-lg` | `1.5rem` | 24px 图标 |
| `--icon-stroke` | `1.75` | 图标线宽约定（SVG 属性里写字面值 1.75）（共享层未引用） |
| `--ratio-wide` | `16 / 9` | 16:9（`.hs-media` 默认） |
| `--ratio-classic` | `3 / 2` | 3:2 |
| `--ratio-square` | `1 / 1` | 1:1 |
| `--ratio-portrait` | `4 / 5` | 4:5 |
| `--ratio-cinema` | `21 / 9` | 21:9（图片封面） |
| `--target-min` | `24px` | 最小目标 24px（WCAG 2.5.8）；表单控件最小高 |
| `--target-comfort` | `44px` | 主要与触控目标 44px |

### 时长（15）

| Token | 值 | 用途 |
|---|---|---|
| `--duration-feedback` | `100ms` | L1 按压、勾选、复制 |
| `--duration-fast` | `160ms` | L1 悬停；L2 退出 |
| `--duration-state` | `250ms` | L2 展开、tabs、popover、通知进入 |
| `--duration-scene` | `400ms` | L3 视图切换、灯箱、重排；滚动揭示 |
| `--duration-narrative` | `640ms` | L4 一段叙事或数据步 |
| `--duration-story` | `1000ms` | L4 单次连续序列上限（共享层未引用） |
| `--duration-ambient` | `18000ms` | L5 环境循环周期 |
| `--duration-loop` | `8000ms` | L5 小循环的最短周期：直播点、示意图流动线 |
| `--duration-spin` | `900ms` | 忙碌指示转一圈（功能性，不是环境动效） |
| `--duration-shimmer` | `1600ms` | 骨架屏微光扫过一次 |
| `--duration-follow` | `60ms` | L0 指针跟随的平滑（倾斜卡片） |
| `--duration-spring-fast` | `225ms` | 开关拇指（ζ0.9） |
| `--duration-spring` | `320ms` | tabs 指示条、抽屉、倾斜回位 |
| `--duration-spring-slow` | `485ms` | 大面板（共享层未引用） |
| `--duration-spring-expressive` | `435ms` | 场景级强调（共享层未引用） |

### 缓动（7）

| Token | 值 | 用途 |
|---|---|---|
| `--ease-standard` | `cubic-bezier(0.2, 0, 0, 1)` | 默认：起止都在屏内的变化、颜色与透明度 |
| `--ease-enter` | `cubic-bezier(0.05, 0.7, 0.1, 1)` | 进入视图；`HtmlStyle.tween` 的 `'out'` 缓动 |
| `--ease-exit` | `cubic-bezier(0.4, 0, 1, 1)` | 永久离开 |
| `--ease-in-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | 需要追踪的对象：数据、重排、view-transition group；`HtmlStyle.tween` 的默认缓动 |
| `--ease-linear` | `linear` | 恒速：`HtmlStyle.tween` 的 `'linear'` 缓动；滚动时间线、进度 |
| `--ease-spring` | `linear(…17 个停点…)` | 空间变化（只用于 transform） |
| `--ease-spring-expressive` | `linear(…17 个停点…)` | 场景级空间强调（只用于 transform） |

### 错开（4）

| Token | 值 | 用途 |
|---|---|---|
| `--stagger-dense` | `20ms` | 列表、表格逐项错开 |
| `--stagger-step` | `40ms` | 展示短语逐段错开 |
| `--stagger-window` | `240ms` | 错开总窗口上限（共享层未引用） |
| `--stagger-lead` | `80ms` | 文字揭示第一个短语前的停顿 |

### 位移与缩放（10）

| Token | 值 | 用途 |
|---|---|---|
| `--travel-nudge` | `2px` | 2px 微移：提示框进出 |
| `--travel-small` | `8px` | 8px：浮层、通知、对话框进出；环境漂移幅度 |
| `--travel-medium` | `16px` | 16px：次要内容揭示、回到顶部 |
| `--travel-scene` | `32px` | 32px：场景出入（共享层未引用） |
| `--parallax-distance` | `24px` | 视差上限（只用于装饰层） |
| `--scale-press` | `0.97` | 按压缩放 |
| `--scale-enter` | `0.96` | 对话框进入的起始缩放 |
| `--scale-hover` | `1.025` | 缩略图悬停放大 |
| `--scale-grow` | `1.06` | 播放按钮悬停放大 |
| `--scale-pop` | `1.12` | 按住的开关/滑杆拇指、激活的热点 |

### 打印专用（5）

对所有媒介声明（屏幕上误用时取纸面值，不会让声明静默失效）；只在 `print.css` 或页面的打印规则里引用。

| Token | 值 | 用途 |
|---|---|---|
| `--text-print` | `10.5pt` | A4 正文字号 |
| `--text-print-note` | `8.5pt` | 打印时侧注与表格字号 |
| `--leading-print` | `1.6` | 打印正文行高 |
| `--border-print` | `0.75pt` | 打印时板、终端、代码块、研究块等的线框 |
| `--border-print-note` | `1.5pt` | 打印时内联侧注的左线 |
<!-- /gen:catalogue -->

## 4. 覆写：减少动态与打印

`@media (prefers-reduced-motion: reduce)` 下（除非 `:root[data-motion="full"]`，即读者选择了“完整动效”）以及 `:root[data-motion="reduce"]` 时，tokens.css 把位移、缩放、错开归零，弹簧曲线换成 `--ease-standard`；时长 token 不变，所以状态变化仍是同时长的淡化（理由见 [philosophy.md](philosophy.md) D2）。组件另外按 `html[data-motion-state]` 关闭位移类动画，见 [动效系统](../motion.md)。

<!-- gen:overrides -->
两段覆写完全相同（脚本核对），共 16 条：

| Token | 默认值 | 覆写为 |
|---|---|---|
| `--travel-nudge` | `2px` | `0px` |
| `--travel-small` | `8px` | `0px` |
| `--travel-medium` | `16px` | `0px` |
| `--travel-scene` | `32px` | `0px` |
| `--parallax-distance` | `24px` | `0px` |
| `--scale-press` | `0.97` | `1` |
| `--scale-enter` | `0.96` | `1` |
| `--scale-hover` | `1.025` | `1` |
| `--scale-grow` | `1.06` | `1` |
| `--scale-pop` | `1.12` | `1` |
| `--stagger-dense` | `20ms` | `0ms` |
| `--stagger-step` | `40ms` | `0ms` |
| `--stagger-window` | `240ms` | `0ms` |
| `--stagger-lead` | `80ms` | `0ms` |
| `--ease-spring` | `linear(…17 个停点…)` | `var(--ease-standard)` |
| `--ease-spring-expressive` | `linear(…17 个停点…)` | `var(--ease-standard)` |

打印专用 token（不限媒介 `:root`）与 `@media print` 覆写：

| Token | 值 | 说明 |
|---|---|---|
| `--text-print` | `10.5pt` | 打印专用：A4 正文字号 |
| `--text-print-note` | `8.5pt` | 打印专用：打印时侧注与表格字号 |
| `--leading-print` | `1.6` | 打印专用：打印正文行高 |
| `--border-print` | `0.75pt` | 打印专用：打印时板、终端、代码块、研究块等的线框 |
| `--border-print-note` | `1.5pt` | 打印专用：打印时内联侧注的左线 |
| `--header-height` | `0px` | 覆写（屏幕默认 `3.75rem`）：打印时页眉隐藏，粘性偏移归零 |
<!-- /gen:overrides -->

## 5. 组件局部变量 `--hs-*`

tokens.css 规则 3 允许组件声明自己的局部变量。下表是共享 CSS 与 JS 中实际存在的全部 `--hs-*` 变量：“默认”取自读取处的回退值或组件自身的声明，“写入方”是声明它的选择器或写入它的脚本。

<!-- gen:hs-vars -->
**`--hs-surface`（上下文变量）**：当前所在表面的底色。纸面板、发光板、callout、研究块、摘要、设置卡、对话框等容器把它设为自己的底色；粘性表头与冻结列用它铺底，未设置时取画布色。当前由 19 条规则设置：`.hs-table--plate`、`.hs-plate`、`.hs-plate--outline`、`.hs-plate--lit`、`.hs-callout`、`.hs-callout--quiet`、`.hs-summary`、`.hs-popover`、`.hs-modal`、`.hs-drawer`、`.hs-block:is(…)`、`.hs-block[data-kind="insight"]`、`:is(…) .hs-block:is(…)`、`.hs-setup`、`.hs-case`、`.hs-debug`、`.hs-claim-card`。读取它的规则：`.hs-table thead th`、`.hs-table--freeze tr > :first-child`、`.hs-table.hs-table--freeze tbody tr:hover > :first-child`、`.hs-table.hs-table--freeze tbody tr[aria-selected="true"] > :first-child`。

**布局参数（页面可设）**

| 变量 | 默认 | 写入方 | 说明 |
|---|---|---|---|
| `--hs-bleed-l` | `0px` | `.hs-article`、`.hs-shell--longform > .hs-article`、`.hs-shell--docs > .hs-article` | wide 通道左侧外扩（≥768 为 3rem，≥1200 为 `--lane-bleed`） |
| `--hs-bleed-r` | `0px` | `.hs-article`、`.hs-article[data-margin="off"]`、`.hs-shell--longform > .hs-article` 等 4 处 | wide 通道右侧外扩（≥1200 为 0，`data-margin="off"` 时为 `--lane-bleed`） |
| `--hs-edge` | `var(--gutter)` | `.hs-article`、`.hs-shell > .hs-article` | `.hs-article` 两侧最小留白（外壳内为 0） |
| `--hs-gap` | `var(--space-3)`、`var(--space-5)`、`var(--space-6)`、`var(--space-8)` | 页面 | 原语的间距：`.hs-cluster` 默认 `--space-3`、`.hs-stack` `--space-5`、`.hs-switcher` 与 `.hs-grid` `--space-6`、`.hs-split` `--space-8` |
| `--hs-margin` | `0px` | `.hs-article`、`.hs-article[data-margin="off"]`、`.hs-shell--docs > .hs-article` | 边栏通道宽（≥1200 为 `--lane-margin`） |
| `--hs-margin-gap` | `0px` | `.hs-article`、`.hs-article[data-margin="off"]`、`.hs-shell--docs > .hs-article` | text 与边栏之间的间距（≥1200 为 `--lane-gap`） |
| `--hs-measure` | `var(--measure)` | `.hs-article`、`.hs-article:lang(zh)`、`.hs-article[data-measure="narrow"]` 等 5 处 | 文本通道宽：`.hs-article`（默认 36em、中文 40em、`data-measure="narrow"`、longform/docs 外壳 44em）与 `.hs-center` |
| `--hs-min` | `16rem` | 页面 | `.hs-grid` 单格最小宽 |
| `--hs-rail-w` | `var(--lane-rail)` | `.hs-shell` | 外壳导航栏宽 |
| `--hs-split-a` | `1fr` | `.hs-split--golden`、`.hs-split--reverse` | `.hs-split` 左列比例（`--golden` 为 1.618fr） |
| `--hs-split-b` | `1fr` | `.hs-split--golden`、`.hs-split--reverse` | `.hs-split` 右列比例（`--reverse` 为 1.618fr） |
| `--hs-threshold` | `40rem` | 页面 | `.hs-switcher` 由横排切为竖排的容器宽度阈值 |

**组件参数（页面可设，有默认值）**

| 变量 | 默认 | 写入方 | 说明 |
|---|---|---|---|
| `--hs-bar-color` | `var(--color-accent)` | 页面 | `.hs-statbar__fill` 颜色 |
| `--hs-chart-min` | `0px` | 页面 | `.hs-chart__canvas--scroll` 里 SVG 的最小绘制宽度（默认 0）；窄于它时图在自己的框里横滚，打印时失效 |
| `--hs-code-max` | `26rem` | 页面 | 限高代码块的最大高度 |
| `--hs-columns` | `3` | 页面 | `.hs-masonry` 列数 |
| `--hs-count-w` | `auto` | 页面 | 数字滚动 `.hs-count` 的最小宽，防止位数变化时抖动 |
| `--hs-figure-max` | `100%` | 页面 | `.hs-figure__frame[data-fit="natural"]` 的最大宽度（高而窄的原图限宽；默认 100%） |
| `--hs-fs` | `var(--text-2xs)`、`var(--text-svg)`、`var(--text-svg-lg)` | `.ch-tick--lg` | SVG 文字的设计字号，乘以 `--hs-k` 后在任何宽度保持该字号；示意图节点文字与 `.dg-label` 的回退值为 `--text-svg-lg`（14px），`.hm-label` 不低于 `--text-2xs` |
| `--hs-gallery-min` | `13rem` | 页面 | `.hs-gallery` 单格最小宽 |
| `--hs-kpi-count` | `4` | 页面 | `.hs-kpis` 在 ≥768px 的列数 |
| `--hs-panel-min` | `14rem` | 页面 | `.hs-panels` 单格最小宽 |
| `--hs-ratio` | `var(--ratio-wide)` | `.hs-media[data-ratio="classic"]`、`.hs-media[data-ratio="square"]`、`.hs-media[data-ratio="portrait"]` 等 4 处 | `.hs-media` 宽高比（`data-ratio` 选择 `--ratio-*`） |
| `--hs-rx` | `-14deg` | 页面 | `.hs-scene3d__object` 的 X 轴倾角 |
| `--hs-series` | `var(--color-data-focus)` | `.ch-context`、`.ch-s1`、`.ch-s2` 等 6 处 | 数据标记颜色；`.ch-s1`…`.ch-s5`、`.ch-context` 选择类别色 |
| `--hs-spine-w` | `6.5rem` | 页面 | `.hs-spine` 角色标签列宽（默认 `6.5rem`） |
| `--hs-stepper-digits` | `5` | 页面 | 数字步进器输入框按位数定宽（默认 5 位，`calc(位数 × 1ch + 两侧内边距)`） |
| `--hs-table-max` | `28rem` | 页面 | `.hs-table-wrap[data-max]` 的最大高度 |
| `--hs-table-min` | `0px` | 页面 | 表格最小宽，超出时在 `.hs-table-wrap` 内横向滚动 |
| `--hs-value` | `0` | 页面 | `.hs-statbar__fill` 的比例（0–1） |
| `--hs-viewport-h` | `26rem` | 页面 | `.hs-viewport` 最小高度 |
| `--hs-wght` | `400` | `.hs-weight-shift:is(…)` | `.hs-weight-shift` 悬停或聚焦时的目标字重 |

**组件内部变量（由变体选择器设置）**

| 变量 | 默认 | 写入方 | 说明 |
|---|---|---|---|
| `--hs-b` | `var(--color-accent)` | `.hs-block`、`.hs-block[data-kind="lemma"], .hs-block[data-kind="corollary"]`、`.hs-block[data-kind="assumption"]` 等 10 处 | `.hs-block` 研究块的类型色 |
| `--hs-b-surface` | `transparent` | `.hs-block`、`.hs-block:is(…)`、`.hs-block[data-kind="insight"]` 等 10 处 | `.hs-block` 研究块的底色 |
| `--hs-btn-bg` | `var(--color-accent)` | `.hs-button`、`.hs-button--quiet`、`.hs-button--ghost` 等 11 处 | `.hs-button` 底色（各变体与状态改写） |
| `--hs-btn-border` | `transparent` | `.hs-button`、`.hs-button--quiet`、`.hs-button[aria-pressed="true"]` | `.hs-button` 边框色 |
| `--hs-btn-fg` | `var(--color-text-on-accent)` | `.hs-button`、`.hs-button--quiet`、`.hs-button--ghost` 等 10 处 | `.hs-button` 文字色 |
| `--hs-c` | `var(--color-accent)` | `.hs-callout`、`.hs-callout[data-kind="info"]`、`.hs-callout[data-kind="tip"], .hs-callout[data-kind="success"]` 等 6 处 | `.hs-callout` 的状态色（竖条、标题） |
| `--hs-c-bg` | `var(--color-accent-surface)` | `.hs-callout`、`.hs-callout[data-kind="info"]`、`.hs-callout[data-kind="tip"], .hs-callout[data-kind="success"]` 等 6 处 | `.hs-callout` 的底色 |
| `--hs-claim-ink` | `var(--color-text-muted)` | `.hs-claim[data-claim="fact"]`、`.hs-claim[data-claim="measured"]`、`.hs-claim[data-claim="cited"]` 等 5 处 | `.hs-claim` 主张标签的文字色 |
| `--hs-claim-line` | `var(--color-line)` | `.hs-claim[data-claim="fact"]`、`.hs-claim[data-claim="measured"]`、`.hs-claim[data-claim="cited"]` 等 5 处 | `.hs-claim` 主张标签的描边色 |
| `--hs-key` | `var(--color-data-1)` | `.hs-key`、`.hs-key[data-series="2"]`、`.hs-key[data-series="3"]` 等 6 处 | 句内图例 `.hs-key` 的系列色（`data-series` 选择） |
| `--hs-shade-end` | `0` | `@keyframes hs-scroll-shade`；`@property` 注册 | 表格右侧滚动阴影强度（同上） |
| `--hs-shade-start` | `0` | `@keyframes hs-scroll-shade`；`@property` 注册 | 表格左侧滚动阴影强度（`<number>`，由滚动时间线驱动） |
| `--hs-step-mark` | `1.75rem` | `.hs-progress-steps > li` | `.hs-progress-steps > li` 的序号标记列宽，也是序号圆的直径 |
| `--hs-toast-glyph` | `"i"` | `.hs-toast[data-tone="info"]`、`.hs-toast[data-tone="success"]`、`.hs-toast[data-tone="warning"]` 等 4 处 | `.hs-toast[data-tone]` 图标字形，每种语气形状不同，不只靠颜色区分 |
| `--hs-toast-ink` | `var(--color-info)` | `.hs-toast[data-tone="info"]`、`.hs-toast[data-tone="success"]`、`.hs-toast[data-tone="warning"]` 等 4 处 | `.hs-toast[data-tone]` 图标的语气色 |
| `--hs-toast-line` | `var(--color-info-line)` | `.hs-toast[data-tone="info"]`、`.hs-toast[data-tone="success"]`、`.hs-toast[data-tone="warning"]` 等 4 处 | `.hs-toast[data-tone]` 按语气取的内描边色 |
| `--hs-toast-surface` | `var(--color-info-surface)` | `.hs-toast[data-tone="info"]`、`.hs-toast[data-tone="success"]`、`.hs-toast[data-tone="warning"]` 等 4 处 | `.hs-toast[data-tone]` 按语气取的底色（info / success / warning / danger） |

**运行时变量（脚本写入，页面不要设）**

| 变量 | 默认 | 写入方 | 说明 |
|---|---|---|---|
| `--hs-fill` | `50%` | `.hs-range`；hs-data.js、hs-motion.js | `.hs-range` 轨道已填充比例（`HtmlStyle.rangeFill`；回放进度条同样写入） |
| `--hs-ind-w` | `0` | hs-navigation.js | tabs 指示条宽度 |
| `--hs-ind-x` | `0` | hs-navigation.js | tabs 指示条位置 |
| `--hs-k` | `1` | `.hs-chart__canvas--scroll > svg`；hs-media.js、hs-spatial.js、html-style.js | SVG 文字缩放系数 = viewBox 宽 ÷ 渲染宽（`HtmlStyle.fitText`，限制在 0.5–2.6） |
| `--hs-kpi-size` | `var(--text-figure)` | hs-data.js | 极端长度 KPI 数值的自适应字号（`HtmlStyle.fitKpis` 写入，不低于 12px） |
| `--hs-line-start` | `0` | hs-code.js | 代码行号起点（`data-start`） |
| `--hs-pan-x` | `0` | hs-spatial.js | 平移缩放画布的横向平移 |
| `--hs-pan-y` | `0` | hs-spatial.js | 平移缩放画布的纵向平移 |
| `--hs-progress` | `0` | hs-navigation.js | 阅读进度条比例 |
| `--hs-split` | `50%` | `.hs-compare-media`；hs-media.js | `.hs-compare-media` 分界位置 |
| `--hs-tilt` | `0deg` | hs-motion.js | 倾斜卡片的角度 |
| `--hs-tilt-axis` | `0, 1, 0` | hs-motion.js | 倾斜卡片的旋转轴 |
| `--hs-zoom` | `1` | hs-spatial.js | 平移缩放画布的缩放 |

**没有 `--hs-` 前缀的组件变量**（违反 tokens.css 规则 3，见 §7）：`--i` 错开序号（`hs-motion.js` 写入，`motion.css` 读取）；`--x` 热点横坐标（页面在 `.hs-hotspot` 上写，`media.css` 读取）；`--y` 热点纵坐标（同上）。
<!-- /gen:hs-vars -->

## 6. 共享层未引用的 token

<!-- gen:unreferenced -->
以下 28 个 token 在 `assets/css`、`assets/js` 与 `assets/templates` 中都没有被引用（脚本扫描当前文件）。它们是合法的公共 API，页面可以使用，但共享层没有示范：

`--color-surface-band`、`--color-on-accent-container`、`--color-rose-container`、`--color-on-rose-container`、`--color-link-visited`、`--color-data-hc-1`、`--color-data-hc-2`、`--color-data-hc-3`、`--color-data-hc-4`、`--color-data-hc-5`、`--weight-black`、`--tracking-label`、`--tracking-caps`、`--space-0`、`--space-11`、`--bp-sm`、`--bp-md`、`--bp-lg`、`--bp-xl`、`--bp-2xl`、`--ratio-golden`、`--z-modal`、`--icon-stroke`、`--duration-story`、`--duration-spring-slow`、`--duration-spring-expressive`、`--stagger-window`、`--travel-scene`。
<!-- /gen:unreferenced -->

## 7. 命名约定说明

1. 共享 CSS 中的组件局部变量（如 `--hs-c`、`--hs-b`、`--hs-k`、`--hs-gap`、`--hs-fill`）采用简短语义名；`--i`、`--x`、`--y` 为文档约定的作者/运行时输入变量（`check.py` 放行）。
2. 共享 CSS 里的原始颜色、字号、时长、缓动与 `z-index` 字面值均已清零；个别布局比例局部变量（如 `.hs-split` 的 `--hs-split-a/-b: 1.618fr`）直接使用无单位比例。
