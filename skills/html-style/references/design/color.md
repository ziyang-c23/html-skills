# 颜色

## 什么时候读这份文件

需要给文字、表面、状态、数据图或代码选颜色，检查对比度，或准备新增颜色 token 时读。所有颜色只在 [tokens.css](../../assets/css/tokens.css) 定义一次（`light-dark()` 同时写浅色与深色）；页面和组件只引用这里列出的语义 token。

---

## 1. 来源与生成方式

基础配色采用 Material HCT 方案（hue 315、TonalSpot、spec 2025），并在此基础上按色域与对比度约束派生状态色和数据可视化色。tokens.css 的原语注释用三个来源标签：

| 标签 | 含义 | 对应原语 |
|---|---|---|
| `[scheme]` | 基础 HCT 方案角色色 | `--scheme-l-*`、`--scheme-d-*`，以及 `--shadow-ink-l`、`--scrim-l` |
| `[ramp]` | 同一 HCT 色调调色板（hue 314.92 / 玫瑰 354.9）取出的色阶 | `--palette-plum-*`、`--palette-rose-*`、`--palette-neutral-*`、`--palette-nv-*` |
| `[derive]` | 为状态与数据可视化扩展的色值，方法如下 | `--hue-*`、`--data-cat-*`、`--data-cool-*` |

`[derive]` 的方法：

- **状态色**（`--hue-info-*`、`--hue-success-*`、`--hue-warning-*`）：取 note 250°、tip 180°、warning 60° 三个色相，控制彩度全部落在 sRGB 色域内。结果：浅色 info `#005798` oklch(45.0% 0.127 250)、success `#006457` oklch(45.1% 0.082 180)、warning `#8a4b00` oklch(47.9% 0.112 60)；深色三者明度都在 74.9–75.1%。danger 直接使用 HCT error 角色（`#a8364b` / `#f97386`），与主色同源。
- **类别色**（`--data-cat-*`）：取五个基准色相（主色 312°、青绿 180°、琥珀 60°、蓝 250°、玫瑰 354°），在明度网格上搜索，约束每色对卡片 ≥3:1，目标是正常视觉与 Machado 2009 红/绿/蓝色盲模拟（严重度 1.0）下两两 OKLab ΔE 的最小值最大。浅色主色取 `#a871c9`（对白 3.58、对画布 3.24）。
- **发散冷端**（`--data-cool-*`）：OKLCH 色相 250°，明度逐级对齐玫瑰色阶（浅色 40.7 / 58.0 / 75.2%，对应 rose-30/50/70），彩度 0.070–0.087，全部在色域内。

语义层另有两类派生色，都在 tokens.css 中用 `color-mix(in oklab, …)` 写成公式而不是常量：状态底色 `--color-*-surface`（状态色 7–9% 混入画布）与状态线 `--color-*-line`（55%），以及半透明状态层 `--color-accent-wash`（7%）/`--color-accent-wash-strong`（13%）和代码行底色。下文表中的 HEX 是这些公式在两种主题下的结果。

## 2. 角色与取值

“浅 / 深”为解析后的 sRGB 值。半透明 token 标出 alpha。

### 2.1 画布与表面

| Token | 浅 | 深 | 来源 | 用途 |
|---|---|---|---|---|
| `--color-canvas` | `#faf1f9` | `#100d11` | scheme：浅 = surface-container-low，深 = surface | 页面底色，粉紫画布 |
| `--color-surface` | `#ffffff` | `#231e25` | scheme：浅 = lowest，深 = container-high | 纸面：`.hs-plate`、`.hs-summary`、代码块、表单控件 |
| `--color-surface-raised` | `#ffffff` | `#29242c` | scheme：深 = container-highest | 浮层：`.hs-popover`、`.hs-modal`、`.hs-drawer`、画布卡片 |
| `--color-surface-tint` | `#fff7fd` | `#161217` | scheme：浅 = surface，深 = container-low | 轻抬升：`.hs-aside`、行内目录、`.hs-output`；也是夜色表面（发光板、终端）的底色 |
| `--color-surface-well` | `#f5ebf4` | `#1c181e` | scheme：container | 凹陷：行内代码、代码标题栏、进度轨道、占位 |
| `--color-surface-band` | `#efe5ef` | `#302a33` | scheme：浅 = container-high，深 = surface-bright | 表头与分组带（当前未被组件使用，见 §10） |
| `--color-surface-inverse` | `#332f34` | `#e8e0e6` | ramp：neutral-20 / neutral-90 | 通知、提示框、跳转链接 |
| `--color-scrim` | `#110b13` a=0.32 | `#000000` a=0.62 | scheme：scrim 角色（oklch 写法） | 模态背景遮罩 |

