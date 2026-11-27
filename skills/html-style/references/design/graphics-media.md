# 图形与媒体

## 什么时候读这份文件

画图标、数据图、架构图/流程图，排图片、视频、音频，写图注，或检查图形的可访问性时读。SVG 词汇表在 `assets/css/components/data.css`（`.ch-*`、`.hm-*`）、`technical.css`（`.dg-*`）、`spatial.css`（`.gx-*`）；媒体容器在 `media.css`；图注在 `editorial.css`；SVG 文字定尺寸由 `assets/js/html-style.js` 的 `HtmlStyle.fitText` 完成。

---

## 1. 图标

| Token | 值 | 用于 |
|---|---|---|
| `--icon-sm` | 1rem（16px） | 搜索框内图标 `.hs-search svg` |
| `--icon-md` | 1.25rem（20px） | `.hs-icon-button svg`、页眉切换按钮 `.hs-toggle svg`、命令菜单输入框图标、回到顶部 |
| `--icon-lg` | 1.5rem（24px） | 媒体播放按钮 `.hs-media__play svg` |
| `--icon-stroke` | 1.75（24 单位 viewBox） | 线宽约定 |

写法（与模板 `assets/templates/page.html` 一致）：内联手绘或精简 SVG（离线零外链，不引入外部图标库），统一 `viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"`；图形本体落在居中 **18×18 光学安全区**内（四周保留 3 单位透明留白，防止视觉胀大或贴边），细密图元可按需取 `1.5` 线宽。装饰性图标加 `aria-hidden="true"`。SVG 属性读不到 CSS 变量，所以 1.75 是写在标记里的字面值，须与 `--icon-stroke` 保持一致。只有图标的按钮必须有 `aria-label`；`.hs-icon-button` 的点击区为 40×40px。图标跟随 `currentColor`，不单独上色。

## 2. 线条

- `--graphic-stroke`（1.5px）：示意图节点边框与连线；`--graphic-stroke-bold`（2.5px）：强调连线 `.dg-edge--accent` 与激活节点。
- 图表网格与坐标轴 1px，`shape-rendering: crispEdges`；数据线 `.ch-line` 2.25px，圆头圆角；标注线 `.ch-annot` 1px；参考线 `.ch-rule` 1.5px 虚线 3/3，强调色。
- 被缩放的示意图需要保持线宽时，给路径加 `vector-effect: non-scaling-stroke`。

## 3. 恒定字号的 SVG 文字

图在 viewBox 单位里绘制，但标签应在任何宽度下都以设计字号显示：

```css
.ch-tick { font-size: calc(var(--hs-fs, var(--text-svg)) * var(--hs-k, 1)); }
```

- `HtmlStyle.fitText(scope)` 找到范围内带 `viewBox` 的顶层 `svg`，计算 `--hs-k = viewBox 宽 ÷ 渲染宽`（限制在 0.5–2.6），写在该 `svg` 上，并用 ResizeObserver 跟踪尺寸变化；处理过的 `svg` 标记 `data-hs-fit`。启动时和 `load` 事件后各运行一次；`HtmlStyle.chart` 新建图时也会调用。
- 只处理位于 `.hs-figure`、`.hs-plate`、`.hs-chart`、`.hs-panel`、`.hs-viewport`、`.hs-diagram` 或 `[data-hs-fit-scope]` 内的 `svg`，嵌套 `svg` 跳过。
- 没有 JS 时 `--hs-k` 取 1，文字随图缩放，仍然可读。
- 各类默认设计字号 `--hs-fs`：`.ch-tick`、`.ch-axis text`、`.ch-title`、`.ch-label`、`.ch-annot-text`、`.dg-sub`、`.dg-group-label` 为 `--text-svg`（12px）；`.ch-tick--lg`、`.dg-node text`、`.dg-label` 为 `--text-svg-lg`（14px）；`.gx-node text`、`.hm-label` 为 `--text-2xs`（12px，`.hm-label` 下限不低于它）。
- 格内标签不重叠：`.hm-label`（或手写 SVG 里任何 `[data-hs-cell-label]`）在它的格子里放不下时——文字宽度加左右各 1px 间隙超过格宽，或字号超过格高——`fitText` 把它隐藏（`display: none` 并标记 `data-hs-fit-hidden`），在 `svg` 上用 `data-hs-hidden-labels` 记下隐藏了几个；`svg[data-hs-cell-labels="together"]` 时任意一格放不下则整张图的格内标签一起隐藏；图变宽后重新显示。格子是 `HtmlStyle.chart` 关联的那个色块，否则是包含标签锚点的 `.hm-cell` / `[data-hs-cell]`。数值仍在图的数据表里。
- 因为 `--hs-k` 上限 2.6，viewBox 宽度不要超过最窄渲染宽度的 2.6 倍：例如 390 宽手机上文本通道 347px，viewBox 宽应 ≤ 约 900，否则手机上的标签会小于设计字号。

