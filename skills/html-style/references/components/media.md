# 媒体组件 · media

实现位置：`assets/css/components/media.css`；放大查看（lightbox）、轮播、前后对比与热点注释的行为在 `assets/js/hs-media.js`。本文件只写已经实现的类名、属性与行为。

## 什么时候读这份文件

- 做封面（标题与仪器并列、纯字封面、图片封面）。
- 放图片、视频，统一比例，加角标或播放按钮；做图集、主图、瀑布流、横向轮播、满版图、横向图像时间线、大字海报。
- 需要前后对比滑块、图上编号热点（同时给出等价的列表）、点击放大查看。
- 不在这里：图注、编号、出处、多面板科学图见 [editorial.md](editorial.md)；数据图见 [data.md](data.md)；可平移缩放的大画布与三维视图见 [spatial.md](spatial.md)；展览页的通道配置（L9 Exhibit）见 [layout.md](../design/layout.md)（按内容选配置见 [layouts.md](../layouts.md)）。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-media.js" defer></script>
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- 注册名：`lightbox`（作用域：在其后代里查找触发器）、`carousel`、`compare`、`hotspots`、`media`（作用于元素本身）。
- 所有媒体文件放在页面旁边，用相对路径引用；页面必须能从 `file://` 离线打开，所以不要嵌入需要网络的第三方播放器。
- 没有 JS 时：图片照常显示；轮播是可横向滚动的列表；对比图固定在 50% 分界；热点按钮不起作用，但旁边的列表已经给出全部内容；海报版视频的播放按钮仍是普通链接，可直接打开或下载视频文件。
- 作品与照片保持原比例、原色；品牌色只用于外壳（文字、线条、按钮），不给作品染色。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 封面 | `.hs-cover`（`--split` `--type` `--image`）`.hs-cover__text` `.hs-cover__media` | 无 | 用最有代表性的对象开场 |
| 媒体容器 | `.hs-media`（`data-ratio` `data-fit` `--hs-ratio`）`.hs-media__badge` `.hs-media__play` | 播放：`data-hs="media"` | 固定比例、裁切或包含；海报 + 播放 → 原生视频 |
| 图集与主图 | `.hs-gallery`（`--hs-gallery-min`）`figure[data-feature]` `.hs-thumb` | 放大：`data-hs="lightbox"` | 自动列数，第一张可放大成 2×2 |
| 瀑布流 | `.hs-masonry`（`--hs-columns`） | 无 | CSS 多栏 |
| 轮播 | `.hs-carousel` + `data-hs="carousel"` `__track` `__nav` `__status`、`[data-hs-prev]` `[data-hs-next]` | `hs-media.js` | scroll-snap + 按钮，从不自动播放 |
| 满版图 | `figure.hs-fullmedia` + `.hs-lane-full` | 无 | 最高 86vh |
| 图像时间线 | `ol.hs-vtimeline` | 无 | 横向滚动的阶段图 |
| 海报 | `.hs-poster` `__big` `__caption` | 无 | 巨号数字 / 词 + 衬线说明 |
| 前后对比 | `.hs-compare-media` + `data-hs="compare"` `__top` `__divider` `__tag[data-side]` `__layer` | `hs-media.js` | 拖动分界线 |
| 图上热点 | `.hs-hotspots` + `data-hs="hotspots"`、`.hs-hotspot`（`--x` `--y`）、`ol.hs-hotspot-list` | `hs-media.js` | 编号点与列表互相对应 |
| 视频 | `.hs-media > video[controls]`，或海报版 `.hs-media[data-hs="media"]` | 原生；海报版 `hs-media.js` | 本地文件 + 字幕（离线页面内联 WebVTT） |
| 音频 | `figure.hs-audio` `__head` `__title` `__meta` `__transcript` | 无（原生） | 原生播放器 + 文字稿 |
| 放大查看 | 作用域 `data-hs="lightbox"` 内的 `.hs-thumb` / `[data-hs-lightbox]`、`data-full` `data-caption`；生成 `dialog.hs-lightbox` | `hs-media.js` | 键盘、滑动、双指与滚轮缩放 |

---

## 封面