层级靠色调建立：纸面对画布 1.10:1（浅）/ 1.18:1（深）；表头带对纸面 1.23 / 1.17；阴影只给浮起的元素（`--shadow-raised` / `--shadow-overlay` / `--shadow-modal`）。

### 2.2 文字

| Token | 浅 | 深 | 来源 | 用途 |
|---|---|---|---|---|
| `--color-text` | `#363039` | `#ede2ee` | scheme：on-surface | 正文。整个系统只用这一种 ink |
| `--color-text-strong` | `#1f1a22` | `#f9edf9` | ramp：nv-10 / nv-95 | 标题、`strong`、`dfn`、表头、读数 |
| `--color-text-muted` | `#645d66` | `#b2a8b3` | scheme：on-surface-variant | 图注、元数据、侧注、坐标标签 |
| `--color-text-faint` | `#7d747f` | `#978e98` | ramp：nv-50 / nv-60 | 只用于装饰性文字：行号、括号、分隔符 |
| `--color-text-inverse` | `#f7eef5` | `#332f34` | ramp：neutral-95 / neutral-20 | 反色表面上的文字 |
| `--color-text-on-accent` | `#fff6fd` | `#4d385a` | scheme：on-primary | 实心强调色按钮、当前页码、热点编号 |

### 2.3 强调色与玫瑰色

| Token | 浅 | 深 | 来源 | 用途 |
|---|---|---|---|---|
| `--color-accent` | `#715483` | `#d9bde7` | scheme：primary | 链接、焦点环、主按钮、当前指示、数据焦点系列 |
| `--color-accent-strong` | `#573c69` | `#f3daff` | ramp：plum-30 / plum-90 | 悬停与按下 |
| `--color-accent-container` | `#ebc8ff` | `#604a6e` | scheme：primary-container | 不定进度条的光带、深读层 `[data-layer="deep"]` 的竖线；与 `--color-selection` 同值 |
| `--color-on-accent-container` | `#593e6c` | `#f4dbff` | scheme | 位于 accent-container 上的文字 |
| `--color-accent-quiet` | `#efdcf5` | `#43374a` | scheme：secondary-container | “选中但不喧宾夺主”：命令菜单当前项、按下的 chip、徽标、选中行 |
| `--color-on-accent-quiet` | `#5a4d61` | `#cbb9d1` | scheme | 位于 accent-quiet 上的文字 |
| `--color-accent-wash` | `#715483` a=0.07 | `#d9bde7` a=0.07 | 公式 | 悬停状态层 |
| `--color-accent-wash-strong` | `#715483` a=0.13 | `#d9bde7` a=0.13 | 公式 | 当前项光晕：时间轴当前点、当前步骤号、滑杆拇指聚焦（tokens.css 注释称“pressed layer”，目前没有组件把它用作按下层） |
| `--color-accent-surface` | `#f0e5f0` | `#1b171d` | 公式：accent 7% 混入画布 | 默认 callout 底、`:target` 公式高亮、基线行 |
| `--color-rose` | `#825064` | `#ffd1e1` | scheme：tertiary | 第二色相：`data-kind="insight"`、`callout[data-kind="key"]`、代码类型名 |
| `--color-rose-container` | `#fdbdd5` | `#66394c` | 浅 scheme；深 ramp rose-30 | 玫瑰容器（当前未被组件使用） |
| `--color-on-rose-container` | `#65374b` | `#ffd9e5` | scheme / ramp rose-90 | 玫瑰容器上的文字 |

### 2.4 链接、线条、焦点、选区