## 4. 数据图词汇（`.ch-*`、`.hm-*`）

| 类 | 作用 |
|---|---|
| `.ch-grid` | 网格线（`--color-chart-grid`） |
| `.ch-axis` | 坐标轴线与其中文字（`--color-chart-axis` / `--color-chart-label`） |
| `.ch-tick`、`.ch-tick--lg` | 刻度文字，等宽数字 |
| `.ch-title` | 轴标题（muted） |
| `.ch-line`、`.ch-area`、`.ch-band`、`.ch-bar`、`.ch-dot` | 数据标记；颜色取 `--hs-series`（默认 `--color-data-focus`） |
| `.ch-s1` … `.ch-s5`、`.ch-context` | 设置 `--hs-series` 为类别色 1–5 或语境灰 |
| `.ch-dash` | 虚线（区分线型，不只靠颜色） |
| `.ch-label`、`.ch-label--muted` | 直接标注（线端标签、柱顶数值） |
| `.ch-label--inverse`、`.ch-label--halo` | 画在填充标记内部的标签（堆叠柱段内数值）：反色字 / 加 halo，由 `HtmlStyle.chart` 按对比度设置（见下） |
| `.ch-annot`、`.ch-annot-text`、`.ch-marker` | 注释引线、注释文字、标注点 |
| `.ch-rule` | 参考线、阈值线、键盘读数的十字线 |
| `.ch-focus-ring` | 图内焦点环 |
| `[data-hs-series-dim]`（在 `svg` 上）+ `[data-active]`（在标记上） | 突出一个系列，其余 `.ch-line`、`.ch-bar` 降到 0.25 |
| `.hm-cell`、`.hm-1` … `.hm-7` | 热图单元格（顺序色 1–7，1px 纸面色描边） |
| `.hm-label`、`.hm-label--light`、`.hm-label--dark`、`.hm-label--halo` | 热图数字：`--light` 为 `--color-text-strong`，`--dark` 为 `--color-text-inverse`，`--halo` 加一圈 `--color-text-inverse` 描边作底（见下） |

**格内标签的字色**（热图格子、堆叠柱段）：`HtmlStyle.chart` 读出每个格子/柱段的计算填充色，换算成 sRGB 相对亮度，比较它与 `--color-text-strong`、`--color-text-inverse` 的 WCAG 对比度，取较高的一个。内置顺序色阶 `--color-seq-1` … `7` 在浅深两种主题下均 ≥4.5:1，无需 halo；若自定义填充或堆叠柱段使两者都不到 4.5:1，则保持 `--color-text-strong` 并加 3px 的 `--color-text-inverse` halo（`paint-order: stroke`），数字与 halo 的对比为 15.05（浅）/ 11.59（深）。切换 `data-theme` 或系统深浅色时重新选择。各级数值见 [color.md](color.md) §5。手写 SVG 时可直接用这些类。

容器：`.hs-chart` > `.hs-chart__head`（`.hs-chart__title`、`.hs-chart__sub`）+ `.hs-chart__canvas` + 可选 `.hs-chart__readout` + `details.hs-chart__data`（数据表）。图例 `.hs-legend` 用 `.hs-swatch`（`--line`、`--dot`），顺序/发散图例用 `.hs-legend--seq` + `.hs-legend__ramp`（`--div`）+ `.hs-legend__ends`。

两种做法，词汇相同：