- **用途**：首屏用主题最有代表性的对象开场：标题旁的可操作仪器（split）、标题本身就是图像（type）、一张承担信息的照片（image）。
- **何时用（何时不用）**：随笔、可探索解释、展示页。参考文档、数据报告不需要封面，直接用 [editorial.md](editorial.md) 的 `.hs-doc-head`。不要做“通用 SaaS 大标题 + 三张卡片”。

```html
<section class="hs-cover hs-cover--split hs-container" aria-labelledby="doc-title">
  <div class="hs-cover__text">
    <p class="hs-kicker"><span>可操作的随笔</span></p>
    <h1 class="hs-title hs-title--display" id="doc-title">温度</h1>
    <p class="hs-dek">在指数之前把每个 logit 除以 T，概率的形状就会改变，排序却不会。</p>
  </div>
  <figure class="hs-plate hs-plate--lit hs-cover__media" aria-labelledby="cover-fig">
    <p class="hs-plate__title" id="cover-fig">下一个字的概率</p>
    <p>（可操作的仪器放在这里）</p>
  </figure>
</section>

<section class="hs-cover hs-cover--image hs-container" aria-labelledby="img-title">
  <div class="hs-cover__media"><img src="cover.jpg" alt="描述照片中承担信息的内容"></div>
  <div class="hs-cover__text">
    <h1 class="hs-title" id="img-title">标题</h1>
    <p class="hs-dek">导语。</p>
  </div>
</section>
```

- **类名与属性**：
  - `.hs-cover`（grid，上下留白 `--space-9 / --space-8`，底部对齐）> `.hs-cover__text`（子元素间距 `--space-5`）+ `.hs-cover__media`。封面本身不限宽，放在 `main` 下时加 `.hs-container`（与页头同宽）。
  - `--split`：≥1024px 两列（文字 1fr | 媒体 1.05fr），垂直居中，最小高度 `min(46rem, 82vh)`，并把 `.hs-title--display` 缩到 `clamp(2.75rem, …, 5.25rem)`。
  - `--type`：更大的上下留白，`.hs-title--display` 最大 12em。
  - `--image`：图片 21:9 裁切、`--radius-xl`；文字放在一块白色表面上，向上压住图片底边 `--space-9`。**文字从不直接压在图片的明暗上。**
- **状态**：无。
- **响应式**：1023.98px 以下单列（文字在前、媒体在后）。
- **可访问性与键盘**：封面里只有一个 `h1`；`section` 用 `aria-labelledby` 指向标题。图片封面的 `alt` 描述信息，不写“封面图”。
- **动效级别**：无；如果需要，整页唯一的一处编排动效可以放在封面（motion 层的 `.hs-text-reveal`），内容默认可见。
- **组合建议**：split 封面 + 夜色版面里的 `HS.explorable` 仪器（参考 `examples/flagship/index.html` 的封面）。

## 媒体容器

- **用途**：固定比例的图片、视频、画布框，可加角标与播放按钮。
- **何时用（何时不用）**：需要统一比例（视频、示意动图、同系列截图）时。作品图片要保持原比例时不要强制裁切，直接用 `img` 或 `.hs-figure__frame`。

```html
<div class="hs-media" data-ratio="classic">
  <img src="photo.jpg" alt="描述图片内容" loading="lazy">
  <span class="hs-media__badge">图源：作者拍摄</span>
</div>

<div class="hs-media" data-fit="contain" style="--hs-ratio: 4 / 3">
  <img src="diagram.png" alt="描述示意图">
</div>
```

- **类名与属性**：`.hs-media`（`position: relative`、裁切、`--radius-lg`、井色底，`aspect-ratio: var(--hs-ratio, var(--ratio-wide))`）；直接子元素 `img / video / iframe / canvas / svg` 绝对定位铺满，默认 `object-fit: cover`。`data-ratio="classic|square|portrait|cinema"`（3:2、1:1、4:5、21:9；默认 16:9），或直接设 `--hs-ratio`。`data-fit="contain"` 改为完整显示。`.hs-media__badge`：左下角的半透明标签（来源、时长）。`.hs-media__play`：居中的 4rem 圆形播放按钮（悬停放大到 `--scale-grow`，即 1.06），配合容器 `data-hs="media"` 由 `hs-media.js` 替换为原生 `<video>`（见“视频”）；不加 `data-hs="media"` 时只有外观。
- **状态**：无。
- **响应式**：比例固定，宽度随容器。
- **可访问性与键盘**：`img` 必须有 `alt`；`.hs-media__play` 写成指向视频文件的链接（`a[href]`）并带 `aria-label`，由 `data-hs="media"` 升级为播放按钮（见“视频”）；没有脚本时它就是下载 / 打开视频的链接。
- **动效级别**：L1（播放按钮的悬停缩放；减少动态时 `--scale-grow` 为 1，不再放大）。
- **组合建议**：视频见下文；需要放大时包进 `.hs-thumb`。