| Token | 浅 | 深 | 来源 | 用途 |
|---|---|---|---|---|
| `--color-link` | `#715483` | `#d9bde7` | = accent | 链接文字 |
| `--color-link-hover` | `#573c69` | `#f3daff` | = accent-strong | 悬停文字；悬停时下划线改为 `currentColor` |
| `--color-link-underline` | `#c09fd3` | `#705382` | ramp：plum-70 / plum-40 | 静止下划线（1px，偏移 0.22em） |
| `--color-link-visited` | `#815064` | `#f4b5cc` | ramp：rose-40 / rose-80 | 已访问链接（当前未被 base.css 使用） |
| `--color-line` | `#b9afba` | `#4c464f` | scheme：outline-variant | 装饰线：分隔线、表格线、引用竖线 |
| `--color-line-subtle` | `#dcd1dd` | `#342e37` | ramp：nv-85 / nv-20 | 纸面内的发丝线、图表网格 |
| `--color-line-strong` | `#807882` | `#7b737d` | scheme：outline | 控件边框（需要 ≥3:1 的地方）、坐标轴 |
| `--color-focus` | `#715483` | `#d9bde7` | = accent | 焦点环（2px 实线，偏移 2px） |
| `--color-selection` | `#ebc8ff` | `#604a6e` | scheme：primary-container | `::selection` 底色，文字取 text-strong |
| `--color-mark` | `#f3daff` | `#4b305d` | ramp：plum-90 / plum-25 | `<mark>` 底色 |

### 2.5 状态

| Token | 浅 | 深 | 用途 |
|---|---|---|---|
| `--color-info` | `#005798` | `#67b3ff` | 说明、引用类主张、代码函数名 |
| `--color-success` | `#006457` | `#00c9b1` | 完成、实测类主张、代码字符串、检查点 |
| `--color-warning` | `#8a4b00` | `#ee9748` | 警示、推测类主张、假设、局限、代码数字 |
| `--color-danger` | `#a8364b` | `#f97386` | 错误、反例、失败、删除 |
| `--color-info-surface` | `#e7e4f2` | `#171820` | 8% 混入画布：callout、徽标、alert 底 |
| `--color-success-surface` | `#e8e5eb` | `#15191c` | 8% |
| `--color-warning-surface` | `#f0e1e4` | `#201817` | 9% |
| `--color-danger-surface` | `#f5e2ea` | `#1f1419` | 8% |
| `--color-info-line` | `#7b9cc5` | `#406289` | 55%：状态边框（装饰性，见 §3） |
| `--color-success-line` | `#7ea29c` | `#266c63` | 同上 |
| `--color-warning-line` | `#bd947a` | `#805432` | 同上 |
| `--color-danger-line` | `#d28c95` | `#86434e` | 同上 |

### 2.6 数据与图表

使用规则见 §5。图表结构色：`--color-chart-grid` = line-subtle，`--color-chart-axis` = line-strong，`--color-chart-label` = text-muted。

| Token | 浅 | 深 | 备注 |
|---|---|---|---|
| `--color-data-1` | `#a871c9` | `#dcaff8` | 藕紫 312° |
| `--color-data-2` | `#008777` | `#83f6e1` | 青绿 180° |
| `--color-data-3` | `#9a5505` | `#de9a60` | 琥珀 60° |
| `--color-data-4` | `#085491` | `#5b97d3` | 蓝 250° |
| `--color-data-5` | `#76254c` | `#b9698b` | 玫瑰 354° |
| `--color-data-focus` | `#715483` | `#d9bde7` | = accent，唯一被突出的系列 |
| `--color-data-context` | `#888287` | `#888287` | ramp neutral-55，背景语境系列 |
| `--color-seq-1` … `--color-seq-7` | `#fbecff` → `#4b305d` | `#341a45` → `#ebc8ff` | plum 色阶；深色主题反向，低值退后 |
| `--color-div-n3` / `n2` / `n1` | `#66394c` / `#9d687d` / `#d69bb1` | `#f4b5cc` / `#b98196` / `#815064` | 负端：玫瑰 |
| `--color-div-0` | `#e8e0e6` | `#3e3a3f` | 中点：ramp neutral-90 / neutral-25 |
| `--color-div-p1` / `p2` / `p3` | `#84b3e4` / `#527eab` / `#254c72` | `#3b648e` / `#6b98c7` / `#a7cef6` | 正端：冷蓝 |
| `--color-data-hc-1` … `hc-5` | = text / accent / success / warning / info | 同左 | 高对比组 |

### 2.7 代码