1. **构建期静态 SVG**（推荐用于核心证据图）：由随页面交付的脚本生成，直接写进 HTML，无 JS 也完整。flagship 的 `examples/flagship/build.py` 即用 `.ch-*` 类生成。
2. **运行时 `HtmlStyle.chart(host, spec)`**（`hs-data.js`）：支持 `type` 为 `line`、`bar`（并列或 `stacked` 累加）、`scatter`、`heatmap`，系列可加 `area`、`band`（`y0`/`y1`）、`errorbars`（`.ch-err`）、`dots`、`dashed`、`label`、`labels`；`x` / `y` 可设 `domain`、`ticks`、`format`、`label`、`zero`（y）、`type: 'band'`（x；线、点、注释与读数都落在分类带中心）；另有 `rules`、`annotations`、`title`、`describe`、`table`、`readout`。首次绘制直接画终态几何（比较型图表一打开就可读）；返回对象带 `update(spec)`，按稳定键（`系列 id + x` 或 `key`）复用 DOM 节点保持对象恒常，已有的标记用 `HtmlStyle.tween` 从当前位置补间到新位置（`--duration-narrative`，减少动态或没有 `hs-motion.js` 时瞬时），新进入与离开的标记分别淡入、淡出（`--duration-state`，减少动态或无 `hs-motion.js` 时直接增删）。它同时生成 `<title>`/`<desc>`、数据表和键盘读数（见 §11）。

## 5. 示意图（`.dg-*`）

容器 `.hs-diagram`（其中 `svg` 宽 100%、无衬线字体）。

| 类 | 作用 |
|---|---|
| `.dg-node` | 节点（纸面填充、`--color-line-strong` 描边） |
| `.dg-node--accent` | 本图的焦点组件（`--color-accent-quiet` 填充、强调色描边） |
| `.dg-node--muted` | 外部或次要组件（凹陷色） |
| `.dg-node--data` | 数据存储（tint 填充、虚线） |
| `.dg-label`、`.dg-sub` | 节点主标签 14px / 副标签 12px |
| `.dg-edge`、`.dg-edge--accent`、`.dg-edge--dashed` | 连线、关键路径、可选/异步路径 |
| `.dg-edge--flow` | 流动虚线；只在 `data-motion-state="full"` 且背景动态未暂停时动画（L5，见 [动效系统](../motion.md)） |
| `.dg-arrow`、`.dg-arrow--accent` | 箭头（放进 `<marker>` 的路径） |
| `.dg-group`、`.dg-group-label` | 分组框（虚线）与组名 |
| `[data-active]`、`[data-dim]` | 激活节点加粗强调描边；其余降到 0.32 不透明 |

规则：

- **架构图**：一个 `.dg-node--accent`（讲的那个组件），其余普通或 muted；分组用 `.dg-group`，不用底色块；数据存储用 `--data`。
- **流程图**：方向一致（左→右或上→下）；主路径 `.dg-edge--accent`，旁路 `--dashed`；连线水平/垂直走线，标签水平书写，不旋转文字。
- **工作流**：只有真实顺序才编号；分支与回路写出条件文字。
- 每张图最多一种强调；颜色不承担唯一含义，节点必须有文字标签。
- 交互关系图（可拖、可选）用 `data-hs="graph"`（`.gx-*`，§8），不用 `.dg-*` 手写交互。

## 6. 图宽

| 通道 | 写法 | 何时用 |
|---|---|---|
| text | 默认 `figure.hs-figure` | 读者在阅读中顺带看的图 |
| wide | `.hs-figure--wide` 或 `.hs-lane-wide` | 有较多刻度或并排面板的图、代码与输出、宽表 |
| full | `.hs-figure--full`、`.hs-lane-full`、`.hs-band` | 场景、地图、展品；图注改用页边留白（`padding-inline: var(--gutter)`） |
| page | `.hs-lane-page` | 需要占用边栏宽度的结果表或 KPI 带 |
| margin | `.hs-figure--margin` 放进 `.hs-annotated` 或 `.hs-lane-margin` | 小图、迷你图（≥1200px 在边栏，以下内联） |

选“能让最小标签按设计字号显示、且关键差异可分辨”的最窄通道；同一页的图宽档位越少越安静（`docs/research/design-research.md` P4、P6）。多面板图用 `.hs-panels`（自动换行，单格最小 `--hs-panel-min` 14rem）+ `.hs-panel` + `.hs-panel__tag`（(a) (b) (c)）。

## 7. 图注

```html
<figure class="hs-figure hs-figure--wide" id="fig-2">
  <svg …>…</svg>
  <figcaption><span class="hs-label">图 2</span>比较三种温度下的分布：T 越低，最高项越集中。
    <span class="hs-source">数据：compute.py 输出，2026-11-23 运行。</span></figcaption>
</figure>
```