## 图集与主图

- **用途**：一组相关图片的网格；第一张可以作为主图放大占 2×2。
- **何时用（何时不用）**：同一主题的多张图片。顺序本身有意义（过程、时间）时用图像时间线或轮播。

```html
<div class="hs-gallery" data-hs="lightbox" style="--hs-gallery-min: 12rem">
  <figure data-feature>
    <button class="hs-thumb" type="button" data-full="large/a.jpg"><img src="small/a.jpg" alt="描述第一张"></button>
    <figcaption>第一张的说明。</figcaption>
  </figure>
  <figure>
    <button class="hs-thumb" type="button" data-full="large/b.jpg"><img src="small/b.jpg" alt="描述第二张"></button>
    <figcaption>第二张的说明。</figcaption>
  </figure>
</div>
```

- **类名与属性**：`.hs-gallery`（`auto-fill` 网格，最小列宽 `--hs-gallery-min`，默认 13rem）> `figure`（grid，`figcaption` 为 `--text-xs`）。第一个 `figure[data-feature]` 在 ≥768px 时跨 2 列 2 行。`.hs-thumb`：可点击的缩略图按钮（`cursor: zoom-in`，悬停时图片放大到 `--scale-hover`，即 1.025）。
- **状态**：无（放大见 lightbox）。
- **响应式**：列数自动；767.98px 以下主图不再跨格。
- **可访问性与键盘**：缩略图用 `button`；`alt` 写在 `img` 上，lightbox 脚本会给没有文字的触发器加 `aria-label="放大查看：……"`。
- **动效级别**：L1（悬停缩放 `--duration-scene`；减少动态时 `--scale-hover` 为 1，不再放大）。
- **组合建议**：图集 + `data-hs="lightbox"`；展示页的展签写在 `figcaption`（标题、年份、媒介、本人角色）。

## 瀑布流

- **用途**：高度不一的图片按列紧密排列。
- **何时用（何时不用）**：浏览型的图片集合，顺序不重要时。CSS 多栏按“先列后行”排序，阅读顺序（DOM 顺序）与视觉上的横向顺序不同，所以有先后关系的内容不要用。

```html
<div class="hs-masonry" style="--hs-columns: 3">
  <figure><img src="a.jpg" alt="……"><figcaption>……</figcaption></figure>
  <figure><img src="b.jpg" alt="……"><figcaption>……</figcaption></figure>
</div>
```

- **类名与属性**：`.hs-masonry`（`columns: var(--hs-columns, 3) 14rem`，列间距 `--space-4`）；子元素 `break-inside: avoid`，下边距 `--space-4`。
- **状态 / 动效**：无。
- **响应式**：列宽不小于 14rem，窄屏自动减少列数。
- **可访问性与键盘**：DOM 顺序即读屏顺序。
- **组合建议**：需要放大时在外层加 `data-hs="lightbox"` 并把图片包进 `.hs-thumb`。

## 轮播

- **用途**：同类媒体的横向浏览，原生滚动吸附 + 上一张 / 下一张按钮 + “3 / 8”状态。
- **何时用（何时不用）**：读者主动浏览的系列图。不自动播放；需要同时比较的图不要放进轮播（并排放）。