| Token | 映射 | 浅 | 深 |
|---|---|---|---|
| `--color-code-surface` | surface | `#ffffff` | `#231e25` |
| `--color-code-text` | text | `#363039` | `#ede2ee` |
| `--color-code-comment` | text-muted | `#645d66` | `#b2a8b3` |
| `--color-code-keyword` | accent | `#715483` | `#d9bde7` |
| `--color-code-string` | success | `#006457` | `#00c9b1` |
| `--color-code-number` | warning | `#8a4b00` | `#ee9748` |
| `--color-code-function` | info | `#005798` | `#67b3ff` |
| `--color-code-type` | rose | `#825064` | `#ffd1e1` |
| `--color-code-line-number` | text-faint（装饰） | `#7d747f` | `#978e98` |
| `--color-code-highlight` | accent 9% 混入 surface | `#f1eff4` | `#312a34` |
| `--color-code-inserted` | success 11% | `#e5edeb` | `#292e33` |
| `--color-code-deleted` | danger 10% | `#f8ebec` | `#36262e` |

## 3. 对比度

WCAG 2.x 相对亮度公式，浅 | 深。`color-mix()` 在 OKLab 中插值后量化到 8 位 sRGB；半透明层按 sRGB 合成到它实际所在的表面。核对方法：在 Chromium 159 中把全部 89 个颜色 token 分别在浅色与深色下画在画布上、截图读回像素——172 个不透明值（含 `color-mix()` 结果）与计算逐位一致；6 个半透明层（`--color-scrim`、`--color-accent-wash`、`--color-accent-wash-strong`）的绘制结果比数学合成低 1/255（浏览器取整），本文涉及半透明层的数值一律用实际绘制值。正文需要 ≥4.5，控件边界与图形对象需要 ≥3（WCAG 1.4.3 / 1.4.11）。本文数值由 `python3 scripts/contrast.py` 计算（见 §10）。

| 前景 | 背景 | 浅 | 深 | 判断 |
|---|---|---:|---:|---|
| text | canvas | 11.60 | 15.37 | AAA |
| text | surface | 12.81 | 13.02 | AAA |
| text | surface-well | 11.03 | 13.94 | AAA |
| text | surface-band | 10.45 | 11.11 | AAA |
| text-strong | canvas | 15.47 | 17.02 | AAA |
| text-muted | canvas | 5.76 | 8.41 | AA |
| text-muted | surface | 6.36 | 7.12 | AA |
| text-muted | surface-band | 5.19 | 6.08 | AA |
| **text-faint** | canvas | **4.07** | 6.10 | 浅色不足 4.5：只可装饰 |
| **text-faint** | surface | **4.49** | 5.17 | 同上 |
| text-inverse | surface-inverse | 11.59 | 10.17 | AAA |
| accent（链接、焦点） | canvas | 5.77 | 11.38 | AA |
| accent | surface | 6.37 | 9.65 | AA |
| accent-strong | canvas | 8.43 | 14.97 | AAA |
| text-on-accent | accent | 6.02 | 6.10 | AA（实心按钮） |
| text-on-accent | accent-strong | 8.80 | 8.03 | AAA（按钮悬停） |
| on-accent-container | accent-container | 6.11 | 6.08 | AA |
| on-accent-quiet | accent-quiet | 6.08 | 6.05 | AA |
| rose | surface | 6.40 | 12.04 | AA |
| on-rose-container | rose-container | 6.09 | 7.23 | AA |
| link-visited | canvas | 5.82 | 11.33 | AA |
| link-underline | canvas | 2.08 | 2.99 | 装饰（链接靠文字颜色与下划线形状识别） |
| line-strong | canvas | 3.86 | 4.22 | ≥3，可做控件边框 |
| line-strong | surface | 4.26 | 3.58 | ≥3 |
| line | surface | 2.12 | 1.79 | 只可装饰 |
| line-subtle | surface | 1.48 | 1.24 | 只可装饰 |
| 状态色 info / success / warning / danger | canvas | 6.75 / 6.42 / 6.16 / 5.77 | 8.71 / 9.18 / 8.42 / 7.19 | AA |
| 状态色 | 各自的 `-surface` | 5.96 / 5.69 / 5.38 / 5.15 | 7.97 / 8.41 / 7.60 / 6.67 | AA（徽标、alert 标题） |
| text | 各状态 `-surface` | 10.13–10.34 | 13.88–14.26 | AAA |
| 状态线 `-line` | canvas | 2.40–2.57 | 2.69–3.13 | 装饰：callout 竖条与主张标签描边，含义由文字承担 |
| text-strong | selection | 11.58 | 6.85 | AA |
| text | mark | 9.94 | 8.89 | AAA |
| text-strong | accent-wash 绘制在 canvas 上（悬停，`#f0e6f0` / `#1d191f`） | 14.06 | 15.28 | AAA |
| accent（滑杆已填充段） | line（未填充轨道） | 3.00 | 5.39 | 浅色刚到 3:1；滑杆位置主要由拇指（accent，对画布 5.77 / 11.38）表达 |