- **第一句说读者该比较什么**，不是复述标题；第二部分写来源、方法或许可（`.hs-source`，13px，单独一行）。
- 编号 `.hs-label`（强调色、600、等宽数字），带 `id` 的 figure 会被命令菜单收录为“图表与公式”。
- `figcaption` 14px、muted、最宽 30em（`--measure-caption`）；wide/full 图的图注与文本通道左缘对齐。
- 夸张、加速、近似、抽样必须写进图注（例如“柱高放大 10 倍”“每 3 个点取 1 个”）。`HtmlStyle.chart` 的数据表在抽样时会自动在表题后加“（每 n 个点取 1 个）”。
- 表格的说明用 `<caption>`（基础样式：表上方、左对齐、muted）。

## 8. 交互与空间图形（`.gx-*`、视口）

- `.hs-viewport`：舞台 `.hs-viewport__stage` + 叠加控件 `.hs-viewport__controls` + 读数 `.hs-viewport__readout` + 键盘提示 `.hs-viewport__hint`；默认夜色（发光板语义），`data-surface="paper"` 改回纸面；高度 `--hs-viewport-h`（默认 26rem）。
- 关系图 `data-hs="graph"`：节点 `.gx-node`（`data-group="1…4"` 取类别色描边），连线 `.gx-edge`；选中 `[data-active]`（实心圆点），非邻居 `[data-dim]`；键盘焦点另画一圈 `--color-focus` 圆环（`.gx-ring`，线宽 `--focus-width`），与选中态可以区分；节点文字带与舞台同色的描边（`paint-order: stroke`）以免被连线穿过。
- 平移缩放画布 `data-hs="panzoom"` 的世界层 `.hs-world` 与卡片 `.hs-world__card`；三维点云 `data-hs="viewer3d"`（canvas，颜色从 `--color-seq-3` … `--color-seq-7` 与 `--color-accent` 读取，换主题时重画）。拖动都有单指针替代（WCAG 2.5.7）：模块在视口的 `.hs-viewport__controls` 里补齐标准按钮——画布为四个方向平移、缩小、放大、适应窗口（`data-pz="left|up|down|right|out|in|fit"`），三维视图为四个方向旋转、缩小、放大、复位视角（`data-v3="…|reset"`）；作者已写的同值按钮保留，没有控件栏时新建一个 `role="group"` 的栏，视口加 `data-controls="none"` 则不生成。操作方式见 [交互系统](../interaction.md)。

## 9. 图片

| Token | 比例 | 用于 |
|---|---|---|
| `--ratio-wide` | 16 / 9 | `.hs-media` 默认 |
| `--ratio-classic` | 3 / 2 | `.hs-media[data-ratio="classic"]` |
| `--ratio-square` | 1 / 1 | `[data-ratio="square"]` |
| `--ratio-portrait` | 4 / 5 | `[data-ratio="portrait"]` |
| `--ratio-cinema` | 21 / 9 | `[data-ratio="cinema"]`；图片封面 `.hs-cover--image` |

- 媒体容器 `.hs-media`：按 `--hs-ratio` 预留高度，`overflow: hidden`，凹陷色底（加载前的占位），子元素 `img`/`video`/`iframe`/`canvas`/`svg` 绝对铺满并 `object-fit: cover`；`data-fit="contain"` 改为完整显示。角标 `.hs-media__badge`，播放按钮 `.hs-media__play` 配合容器 `data-hs="media"`（`hs-media.js`）在点击时把海报原地替换为原生 `<video controls>`。
- 普通图片放 `figure.hs-figure` > `.hs-figure__frame` > `img`（圆角 `--radius-lg`，凹陷色底）。
- 加载：写 `width` 与 `height` 属性预留比例（reset 已设 `img { height: auto; max-width: 100% }`）；首屏以下的图片加 `loading="lazy"` 与 `decoding="async"`；`alt` 写图中与论证相关的信息，纯装饰图 `alt=""`。
- 放大查看：缩略图用 `.hs-thumb`（或任意元素加 `data-hs-lightbox`），外层容器加 `data-hs="lightbox"`；`data-full` 指定大图，`data-caption` 覆盖图注。推荐写成 `<a class="hs-thumb" href="大图路径">`：没有 JS 时链接直接打开大图。要导出或构建成单文件的页面改用 `<button class="hs-thumb" type="button" data-full="大图路径">`：`export.py` 把 `data-full` 内联成 data: URI，而 `href` 作为页面间链接原样保留，单文件里会指向不存在的文件。
- 其他媒体组件：画廊 `.hs-gallery`（首图 `data-feature`）、瀑布 `.hs-masonry`、轮播 `.hs-carousel`（`data-hs="carousel"`）、全幅 `.hs-fullmedia`、图像时间轴 `.hs-vtimeline`、海报 `.hs-poster`、前后对比 `.hs-compare-media`（`data-hs="compare"`）、热点 `.hs-hotspots`（`data-hs="hotspots"`，图上编号按钮 `.hs-hotspot` 与 `.hs-hotspot-list` 说同一件事）。
- 封面：`.hs-cover--image` 的文字放在独立纸面上（`.hs-cover__text` 为 `--color-surface`），从不直接压在图片亮度上。