```html
<section class="hs-carousel" data-hs="carousel" aria-label="制作过程">
  <div class="hs-carousel__track">
    <figure><img src="step-1.jpg" alt="草图阶段"><figcaption>草图</figcaption></figure>
    <figure><img src="step-2.jpg" alt="上色阶段"><figcaption>上色</figcaption></figure>
    <figure><img src="step-3.jpg" alt="完成稿"><figcaption>完成</figcaption></figure>
  </div>
  <div class="hs-carousel__nav">
    <button class="hs-icon-button" type="button" data-hs-prev aria-label="上一张"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>
    <button class="hs-icon-button" type="button" data-hs-next aria-label="下一张"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button>
    <span class="hs-carousel__status">1 / 3</span>
  </div>
</section>
```

- **类名与属性**：`.hs-carousel` + `data-hs="carousel"` > `.hs-carousel__track`（横向网格，每项宽 `min(80%, 34rem)`，`scroll-snap-type: x mandatory`）+ `.hs-carousel__nav`（`[data-hs-prev]`、`[data-hs-next]` 与靠右的 `.hs-carousel__status`）。
- **状态**：脚本根据滚动位置计算当前项，更新状态文字；到达两端时给对应按钮设 `aria-disabled="true"`。
- **响应式**：每项宽度随容器；触摸设备可直接滑动。
- **可访问性与键盘**：脚本给轨道加 `tabindex="0"`、`role="group"`（作者已写 `role` 时不改）与 `aria-label`（取外层的 `aria-label`，作者已写名称时不改），聚焦后用方向键滚动；每项获得 `aria-roledescription="幻灯片"`；`div` / `span` / `section` 的幻灯片另加 `role="group"`，`figure`、`article`、`li` 保留自己的角色（`role="group"` 不允许写在它们上面）；没有名称的幻灯片得到“1 / 3”这样的位置名，带 `figcaption` 的 `figure` 或已有 `aria-label` 的保留原名称。按钮激活后焦点留在按钮上。
- **动效级别**：L3（平滑滚动：CSS 的 `scroll-behavior: smooth` 只在 `data-motion-state="full"` 时生效，按钮翻页也按 `HtmlStyle.motion.allowed()` 选择平滑或直接跳转；读者在页头选择减少动态同样生效）。
- **组合建议**：轮播 + lightbox：把每项的图片包进 `.hs-thumb`，在轮播外层再加 `data-hs="lightbox"`（`data-hs="carousel lightbox"` 也可以，同一元素可注册多个名字）。

## 满版图

- **用途**：改变阅读节奏的整幅图片或视频，图注两侧留出 `--gutter`。
- **何时用（何时不用）**：图像本身承担主要信息时。装饰性的“氛围图”不要用满版。

```html
<figure class="hs-fullmedia hs-lane-full">
  <img src="landscape.jpg" alt="描述画面中承担信息的内容">
  <figcaption>图注写在这里。<span class="hs-source">图源：……</span></figcaption>
</figure>
```

- **类名与属性**：`.hs-fullmedia`（在 `.hs-article` 里加 `.hs-lane-full` 占满全宽）；其中的 `img / video` 宽 100%，最高 86vh（`object-fit: cover`）；`figcaption` 左右留出 `--gutter`。
- **状态 / 动效**：无。
- **响应式**：高度上限 86vh，避免手机上一屏只有图片。
- **可访问性与键盘**：`alt` 与图注分工：`alt` 描述画面，图注给出处与解释。
- **组合建议**：随笔的章节转折处；同一页不超过两三处。

## 图像时间线

- **用途**：横向排列的阶段图（制作过程、版本演化），每项一张图、一个日期、一句说明。
- **何时用（何时不用）**：阶段少于十个、以图像为主时。以文字为主的事件用 [data.md](data.md) 的纵向 `.hs-timeline`。

```html
<ol class="hs-vtimeline" aria-label="版本演化（可横向滚动）">
  <li><time datetime="2026-09">2026 年 9 月</time><img src="v1.png" alt="第一版界面"><p>第一版</p></li>
  <li><time datetime="2026-10">2026 年 10 月</time><img src="v2.png" alt="第二版界面"><p>第二版</p></li>
</ol>
```