## 4. 表面使用规则

1. 页面底永远是 `--color-canvas`；要“托起”一块内容用 `--color-surface`，不要用阴影。
2. 纸面内部的凹陷（代码标题栏、行内代码、轨道）用 `--color-surface-well`；需要比纸面更亮的浮层用 `--color-surface-raised`。
3. 数据面板只靠 1.10:1 的纸面/画布差不够分辨时，加 `--color-line-subtle` 边框（`.hs-dash__panel`、`.hs-kpi--card` 已这样做）。
4. 夜色岛屿（发光板、视口、终端、灯箱）只设 `color-scheme: dark`，不改任何颜色 token。

## 5. 数据可视化

**类别色**

- 最多 5 个类别（`--color-data-1` … `5`，SVG 类 `.ch-s1` … `.ch-s5`），另加一个灰色语境（`--color-data-context` / `.ch-context`）和一个焦点系列（`--color-data-focus`，默认 `--hs-series`）。总数不超过 7。
- 类别色对卡片的对比：浅色 3.58 / 4.44 / 5.71 / 7.81 / 9.82，深色 8.98 / 12.64 / 6.93 / 5.31 / 4.25，均 ≥3，可直接做细线和小点。对画布：浅色最低 3.24（data-1）。
- 色觉模拟（Machado 2009，严重度 1.0）下两两 OKLab ΔE×100 的最差值：浅色 11.9、深色 10.7，都出现在 deutan 下的 data-1 与 data-2 之间。需要区分这两条时，额外用线型（`.ch-dash`）或直接标注。
- 语境灰对卡片为 3.76（浅）/ 4.35（深）（满足图形对象 ≥3:1），但视觉上仍退后：应直接在线端标注名称，不作为唯一区分手段。
- 句内图例：正文里用 `.hs-key[data-series="1…5|focus"]`（下划线 + 圆点 + 颜色），聚焦或悬停时联动图中 `[data-active]` 标记（`data-hs="keys"`，见 [交互系统](../interaction.md)）。

**顺序色**（`--color-seq-1` … `7`，热图类 `.hm-1` … `.hm-7`，图例 `.hs-legend__ramp`）

- 对纸面达到 3:1 的起点：浅色 seq-5（5.38；seq-4 为 2.97，接近 3:1），深色 seq-4（3.04）。seq-1 至 seq-3 只用于大面积填充，不用于细线或小点。
- OKLCH 明度单调：浅色 96.0 → 36.2%，深色 27.6 → 88.0%。深色主题把色阶反过来，使低值接近画布、向后退。
- 格内数字标签（热图格、堆叠柱段）的字色逐格按对比度选：`HtmlStyle.chart` 读出每个格子的计算填充色，比较它与 `--color-text-strong`、`--color-text-inverse` 的 WCAG 对比度，取较高者（`.hm-label--light` / `.hm-label--dark`）；对于自定义填充或堆叠柱等两者都不到 4.5 的中间色，保持 `--color-text-strong` 并加一圈 `--color-text-inverse` 的 halo（`.hm-label--halo`，3px 描边，`paint-order: stroke`），数字读在 halo 上（浅 15.05、深 11.59）。切换 `data-theme` 或系统深浅色时重新选择。内置顺序色阶 7 级均已避开两种字色都不足 4.5 的死区（浅色约 0.156–0.227，深色约 0.156–0.309），无需 halo：

  | 级 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | 浅色：所选字色的对比 | 15.09 | 11.58 | 7.90 | 5.76 | 4.74 | 6.57 | 9.84 |
  | 深色：所选字色的对比 | 13.42 | 9.85 | 6.57 | 4.74 | 4.72 | 6.65 | 8.92 |

  标签字号不低于 `--text-2xs`（12px）。