## 10. 视频与音频

共享层提供海报按需播视频（`.hs-media[data-hs="media"]`，`hs-media.js`）与音频容器（`figure.hs-audio`，`media.css`），两者都基于浏览器原生控件（详见 [media.md](../components/media.md)「视频」「音频」）：

- 视频：直接放 `<video controls preload="metadata" poster="…">` 进 `.hs-media`，或用海报版 `.hs-media[data-hs="media"]`（无 JS 时播放按钮是普通下载/打开链接）；有对白时提供 `<track kind="captions">`（离线 `file://` 下可用内联 `script[type="text/vtt"]`）或 `details` 中的文字稿。
- 不自动播放有运动内容的视频。装饰性静音循环视频必须有可见的暂停按钮，并在 `HtmlStyle.motion.allowed()` 为假时不播放、只显示 poster（`HtmlStyle.motion.onChange` 监听切换）。
- 音频：`figure.hs-audio` 内放原生 `<audio controls preload="metadata">` + `.hs-audio__transcript` 文字稿；不自动播放。
- 外链媒体（`iframe`）违反离线要求，只作可选链接，不作为正文依据。

## 11. 可访问性

1. 信息性 SVG：`role="img"` + `aria-labelledby` 指向 `<title>` 与 `<desc>`（flagship 的写法），或 `aria-label`。`<desc>` 写结论，不写“这是一张图”。装饰性 SVG `aria-hidden="true"`。
2. 每张数据图都有数据等价物：`HtmlStyle.chart` 自动生成 `details.hs-chart__data`（“查看数据表”，`.hs-table--dense`，x 值超过 60 个时抽样并在表题注明，上限可用 `table.maxRows` 改；分类轴按分类顺序排行）。表格外层 `.hs-table-wrap` 为 `tabindex="0"` + `role="region"` + `aria-label`（“数据表：”加表题），可以用键盘横向滚动。关系图自动在视口后生成“以列表查看关系”的邻接列表；构建期静态图要手写 `<table>` 或 `details`。
3. 可操作的图要能用键盘读：`HtmlStyle.chart` 把绘图宿主设为 `tabindex="0"`、`role="group"`，←/→ 逐点（分类轴按分类顺序，数值轴从小到大）、Home/End 到首尾、Esc 隐藏，读数写入 `.hs-chart__readout` 并通过 `HtmlStyle.announce` 播报。
4. 颜色从不单独承担含义：直接标注、线型、形状、句内图例 `.hs-key`（见 [color.md](color.md) §5）。
5. canvas 本身 `aria-hidden`，由舞台元素提供 `role` 与说明（三维视图：`role="img"` + `aria-roledescription` + 点数与操作说明）。
6. 动画图形必须有静态终态；需要连续观看的过程同时提供回放控制（`data-hs="playback"`）或分帧故事板 `.hs-storyboard`。

## 12. 已知缺口

1. `HtmlStyle.chart` 的上、下、左边距会按实际测得的刻度与轴标题自动扩充（页面显式写了 `margin.*` 时按显式值），并自动抽稀重叠刻度；但极端窄屏或超长类别名下仍需控制标签字数或使用 `.hs-chart__canvas--scroll`。
2. 格内数字在窄屏上会被隐藏（§3），读者只能从数据表读到这些值；行列很多时直接用 `heat.labels: false`，不要依赖逐格隐藏。
3. 图标线宽只能以字面值写进 SVG（须与 `--icon-stroke` 保持一致），无法由 CSS token 驱动。
4. `HtmlStyle.fitText` 只处理列出的容器类；放在其他容器里的 SVG 需要加 `data-hs-fit-scope`。