- **类名与属性**：`ol.hs-vtimeline`（横向网格，每项最小 15rem，`scroll-snap-type: x proximity`）> `li`（上方 1.5px 强调色线与圆点）> `time`（强调色等宽数字）+ 图 + 文字。
- **状态 / 动效**：无。
- **响应式**：横向滚动；窄屏每屏约一项。
- **可访问性与键盘**：横向溢出时由核心脚本 `html-style.js` 自动加 `tabindex="0"` 使其可键盘滚动，未溢出时不增加多余 Tab 停留点；建议给 `ol` 写说明用途的 `aria-label`。
- **组合建议**：项目复盘、作品集的过程说明。

## 海报

- **用途**：一个巨号的数字或词，加一段衬线说明，作为一节的视觉锚点。
- **何时用（何时不用）**：全页唯一的大胆之处。不要把普通指标做成海报；数字必须有出处与条件。

```html
<div class="hs-poster">
  <p class="hs-poster__big">1/T</p>
  <p class="hs-poster__caption">在指数之前做的一个除法，改变了整个分布的形状。</p>
</div>
```

- **类名与属性**：`.hs-poster`（白色表面、`--radius-2xl`、最小高 28rem，内容上下分开）> `.hs-poster__big`（`--text-mega`、细字重、强调色、等宽数字）+ `.hs-poster__caption`（衬线 `--text-lg`，最宽 24em）。
- **状态 / 动效**：无。
- **响应式**：字号由 `--text-mega` 的 clamp 控制（80–224px）。
- **可访问性与键盘**：巨号文字也是真实文字，读屏会读出；不要用它放装饰性符号。
- **组合建议**：展示页（L9）的一格，或随笔的章节开场。

## 前后对比

- **用途**：同一画面的两个版本（处理前 / 后、校准前 / 后），拖动分界线比较。
- **何时用（何时不用）**：两张图严格对齐、比例相同时。需要精确比较差异时并排放置，或给出差值图。

```html
<figure>
  <div class="hs-compare-media" data-hs="compare" data-label-a="校准前" data-label-b="校准后">
    <img src="after.png" alt="校准后的可靠性图">
    <div class="hs-compare-media__top"><img src="before.png" alt="校准前的可靠性图"></div>
    <div class="hs-compare-media__divider" aria-hidden="true"></div>
    <span class="hs-compare-media__tag" data-side="a">校准前</span>
    <span class="hs-compare-media__tag" data-side="b">校准后</span>
    <input type="range" min="0" max="100" value="50" aria-label="对比分界：左侧为校准前，右侧为校准后">
  </div>
  <figcaption>左右拖动或用方向键移动分界线。</figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-compare-media` + `data-hs="compare"`（**写在同一个元素上**：该元素自己声明了 `--hs-split: 50%`，写在外层包裹元素上时脚本设置的值会被它覆盖）。
  - 第一个子元素是底图（右侧显示的版本 B，决定整体高度）；`.hs-compare-media__top` 里是顶图（左侧显示的版本 A），按 `--hs-split` 从右侧裁掉。两张图必须同比例。非图片内容可用 `.hs-compare-media__layer`。
  - `.hs-compare-media__divider`：分界线与圆形把手（装饰，`aria-hidden`）；`.hs-compare-media__tag[data-side="a|b"]`：左上 / 右上的标签。
  - `input[type="range"]`：透明地覆盖整个区域，负责指针与键盘。
  - `data-label-a` / `data-label-b`：用于 `aria-valuetext`（“校准前 50%，校准后 50%”）。
- **状态**：分界位置在 `--hs-split`。
- **响应式**：随宽度缩放；`touch-action: pan-y`，纵向滑动仍可滚动页面。
- **可访问性与键盘**：原生滑杆：←/→、Home/End、PageUp/PageDown；获得焦点时把手显示焦点环。两张图各有 `alt`；图注说明比较的是什么。
- **动效级别**：L0（跟随输入）。
- **组合建议**：并排的静态对比放在打印版或无 JS 时更清楚：可另外提供 `.hs-panels` 版本并加 `.hs-only-print`。

## 图上热点（图像注释）

- **用途**：在图上放编号点，点击后高亮下方列表中的对应说明；列表本身就是完整的等价内容。
- **何时用（何时不用）**：解释一张复杂图片的各个部分。说明超过一句话时，列表比浮层更好读，所以说明永远写在列表里，不写在浮层里。