**发散色**（`--color-div-n3` … `--color-div-p3`，图例 `.hs-legend__ramp--div`）

- 负端玫瑰、正端冷蓝、中点浅灰（不是白）。对称两级的 OKLCH 明度相差不超过 0.1 个百分点（浅色 40.6/40.7、58.0/58.0、75.2/75.2；深色 83.7/83.7、66.5/66.6、49.3/49.2），所以只看明度时两端对称。
- 中点对纸面：浅 1.29、深 1.47。零值区域需要描边或标注时用 `--color-line`。

**高对比组**（`--color-data-hc-1` … `5` = text / accent / success / warning / info）

- 对画布全部 ≥5.77（浅）/ ≥8.42（深），用于打印、很小的标记或必须强调的场合。当前没有组件自动切换到这一组（见 §10）。

**永远不只靠颜色**

- 线条用 `.ch-label` 在线端直接标注；多系列同时用线型（`.ch-dash`）或标记形状。
- 图例 `.hs-legend` 中的色块要与图中形状一致：线用 `.hs-swatch--line`，点用 `.hs-swatch--dot`。
- 突出一个系列时把其余系列压暗：给 SVG 设 `data-hs-series-dim`，被突出的标记设 `data-active`（其余 `.ch-line`、`.ch-bar` 不透明度 0.25）。
- 误差带与置信区间：同色相面积 `.ch-band`（不透明度 0.14），面积图 `.ch-area`（0.16）。

## 6. 代码配色

代码块是纸面（`--color-code-surface` = surface），不在浅色主题里放深色面板。记号类在 `technical.css`：`.tok-k`（关键字，medium 字重）、`.tok-s`、`.tok-c`（斜体）、`.tok-n`、`.tok-f`、`.tok-t`、`.tok-a`（属性/装饰器，同类型色）、`.tok-v`（变量，text-strong）、`.tok-o` / `.tok-p`（运算符与标点，text-muted）、`.tok-err`（波浪下划线）。

| 记号 | 在代码面上 浅 | 深 | 在高亮行上 浅 | 深 |
|---|---:|---:|---:|---:|
| 正文 `--color-code-text` | 12.81 | 13.02 | 11.22 | 11.06 |
| 注释 | 6.36 | 7.12 | 5.57 | 6.05 |
| 关键字 | 6.37 | 9.65 | 5.58 | 8.19 |
| 字符串 | 7.09 | 7.78 | — | — |
| 数字 | 6.80 | 7.13 | — | — |
| 函数 | 7.46 | 7.38 | — | — |
| 类型 | 6.40 | 12.04 | — | — |
| 行号（装饰） | 4.49 | 5.17 | — | — |

插入行与删除行底色上的正文为 10.77 / 10.90 与 11.04 / 11.34。差异行行首的 `+` / `-` 是真实文本：`hs-code.js` 把它包进 `.hs-diff-mark`，插入为 success（在插入行底色上 5.96 / 6.52）、删除为 danger（在删除行底色上 5.49 / 5.31），并加粗，不只靠底色。终端（`.hs-terminal`）是夜色表面，提示符 `.hs-prompt` 用 accent，命令 `.hs-cmd` 用 text-strong，输出 `.hs-out` 用 text-muted，错误 `.hs-err` 用 danger，成功 `.hs-ok` 用 success，数值见 §7。

## 7. 夜色表面上的对比度

发光板、视口、终端、灯箱都设 `color-scheme: dark`，底色为暗色 `--color-surface-tint`（`#161217`）。发光板顶部叠一层径向光：渐变起点是 accent 17%（合成后 `#372f3a`），但起点在板的上边缘之外，板内看不到这么亮。实测（Chromium 159，截图读像素）：上边缘中部的光晕为 `#2f2832`，叠上点阵纹理后最亮的像素为 `#322b34`；渐变尺寸按板的宽高取百分比，所以与板的大小无关。下表第二列按这个最亮像素计算。