```html
<figure>
  <div class="hs-hotspots" data-hs="hotspots" id="anatomy">
    <img src="figure.png" alt="模型结构图">
    <button class="hs-hotspot" type="button" style="--x: 30%; --y: 42%" aria-label="1：编码器">1</button>
    <button class="hs-hotspot" type="button" style="--x: 72%; --y: 60%" aria-label="2：解码器">2</button>
  </div>
  <ol class="hs-hotspot-list">
    <li>编码器：把输入压缩成向量。</li>
    <li>解码器：从向量生成输出。</li>
  </ol>
  <figcaption>点击编号或指向列表项查看对应部分。</figcaption>
</figure>
```

- **类名与属性**：`.hs-hotspots`（`position: relative`）+ `data-hs="hotspots"`；`.hs-hotspot`（1.9rem 强调色圆点，位置由 `--x`、`--y` 百分比给出——这两个变量是 `--hs-*` 命名约定的例外）；`ol.hs-hotspot-list`（编号圆标，CSS 计数），在同一个 `figure` 里按顺序与热点一一对应。
- **状态**：点击热点：该点 `aria-expanded="true"` + `data-active`（放大到 `--scale-pop`，即 1.12），对应列表项 `data-active`（强文字），并播报“1：……”；再次点击取消。指针移到列表项上时临时高亮对应热点，移开后回到读者点选的那一个（没有点选时全部取消）。脚本给列表项补 id（`<容器 id>-note-1`）并设置热点的 `aria-controls`。
- **响应式**：位置是百分比，随图缩放；热点 1.9rem 满足最小目标尺寸。
- **可访问性与键盘**：热点是原生按钮；`aria-label` 写编号与名称。列表在任何情况下都可见。
- **动效级别**：L1（缩放 `--duration-state` + spring；减少动态时 `--scale-pop` 为 1，只剩颜色变化）。
- **组合建议**：地图式的图（见 [data.md](data.md) 地理可视化的组合方式）；论文原图局部讲解。

## 视频

- **用途**：本地视频，带控制条、海报帧与字幕。两种写法：直接放原生 `video`；或先显示一张海报和播放按钮，读者点击后才换成视频（`data-hs="media"`，页面加载时不解码视频，海报可以是视频里的一帧）。
- **何时用（何时不用）**：过程本身需要连续画面时。装饰性的自动循环视频不用；确实需要时必须静音、可暂停，并在减少动态时不播放（页面脚本检查 `HtmlStyle.motion.allowed()`）。

海报版（动效实验台“录屏：同一台仪器以 2× 速度播放一遍”就是它，视频由同目录的 `record.mjs` 录制）：

```html
<div class="hs-media" data-hs="media">
  <img src="media/clip.webp" width="960" height="540" alt="视频的一帧：……" loading="lazy">
  <a class="hs-media__play" href="media/clip.webm" data-type="video/webm"
     data-captions="media/clip.vtt" data-captions-inline="clip-vtt"
     data-label="……的录屏" aria-label="播放录屏：……（8 秒，无声）">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z"/></svg>
  </a>
  <span class="hs-media__badge">8 秒 · 无声 · 字幕</span>
</div>
<script type="text/vtt" id="clip-vtt">
WEBVTT

1
00:00:00.000 --> 00:00:01.200
第一句字幕
</script>
```

- **海报版的行为**（`hs-media.js`）：点击或 Enter / Space 时，把海报与按钮换成同一文件的 `<video controls playsinline>`（海报图作为 `poster`，加上默认开启的字幕轨），立即播放（读者主动开始，减少动态不影响），焦点移到视频，播报“开始播放：名称”。属性：`data-src`（缺省用 `href`）、`data-type`、`data-captions`（`.vtt` 路径）、`data-captions-inline`（页内 `script[type="text/vtt"]` 的 id）、`data-captions-lang`（默认 `zh-Hans`）、`data-captions-label`（默认“中文字幕”）、`data-label`（视频名称，缺省取海报的 `alt`）。容器播放后带 `data-state="video"`，角标隐藏；浏览器无法播放该文件时为 `data-state="error"`，并出现一条带“打开视频文件”链接的说明。
- **字幕与 file://**：Chromium 不允许 `file://` 页面用 `track src` 读取另一个本地文件（每个文件都是独立的来源），所以离线页面要把同一份 WebVTT 内联在 `script[type="text/vtt"]` 里，由脚本转成 `blob:` 地址；`data-captions` 的路径只在 http(s) 下使用。可在页面的构建脚本中直接把 `.vtt` 原样复制到内联标签，避免两份字幕分叉。

```html
<figure>
  <div class="hs-media">
    <video controls preload="metadata" poster="clip-poster.jpg">
      <source src="clip.mp4" type="video/mp4">
      <track kind="captions" src="clip.zh.vtt" srclang="zh" label="中文字幕" default>
    </video>
    <span class="hs-media__badge">0:42</span>
  </div>
  <figcaption>视频说明。<a href="clip.mp4">下载视频文件</a></figcaption>
</figure>
```

- **类名与属性**：放在 `.hs-media` 里获得固定比例（默认 16:9，画面比例不同就用对应的 `data-ratio`，或 `data-fit="contain"` 避免裁切）。控制条是浏览器原生的。
- **状态**：原生播放状态。
- **响应式**：随容器缩放。
- **可访问性与键盘**：原生控件可键盘操作；有对白时提供字幕（`track`）；图注里给下载链接作为备用。
- **动效级别**：由读者启动。
- **组合建议**：第三方嵌入（iframe 播放器）需要网络，不适合离线页面；改为本地文件或链接。打印时播放按钮不出现，海报照常印出。

## 音频

- **用途**：本地音频（访谈、读音、实验录音）加文字稿。
- **何时用（何时不用）**：声音本身是内容时。只有文字价值的录音直接给文字稿。

```html
<figure class="hs-audio">
  <figcaption class="hs-audio__head"><span class="hs-audio__title">访谈片段：……</span><span class="hs-audio__meta">2:14 · 本地文件</span></figcaption>
  <audio controls preload="metadata" src="media/interview.ogg"></audio>
  <details class="hs-audio__transcript"><summary>文字稿</summary><p>……</p></details>
</figure>
```

- **类名与属性**：`figure.hs-audio`（纸面底、细线框、`--radius-lg`）> `.hs-audio__head`（`__title` + 等宽数字的 `__meta`）+ 原生 `audio`（满宽）+ `details.hs-audio__transcript`。
- **状态**：原生播放状态。
- **可访问性与键盘**：原生控件；文字稿是等价物，必须提供。打印时播放器不出现，标题与文字稿（`details` 打印时展开）照常印出。
- **动效级别**：由读者启动。

## 放大查看（lightbox）

- **用途**：在全屏对话框中查看大图，支持同组前后切换、缩放、平移、滑动。
- **何时用（何时不用）**：细节在页面尺寸下看不清的图片或 SVG。页面上已经足够清楚的图不需要。

```html
<div class="hs-panels" data-hs="lightbox">
  <figure class="hs-panel">
    <button class="hs-thumb" type="button" data-caption="T = 0.5 时的分布"><svg viewBox="0 0 220 160" role="img" aria-label="T = 0.5 时的分布（示例）"><rect class="ch-bar" x="20" y="30" width="40" height="110"/></svg></button>
    <figcaption class="hs-panel__tag">T = 0.5</figcaption>
  </figure>
  <figure class="hs-panel">
    <a class="hs-thumb" href="large/photo.jpg" data-full="large/photo.jpg"><img src="small/photo.jpg" alt="照片内容"></a>
    <figcaption class="hs-panel__tag">照片</figcaption>
  </figure>
</div>
```

- **类名与属性**：
  - 作用域：任意祖先元素上的 `data-hs="lightbox"`；作用域里所有 `.hs-thumb` 和 `[data-hs-lightbox]` 组成同一组，可以前后切换。**没有这个作用域时点击不会有任何反应**（`examples/flagship/index.html` 的小面板图把它写在外层 `figure` 上）。
  - 触发器上的 `data-full`：大图地址（否则用其中 `img` 的当前地址；没有 `img` 时复制其中的 `svg`）；`data-caption`：说明文字（否则取所在 `figure` 的 `figcaption`）。
  - 生成的对话框：`dialog.hs-lightbox`（`color-scheme: dark`，全屏）> `.hs-lightbox__bar`（`.hs-lightbox__count` + 缩小、放大、`.hs-lightbox__close`）+ `.hs-lightbox__stage` + `.hs-lightbox__caption` + `.hs-lightbox__prev` / `__next`（单张时隐藏）。