| 前景（暗色值） | 在 `#161217` 上 | 在光晕最亮处 `#322b34` |
|---|---:|---:|
| text | 14.75 | 10.92 |
| text-strong | 16.34 | 12.09 |
| text-muted | 8.07 | 5.97 |
| text-faint | 5.86 | 4.34 |
| accent | 10.93 | 8.09 |
| success / info / warning | 8.82 / 8.36 / 8.08 | 6.53 / 6.19 / 5.98 |
| danger | 6.91 | 5.11 |

所以发光板顶部的光晕区域不放 `--color-text-faint` 文字。

## 8. 选区、标记、焦点与状态层

- `::selection`：底 `--color-selection`，文字 `--color-text-strong`（11.58 / 6.85）。
- `<mark>`：底 `--color-mark`，文字继承（9.94 / 8.89），圆角 `--radius-xs`。
- 焦点：`:focus-visible { outline: var(--focus-width) solid var(--color-focus); outline-offset: var(--focus-offset) }`，即 2px accent 实线、偏移 2px，对画布 5.77 / 11.38。表单控件（`.hs-input`、`.hs-select`、`.hs-textarea`）用同一个焦点环，边框同时变为 accent；滑杆拇指、分段控件与搜索框也画 `--color-focus` 外框，滑杆拇指另加 `--color-accent-wash-strong` 光晕。
- 悬停层 `--color-accent-wash`：实际绘制在画布上为 `#f0e6f0`（浅）/ `#1d191f`（深），正文在其上 10.55 / 13.80，text-strong 14.06 / 15.28。`--color-accent-wash-strong` 绘制为 `#e8dce9` / `#29232c`，目前只用作圆点与拇指外的光晕，不垫在文字下面。
- 当前/选中用 `--color-accent-quiet`，与焦点环（accent 实线）在视觉上可区分。

## 9. 该做与不该做

| 该做 | 不该做 |
|---|---|
| 只写 `var(--color-*)`；需要变体时在 tokens.css 新增语义 token | 在页面或组件里写 hex、rgb、hsl、oklch 常量 |
| 夜色区域只设 `color-scheme: dark` 或 `data-theme="dark"` | 为暗色区域复制一套颜色变量 |
| 链接保持 accent 文字 + 下划线两种信号 | 去掉链接下划线，只靠颜色 |
| 状态同时给图标/符号/文字（如 `.hs-field__error::before` 的 ✕、`.hs-alert::before` 的 !） | 只把边框变红表示错误 |
| 图表用 ≤5 个类别色 + 灰色语境 + 一个焦点系列 | 彩虹色板，或超过 7 种颜色 |
| 必读文字用 `--color-text-muted` 或更深 | 把 `--color-text-faint` 用于来源、提示、刻度等必读文字 |
| 需要第三色相时先用 `--color-rose` | 引入既定色相之外的新品牌色 |
| JS/canvas 取色用 `HtmlStyle.color('--color-accent', el)`，它按元素所在的 color-scheme 解析 | 在 JS 中硬编码颜色，或从 `:root` 读颜色后用于夜色岛屿 |

## 10. 已知缺口与设计边界

1. `--color-text-faint` 仅用于装饰（排序箭头、`.hs-no` 的 ○、`.hs-cite` 的括号、面包屑分隔符、目录树的 `/`、空状态符号、禁用页码）。`.hs-anchor` 使用 `--color-text-muted`（对画布 5.76:1），在触屏（`hover: none`）下以完整不透明度常显。
2. 预留的公共语义 token（`--color-surface-band`、`--color-data-hc-*`、`--color-link-visited`、`--color-rose-container`、`--color-on-rose-container`、`--color-on-accent-container`）可供页面直接使用；打印或高对比模式不自动切换到 `--color-data-hc-*`。
3. 类别色 data-1 与 data-2 在 deutan 模拟下最接近（11.9 / 10.7），两者同时出现时需配合线型或直接标注。
4. 滑杆 `.hs-range` 的轨道填充由 `--hs-fill` 绘制，`hs-data.js` 自动同步它；无 JS 静态页需在元素 `style` 里写初始 `--hs-fill`（Firefox 用原生 `::-moz-range-progress`）。浅色下已填充段与未填充轨道对比度为 3.00:1。
5. `scripts/check.py` 会自动调用 `scripts/contrast.py --verify references/design/color.md` 核对文中全部静态颜色对；半透明层与发光板光晕的像素级对比度仍需在修改相关 token 后用浏览器复测。