- **状态**：打开时焦点移到关闭按钮；关闭后回到触发器。缩放范围 1–5 倍。
- **关闭**：关闭按钮、Esc，或在图片以外的空白处（舞台空白或遮罩）**单击**。按下与松开都在图片以外、指针移动不超过 6px 才算单击（`HtmlStyle.lightDismiss`）：平移放大后的图片、滑动切换、在图片上按下后拖到空白处松开，都不会关闭；单击图片本身也不会关闭。
- **响应式**：全屏；左右滑动（超过 60px）切换，双指缩放，放大后拖动平移，双击在 1 倍与 2 倍之间切换，滚轮缩放。
- **可访问性与键盘**：←/→ 切换（循环），`+` / `=` 放大，`-` 缩小，`0` 复位，Esc 关闭；Tab 在对话框内循环。不是 `button` / `a` 的触发器会被加上 `role="button"`、`tabindex="0"` 并响应 Enter / Space；所有触发器获得 `aria-haspopup="dialog"`。
- **动效级别**：L3。支持 View Transitions 且允许动效时，缩略图与大图之间做共享元素过渡；否则淡入（`--duration-state`，只有透明度，减少动态时也保留）。
- **组合建议**：多面板图、图集、轮播都可以加同一个作用域。打印时 `.hs-thumb` 不会被隐藏（其他按钮会），所以缩略图仍然出现在纸面上；打印时灯箱本身不出现，即使它正开着（见 [layout.md](../design/layout.md)「打印」）。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 页面内放大镜 / 原位缩放 | 未实现 | 用 lightbox；或把大图放进 [spatial.md](spatial.md) 的平移缩放视窗（`.hs-world > img`） |
| 自动轮播 / 幻灯片自动播放 | 有意不实现 | 读者主动切换的轮播；需要演示时用回放控制器（[spatial.md](spatial.md) 的模拟视图），默认暂停 |
| 展签（作品标签：标题、年份、媒介、尺寸、角色） | 无专属类 | `figcaption` 里放 `dl.hs-meta`（[editorial.md](editorial.md)）或 [layout.md](../design/layout.md) 的 `.hs-spec` |
| 响应式图片的美术指导 | 由原生能力提供 | `<picture>` + `srcset`；`img` 写 `loading="lazy"` |
| 360° / 全景图、视频的章节标记 | 未实现 | 不在本系统范围内 |

## 实现现状与注意事项

- `.hs-annot`（[data.md](data.md)）与热点都依赖 `position: relative` 的容器；`.hs-media`、`.hs-hotspots`、`.hs-figure__frame` 已经满足。
- lightbox 的对话框在首次打开时才创建，整页只有一个。
- 海报版视频（`data-hs="media"`）每个容器只换一次：播放后不会变回海报；需要“重新看海报”时刷新页面。
- 放进 lightbox 的 SVG 是触发器里那张图的副本：脚本去掉根元素的 `id`、内部所有 `id`（`aria-labelledby`、`url(#…)` 这类引用于是指向仍在页面里的原图，不再出现重复 id），以及缩略图上的 `--hs-k` 与 `data-hs-fit`，再按放大后的尺寸重新计算文字比例（舞台带 `data-hs-fit-scope data-hs-fit-min="0.1"`，所以小 viewBox 的图放大数倍后文字仍是设计字号；实测 flagship 第一张小图（viewBox 220 宽、放大到 1408px）的标签为 12px）；窗口尺寸变化时跟着重算。
- 舞台里的 SVG 按 `preserveAspectRatio` 在舞台内等比缩放（`.hs-lightbox__stage` 为 `minmax(0, 1fr)` 的单格网格，`> svg` 宽高都是 100%）：高宽比接近 1 的图在宽屏上完整可见（实测 flagship 第一张小图在 1440×900 下为 1408×779，舞台 1440×779），文字比例按等比缩放后的尺寸计算。
