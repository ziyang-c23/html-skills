# 空间与实验视图组件 · spatial

实现位置：`assets/css/components/spatial.css`；平移缩放、三维点云查看器、关系图探索器与可排序列表的行为在 `assets/js/hs-spatial.js`；回放控制器与倾斜响应在 `assets/js/hs-motion.js`。本文件只写已经实现的类名、属性与行为，并明确列出**没有**实现的能力（例如模型加载器、地图）。

## 什么时候读这份文件

- 需要一个“视窗”：舞台上叠加控制按钮、读数、键盘提示与图例，并有静态替代。
- 需要旋转查看三维点云或线框、平移缩放的大画布（研究笔记墙、大图）、可点选的关系网络、带播放 / 单步 / 拖动时间轴的模拟。
- 需要克制的空间效果：CSS 三维场景、跟随指针的轻微倾斜。
- 需要地图或模型浏览器：先读文末“未实现 / 组合方式”，这里说明怎样用现有部件组合。
- 不在这里：静态示意图的 `.dg-*` 图元见 [technical.md](technical.md)；数据图与 `HS.explorable` 见 [data.md](data.md)；放大查看图片见 [media.md](media.md)。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-motion.js" defer></script>   <!-- playback、tilt；可选的 FLIP -->
<script src="html-style:assets/js/hs-spatial.js" defer></script>  <!-- panzoom、viewer3d、graph、reorder -->
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- 注册名：`panzoom`、`viewer3d`、`graph`（写在 `.hs-viewport` 上；`reorder` 也在 `hs-spatial.js` 中，见 [feedback.md](feedback.md)）；`playback`、`tilt`（`hs-motion.js`）。JS API：`HS.viewer3d(el, opts)`。
- 系统规则：视窗默认是**夜色表面**（`color-scheme: dark`），表示“可以操作的仪器”；静态或偏文档性质的视窗加 `data-surface="paper"`。
- 每个视窗都需要静态替代：打印时 `.hs-viewport__controls`、`.hs-viewport__hint` 与舞台里的 `canvas` 都被隐藏；没有 JS 时 canvas 是空的。用图注说明要点，并提供一张静态图（`<noscript>` 或 `.hs-only-print`）或等价的列表 / 表格。
- 所有持续运动（自动旋转、模拟播放）都由读者启动，可暂停，离开视口或切换标签页时自动暂停，减少动态时不启动自动旋转。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 视窗语法 | `.hs-viewport`（`data-surface="paper"`、`--hs-viewport-h`、`data-controls="none"`）`__stage`（`[data-static]`）`__controls` `__sep` `__readout` `__hint`、`.hs-map-legend` | 无 | 舞台 + 叠加的控件、读数、提示、图例；480px 以下叠加层移到舞台下方 |
| 三维查看器 | `.hs-viewport[data-hs="viewer3d"]`、`data-generator` `data-count` `data-yaw` `data-pitch` `data-label`、`[data-v3="left\|up\|down\|right\|out\|in\|reset\|spin"]` `[data-v3-readout]`；`HS.viewer3d()` | `hs-spatial.js` | canvas 点云 / 线框，拖动、方向键或按钮旋转；按钮自动生成 |
| 模型浏览 / 点云 | 同上，`opts.points` / `opts.edges` | `hs-spatial.js` | 只有点云与线框；**没有** glTF / OBJ 加载器 |
| 画布 | `.hs-viewport__stage > canvas` + 页面脚本 | `HS.color`、`HS.motion` | 自绘内容的约定 |
| 空间示意 | `.hs-diagram`（`.dg-*`）放进视窗或 `.hs-scene3d` | 可选 | 静态结构的空间化 |
| 无限画布 | `.hs-viewport.hs-infinite[data-hs="panzoom"]`、`.hs-world` `.hs-world__card`、`[data-pz="left\|up\|down\|right\|out\|in\|fit"]` `[data-pz-readout]` `[data-pz-ignore]`、`data-min` `data-max` | `hs-spatial.js` | 拖动、方向键或按钮平移，双指、⌘ / Ctrl + 滚轮或按钮缩放；按钮自动生成 |
| 关系图探索器 | `.hs-viewport[data-hs="graph"]` + `script[type="application/json"][data-graph]`、`[data-graph-detail]` `data-detail` `data-empty`；生成 `.gx-node` `.gx-edge`、`text[data-hidden]`、`svg[data-hidden-labels]` | `hs-spatial.js` | 按舞台尺寸做确定性布局；看得见的标签互不重叠，放不下的隐藏、指向或选中时出现；键盘沿边移动 |
| 模拟视图 | `.hs-sim` + `.hs-transport[data-hs="playback"]`、`[data-hs-play]` `[data-hs-step]` `[data-hs-reset]` `[data-hs-scrub]` `[data-hs-speed]` `[data-hs-frame-label]` `.hs-transport__time` | `hs-motion.js` | 播放 / 暂停 / 单步 / 拖动 / 变速，`hs:frame` 事件 |
| 交互地图 | **未实现** | — | 组合：投影后的 SVG + 平移缩放 + 图例 + 热点 + 表格 |
| 交互场景 | `.hs-scene3d` `.hs-scene3d__object`（`--hs-rx`）、`.hs-tilt[data-hs="tilt"]`（`data-max`） | 倾斜：`hs-motion.js` | CSS 三维与轻微倾斜 |

---

## 视窗语法

- **用途**：所有空间与实验视图共用的框架：一个舞台（canvas 或 SVG），左下角的控件条，右上角的读数，左上角的键盘提示，右下角的图例。
- **何时用（何时不用）**：读者要直接操作的视图。只读的图放在 `.hs-figure` 或 `.hs-plate`，不要套视窗。

```html
<figure>
  <div class="hs-viewport" style="--hs-viewport-h: 24rem">
    <div class="hs-viewport__stage" tabindex="0" role="img" aria-label="视图的文字说明">
      <svg viewBox="0 0 400 240" aria-hidden="true"><circle class="ch-dot ch-s1" cx="200" cy="120" r="40"/></svg>
    </div>
    <div class="hs-viewport__controls" role="group" aria-label="视图控制">
      <button class="hs-icon-button" type="button" aria-label="复位"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M4 12a8 8 0 1 0 2.3-5.6M4 4v4h4"/></svg></button>
    </div>
    <p class="hs-viewport__readout">读数 <b>0</b></p>
    <p class="hs-viewport__hint"><kbd>←</kbd> <kbd>→</kbd> 调整，<kbd>0</kbd> 复位</p>
    <div class="hs-map-legend">图例</div>
  </div>
  <figcaption>图注写清这个视图显示什么、怎样操作、静态替代在哪里。</figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-viewport`：网格单格叠放，`--radius-xl`，最小高度 `--hs-viewport-h`（默认 26rem），夜色表面（顶部强调色光晕）。`data-surface="paper"`：恢复页面的配色方案与白色表面。`data-controls="none"`：不要 `hs-spatial.js` 自动生成的控件（见下一条）。
  - `.hs-viewport__stage`：铺满的舞台，其中的 `canvas` / `svg` 绝对定位填满；`touch-action: none`、抓手光标；`[data-static]` 恢复默认光标与触摸滚动（不可拖动的视图用它）。
  - `.hs-viewport__controls`：左下角的半透明工具条，里面的 `.hs-icon-button` 为 2.25rem，粗指针（触屏，`pointer: coarse`）时为 `--target-comfort`（44px）；一行时是胶囊，换行时是圆角块。平移缩放与三维查看器的视窗缺少标准按钮时，脚本补齐它们（见各节“控件”）：放进视窗已有的 `.hs-viewport__controls`（同组的按钮排在一起，新的一组前加 `.hs-viewport__sep` 竖线），没有时创建一个 `role="group"` 的工具条。
  - `.hs-viewport__sep`：工具条里的分组竖线（`aria-hidden`）。
  - `.hs-viewport__readout`：右上角的读数（等宽数字，`b` 为强文字），不响应指针。
  - `.hs-viewport__hint`：左上角的键盘提示（`kbd` 透明底，字号为提示的 0.85 倍），不响应指针。读数与提示同时存在时，各占舞台宽度的一半以内，长了就换行，互不重叠。
  - `.hs-map-legend`：右下角的图例面板（名字里有 map，但任何视窗都可以用）。
- **状态**：由各自的脚本写入（见下文）。
- **响应式**：宽度随容器。**480px 以下**，控件、读数、提示与图例离开舞台，依次排在舞台下方（视窗随之变高，舞台保持 `--hs-viewport-h`），所以窄屏上没有任何叠加层盖住画面，彼此也不重叠；工具条换行时分组竖线隐藏。480px 及以上它们叠在舞台四角，“适应窗口”、三维取景与关系图布局都避开它们（见各节）。
- **可访问性与键盘**：舞台可聚焦（`tabindex="0"`）并有说明操作方式的名称；控件是原生按钮并有中文 `aria-label`，Tab 顺序在舞台之后；读数是可见文字。不要把控件条标成 `role="toolbar"`，除非你实现了工具栏的方向键导航。
- **动效级别**：L0（直接操纵）。
- **组合建议**：视窗 + 图注 + 等价的静态内容（表、列表或静态图）。

## 三维查看器（`HS.viewer3d`）

- **用途**：用 2D canvas 绘制可旋转的三维点云或线框（透视投影、按高度着色、按深度调整透明度）。
- **何时用（何时不用）**：三维结构本身是要理解的内容（吸引子、流形、分子骨架的示意）。二维投影就足够时画静态图。

```html
<figure>
  <div class="hs-viewport" data-hs="viewer3d" data-generator="lorenz" data-count="2400" data-label="洛伦兹吸引子的点云" style="--hs-viewport-h: 28rem">
    <div class="hs-viewport__stage"><canvas></canvas></div>
    <!-- 可选：只写标准按钮以外的按钮；旋转、缩放、复位由脚本补进这一组。都不需要时整组不写。 -->
    <div class="hs-viewport__controls" role="group" aria-label="视图控制">
      <button class="hs-icon-button" type="button" data-v3="spin" aria-pressed="false" aria-label="自动旋转"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M20 12a8 8 0 1 1-3-6.2M20 4v4h-4"/></svg></button>
    </div>
    <p class="hs-viewport__readout" data-v3-readout></p>
    <p class="hs-viewport__hint">拖动或方向键旋转，加减号缩放，0 复位</p>
  </div>
  <figcaption>点按时间顺序在 RK4 积分轨迹上均匀取样，坐标缩放到单位盒，仅用于显示。</figcaption>
</figure>
```

- **类名与属性**：
  - 声明式：`.hs-viewport[data-hs="viewer3d"]`。`data-generator`：`sphere`（默认，斐波那契球面）、`torus`、`helix`、`lorenz`（σ = 10、ρ = 28、β = 8/3，RK4 步长 0.005，丢弃前 1000 步后从 12000 步中均匀取样）、`icosahedron`（12 个顶点，自动连出棱线）。`data-count`：点数（默认 2400）。`data-yaw` / `data-pitch`：初始角度，也是复位角度（弧度，默认 −0.6 / 0.35；写 `0` 就是 0，不会被当成未设置）。`data-label`：用于舞台的无障碍名称。
  - 控件：`[data-v3="left|up|down|right"]`（偏航 / 俯仰各约 5°，与方向键走同一段代码）、`[data-v3="out|in"]`（缩放 ÷ / × 1.2）、`[data-v3="reset"]`（复位）、`[data-v3="spin"]`（自动旋转，可选，脚本不生成）。视窗里缺少的标准按钮（向左转、向上转、向下转、向右转、缩小、放大、复位视角）由脚本补齐；`data-controls="none"` 时不补。按钮的点击委托在视窗上处理，所以初始化之后再加进视窗的 `[data-v3]` 按钮同样有效（嵌套在里面的另一个三维查看器的按钮归它自己）。读数：`[data-v3-readout]`（“偏航 x°，俯仰 y°，缩放 z%”），每次重画时查找，后加的读数也会更新。舞台里没有 `canvas` 时脚本会自己创建。
  - 脚本 API：`HS.viewer3d(元素或选择器, { generator, count, points, edges })` 返回 `{ draw, view, setSpin, recolor }`（也挂在视窗的 `_hsViewer3d` 上）；`recolor()` 重新取色并重画，用于观察不到的颜色变化（例如页面脚本用内联 `style` 改了颜色 token）；`points` 为 `[[x, y, z], …]`（建议缩放到约 [−1, 1]），`edges` 为点索引对 `[[i, j], …]`。用 API 时同样补齐按钮；**不要**同时写 `data-hs="viewer3d"`，否则会初始化两次。
- **状态**：`view.yaw / pitch / zoom`；自动旋转按钮 `aria-pressed`。取景：缩放 100% 时点云的尺度是舞台短边的 0.36 倍，画在舞台中央；叠在舞台上的控件、读数、提示会挡住点云时（投影后的点约在 1.15 倍尺度之内），取景缩小，或移到叠加层让出的区域中央，取两者中较大的；舞台尺寸变化、字体加载后重新取景。颜色在视窗的配色方案里解析（`HS.color`）。以下任何一项改变时重新取色：系统深浅色（`prefers-color-scheme`）、动效设置，以及视窗自身或任何一个祖先元素（直到 `<html>`）上的 `data-theme`、`class`、`data-surface`，例如页面切换某一节的主题，或给外层加上、去掉 `.hs-plate--lit`。每个查看器用一个 MutationObserver，只观察这条祖先链上的这三个属性（视窗被移到别处时重新挂接），颜色确实变了才重画；所以 `data-surface="paper"` 的视窗在系统或外层切换深浅色后不必刷新。
- **响应式**：canvas 按舞台尺寸与设备像素比（最多 2 倍）重设。480px 以下控件与读数在舞台下方，点云用满整个舞台。
- **可访问性与键盘**：脚本给舞台加 `tabindex="0"`、`role="img"`、`aria-roledescription="可旋转的三维视图"` 与包含点数和操作方式的 `aria-label`；canvas `aria-hidden`。←/→ 偏航，↑/↓ 俯仰（Shift 加大步长），`+` / `=` 放大，`-` 缩小，`0` / Home 复位；屏幕上的按钮与按键效果相同，焦点留在按钮上。拖动旋转：一次拖动只跟随按下的那个指针，指针抬起、`pointercancel`（例如系统接管了触摸）或失去指针捕获时结束，之后移动其他指针不会继续旋转；⌘ / Ctrl + 滚轮缩放（普通滚轮仍滚动页面）。按键或按钮操作停下 0.5 秒后播报读数；任何按键或按钮操作都会停止自动旋转。
- **动效级别**：L0（拖动、按键与按钮）；自动旋转是读者启动的循环（L5 性质）：减少动态或全局“暂停背景动态”时不能开启，正在转时切换到这两种设置立即停止、之后不自动恢复；拖动、按键、按钮、标签页隐藏时停止，离开视口时暂停。
- **组合建议**：图注写清点是怎样生成的（解析生成、模拟还是测量）；打印与无 JS 时提供一张预渲染的静态图。

## 模型浏览与点云：现有能力的边界

- **已实现**：任意点数组的点云（`opts.points`），可选的线框（`opts.edges`）；透视投影；拖动 / 键盘旋转与缩放；按 y 坐标的顺序色阶（`--color-seq-3…7`）；深度透明度。
- **没有实现**：glTF / OBJ / PLY / STL 等模型文件的加载；面片、法线、光照、材质与纹理；点或面的拾取与选择；锚定在三维点上的注释；WebGL 加速（数万个点以上会明显变慢，因为每帧都在 2D canvas 上排序和绘制）。
- **组合方式**：在构建时把模型或扫描数据转换成点数组（抽样到几千个点），写进页面里的 JSON，再交给 `HS.viewer3d`：

```html
<div class="hs-viewport" id="scan" data-label="扫描点云（示例数据）">
  <div class="hs-viewport__stage"></div>
  <p class="hs-viewport__readout" data-v3-readout></p>
</div>
<script type="application/json" id="scan-points">[[0, 0, 0], [0.5, 0.2, -0.1], [-0.4, 0.6, 0.3]]</script>
<script>
document.addEventListener('hs:ready', function () {
  var pts = JSON.parse(document.getElementById('scan-points').textContent);
  HtmlStyle.viewer3d('#scan', { points: pts });
});
</script>
```

- 注释不能跟随旋转，所以把要点写在图注或旁边的列表里（不要假装注释贴在模型上）。

## 画布（自绘 canvas）

- **用途**：页面自己绘制的粒子、场、模拟画面。
- **何时用（何时不用）**：SVG 元素过多（上千个）或需要逐帧绘制时。少量图形用 SVG（可被选中、可打印、有语义）。
- **约定**（没有专属组件，下面是共享层提供的接口）：
  - 结构：`.hs-viewport > .hs-viewport__stage > canvas[aria-hidden="true"]`，舞台或图注提供文字说明，旁边提供数据表或静态图。
  - 颜色：`HtmlStyle.color('--color-data-1', 视窗元素)` 在该元素的配色方案下把 token 解析成具体颜色（夜色视窗里得到深色值）。主题变化时重画：监听 `matchMedia('(prefers-color-scheme: dark)')`，并用 MutationObserver 观察画布所在元素及其每个祖先的 `data-theme` 与 `class`（局部的主题切换、点亮的版面都会改变配色方案；三维查看器就是这样做的）。
  - 运动：循环只在 `HtmlStyle.motion.allowed()` 为真时运行；用 `HtmlStyle.motion.onChange(fn)` 在设置改变时停止；离开视口（IntersectionObserver）与 `document.hidden` 时暂停；提供暂停按钮。
  - 尺寸：按舞台尺寸 × `devicePixelRatio`（建议最多 2）设置 canvas 的像素尺寸，用 ResizeObserver 重设。
- **打印**：`.hs-viewport__stage > canvas` 在打印时隐藏，所以要给出 `.hs-only-print` 的静态图。

## 空间示意

- **用途**：把静态结构放进有空间感的视图：分层架构、可平移的大流程图。
- **写法**：没有专属类。小图直接用 [technical.md](technical.md) 的 `.hs-diagram` + `.dg-*`；大图可直接放进无限画布的 `.hs-world`（给 `svg` 写明 `width` / `height`，见下节）；分层的叠放效果用下文的 `.hs-scene3d`。
- **注意**：空间化只在帮助理解层级或位置关系时使用；同样的信息用平面图更清楚时，不要加三维效果。

## 无限画布（平移缩放）

- **用途**：比视口大的内容：研究笔记墙、大型流程图、地图式的图。
- **何时用（何时不用）**：读者需要在概览与细节之间移动时。线性内容不要放进画布。

```html
<figure>
  <div class="hs-viewport hs-infinite" data-hs="panzoom" data-min="0.4" data-max="2.5" data-surface="paper" data-hs-no-anchor style="--hs-viewport-h: 28rem">
    <div class="hs-viewport__stage" role="group" aria-label="研究笔记画布。方向键平移，加号与减号缩放，0 复位。">
      <div class="hs-world">
        <article class="hs-world__card" style="left: 0; top: 0"><h3>问题</h3><p>温度会改变排序吗？</p></article>
        <article class="hs-world__card" style="left: 20rem; top: 8rem"><h3>证据</h3><p>见性质 1 的证明。</p></article>
      </div>
    </div>
    <!-- 平移、缩放、适应窗口按钮由脚本生成，不用写 -->
    <p class="hs-viewport__readout" data-pz-readout></p>
  </div>
  <figcaption>两张卡片的内容同样写在正文里。</figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-viewport[data-hs="panzoom"]`；加 `.hs-infinite` 时舞台画出随平移缩放移动的点阵背景。`data-min` / `data-max`：缩放范围（默认 0.3–3）。
  - `.hs-world`：被变换的世界层（`translate: var(--hs-pan-x) var(--hs-pan-y)`、`scale: var(--hs-zoom)`，原点在左上）。直接子元素用 `left` / `top` 绝对定位，HTML 元素、`svg`、`img` 都可以：“适应窗口”量取每个直接子元素的 `getBoundingClientRect()`，再按当前平移缩放换算回世界坐标（与当前缩放无关，放大后再适应结果相同）。世界层本身是 0 × 0 的盒子，CSS 因此取消了直接子元素的 `max-inline-size`（reset 里 `svg`、`img` 的 `max-width: 100%` 会把它们压成 0 宽），`svg` / `img` 按自己的 `width` / `height` 显示。
  - `.hs-world__card`：15rem 宽的白色笔记卡（其中 `h3` 为 `--text-base`）。
  - 控件：`[data-pz="left|up|down|right"]`（平移 40px，与方向键走同一段代码）、`[data-pz="out|in"]`（以空余区域中心缩放 × 0.8 / × 1.25）、`[data-pz="fit"]`（适应窗口）。视窗里缺少的标准按钮（向左平移、向上平移、向下平移、向右平移、缩小、放大、适应窗口）由脚本补齐，作者已写的同值按钮保留；`data-controls="none"` 时不补。按钮的点击委托在视窗上处理，初始化之后再加进视窗的 `[data-pz]` 按钮同样有效。读数：`[data-pz-readout]`（“缩放 85%，偏移 136, 32”，使用时查找，后加的也会更新）；从 `a`、`button`、`input` 或 `[data-pz-ignore]` 上开始的拖动不会平移画布。
  - 状态变量 `--hs-pan-x`、`--hs-pan-y`、`--hs-zoom` 写在视窗上；`el._hsPanzoom.fit()` 可从脚本调用。
- **状态**：初始化后自动“适应窗口”（不播报）。适应窗口取满足以下条件的最大缩放：不超过 1（也在 `data-min` / `data-max` 之内）；内容离舞台边缘至少 32px（舞台很小时为短边的 1/8）；内容的每个子元素都不碰叠在舞台上的控件、读数和提示（留 8px 间隙）。依次尝试在整个舞台居中、在叠加层让出的区域居中，取缩放较大的一种；没有叠加层挡住时，结果就是整个舞台里的普通居中适应。读数的宽度随文字变化，所以有叠加层时计算两遍。读者还没有平移或缩放时，舞台尺寸变化、字体加载完成后会再次静默适应，所以起初藏在折叠区或未选中标签页里的画布在显示时也会适应；读者拖动、滚轮缩放、按方向键、缩放键或平移、缩放按钮之后不再自动适应，按 `0` 或“适应窗口”按钮会重新适应并恢复自动适应。
- **响应式**：拖动平移；双指缩放；⌘ / Ctrl + 滚轮在指针处缩放，普通滚轮滚动页面（不劫持滚动）。480px 以下控件、读数与提示排在舞台下方，适应窗口用满整个舞台。
- **可访问性与键盘**：脚本给舞台加 `tabindex="0"`、`role="group"`、`aria-roledescription="可平移缩放的画布"` 与默认说明（已有 `aria-label` 时保留）。方向键平移 40px（Shift 为 160px），`+` / `=` 放大，`-` / `_` 缩小，`0` / Home 适应窗口；屏幕上的平移按钮与方向键效果相同，焦点留在按钮上。键盘操作停下后、按钮操作后立即播报缩放与偏移。卡片里的标题会被 `data-hs-anchors` 加锚点、被 `data-numbered` 编号，所以在视窗上加 `data-hs-no-anchor`，必要时加 `data-unnumbered`。
- **动效级别**：L0。
- **组合建议**：画布 + 同样内容的线性版本（列表或正文）；地图的组合方式见文末。

## 关系图探索器

- **用途**：可点选的节点—边网络：概念关系、引用网络、模块依赖。点选一个节点，高亮它的邻居并在详情区显示说明。
- **何时用（何时不用）**：几十个节点以内、关系本身是内容时。只是展示层级时用列表或树；节点上百时先聚类。

```html
<figure>
  <div class="hs-viewport" data-hs="graph" data-label="概念关系图" data-surface="paper" style="--hs-viewport-h: 26rem">
    <div class="hs-viewport__stage"></div>
    <script type="application/json" data-graph>{
      "nodes": [
        {"id": "temp", "label": "温度", "group": 1, "note": "在指数之前除以的正数。"},
        {"id": "softmax", "label": "softmax", "group": 2, "note": "把 logits 变成概率。"},
        {"id": "entropy", "label": "熵", "group": 3, "note": "分布有多平。"}
      ],
      "links": [{"source": "temp", "target": "softmax"}, {"source": "softmax", "target": "entropy"}]
    }</script>
  </div>
  <div data-graph-detail data-empty="&lt;p class=&quot;hs-muted&quot;&gt;选择一个节点查看它的关系。&lt;/p&gt;"></div>
  <figcaption>节点大小随相邻节点数增加。图下方的“以列表查看关系”给出同样的信息。</figcaption>
</figure>
```

- **类名与属性**：
  - 数据：视窗里（或其父元素里）的 `script[type="application/json"][data-graph]`。`nodes`：`{ id, label, group, note }`，`group` 为 1–5 时节点描边用 `--color-data-1…5`；`links`：`{ source, target }`（节点 id），指向不存在节点的边和自环被忽略（名称里的关系数只数有效的边）。
  - 详情区：优先在视窗的父元素里查找 `[data-graph-detail]`，指定 `data-detail="选择器"` 时若父元素内未命中则回退到整页文档查找；其 `data-empty` 是未选中时显示的 HTML（未提供时显示一句默认提示）。选中后显示标题（`.hs-chart__title`）、`note` 与邻居按钮。
  - 生成的 SVG：`viewBox` 等于舞台的像素尺寸（舞台未显示时先用 760 × 460），每次布局后脚本把 `--hs-k` 设为 1，所以标签按 `--text-2xs`（12px）显示，不随宽度缩放。`g.gx-node`（可聚焦，`role="button"`）里依次是透明的命中圆 `circle.gx-hit`（半径至少 12px，即至少 24px 的目标）、焦点环 `circle.gx-ring`、可见的圆点 `circle`、标签 `text`；连线是 `line.gx-edge`。舞台被设为 `data-static`。暂时隐藏的标签带 `data-hidden`（CSS：`visibility: hidden`），`svg` 上的 `data-hidden-labels` 是隐藏的个数（没有时不写）。
  - 布局（确定性：同样的数据、同样的舞台尺寸，每次位置相同；在舞台像素里计算）：① 从相邻数最多的节点开始深度优先排序，按这个顺序把节点放在圆周上；② 300 步力导向迭代（弹簧按相邻数加权、两两斥力、弱向心力）；③ 两个方向分别缩放到“节点 + 标签”的占位刚好填满可用区域（两向比例最多相差 2 倍），平均连线长度不超过 150px，所以节点少的图紧凑地留在中间，不被拉到四边；④ 消除占位重叠，让连线避开不属于它的节点，只把会越界的节点收回区域内；⑤ 标签按相邻数从多到少，在节点上、下、右、左与四个斜角里选一个最少压住其他标签、节点和连线的位置，再让每个标签对照其余标签重选（最多三轮）；⑥ 最后决定读者看到哪些标签：按优先级逐个放置，先放选中、聚焦与指针所指的节点，再放选中节点的邻居，其余按相邻数从多到少（相同时按数据顺序）；每个标签依次尝试第⑤步选定的位置与其余位置（上、下两处还可以向两侧错开，只要仍跨过圆点中心），位置合格的条件是：按浏览器实测的字形框（`getBBox`）完全在舞台内（离边 2px），不碰叠在舞台上的控件、读数与提示，与已经放下的每个标签至少隔 2px，也不压住其他节点的圆点。找不到合格位置的标签隐藏（`data-hidden`）；它的节点被指向、聚焦或选中时，它作为最先放置的标签一定出现，挡路的其他标签让开；指针离开、失焦、取消选中后恢复原样。拖动节点时每一步都重新放置。可用区域 = 舞台减去 480px 以上叠在舞台边上的控件、读数、提示，再留 8px 边距。节点半径 7 + 1.5 × 邻居数（最多 +8）。
- **状态**：选中节点 `data-active` 与 `aria-pressed="true"`；邻居保持原样，其余节点 `data-dim`；相连的边 `data-active`。再次选择同一节点取消选中。拖动节点（移动超过 3px）后松开只改变位置，不改变选中状态。
- **响应式**：舞台尺寸变化时按新尺寸重新布局（拖动过的位置不保留）；起初隐藏的图在显示时布局；字体加载后标签宽度变化时重新布局。不能平移缩放。看得见的标签在任何尺寸下都互不重叠、不出舞台；代价是小舞台上一部分标签要指向或聚焦才出现（节点多、舞台窄时请加高舞台或先聚类；“以列表查看关系”始终给出全部名称）。
- **可访问性与键盘**：Tab 依次进入节点；Enter / Space 选中；方向键沿边移到该方向上最近的邻居；Esc 取消选中；选中时播报“名称：相邻 A、B”。键盘焦点画在圆点外：`--color-focus` 的圆环，宽 `--focus-width`，与圆点边缘隔 `--focus-offset`（与全站焦点环同一套 token）；选中是填充的圆点，两者可以同时出现、互不混淆；被淡化的节点获得焦点时恢复不透明。强制颜色模式下改回系统 outline。脚本在视窗后插入 `details.hs-chart__data`（“以列表查看关系”），逐行列出每个节点的邻居，这是图的等价物。鼠标、触控笔与手指都可以拖动节点调整位置：从节点上开始的触摸由节点处理、不会滚动页面（Chromium 不认 SVG 内部元素上的 `touch-action`，所以脚本取消这次触摸的默认行为），从舞台空白处开始的触摸仍然滚动页面；轻触节点即选中或取消。
- **动效级别**：L1（选中与淡化的透明度过渡）；拖动为 L0。
- **组合建议**：关系图 + 正文里的解释；静态的概念图用 `.dg-*`（[technical.md](technical.md)）。

## 模拟视图（播放控制）

- **用途**：分步的过程：算法步进、物理模拟、时间序列回放。读者可以播放、暂停、单步、拖动时间轴、变速、重置。
- **何时用（何时不用）**：变化本身是要理解的内容时。比较两个状态时用并排的静态图（故事板），不要只给动画。

```html
<section class="hs-sim" aria-labelledby="sim-title">
  <h3 id="sim-title">梯度下降的前 24 步</h3>
  <div class="hs-viewport" data-surface="paper" style="--hs-viewport-h: 18rem">
    <div class="hs-viewport__stage" data-static>
      <svg viewBox="0 0 400 200" role="img" aria-label="当前步的位置（示例）"><circle id="sim-dot" class="ch-dot ch-s1" cx="40" cy="160" r="6"/></svg>
    </div>
    <p class="hs-viewport__readout" id="sim-readout">第 <b>1</b> 步</p>
  </div>
  <div class="hs-transport" data-hs="playback" data-frames="24" data-fps="4" id="sim-play">
    <button class="hs-button hs-button--small" type="button" data-hs-play data-label-play="播放" data-label-pause="暂停">播放</button>
    <button class="hs-button hs-button--quiet hs-button--small" type="button" data-hs-step="-1">上一步</button>
    <button class="hs-button hs-button--quiet hs-button--small" type="button" data-hs-step="1">下一步</button>
    <button class="hs-button hs-button--ghost hs-button--small" type="button" data-hs-reset>重置</button>
    <input class="hs-range" type="range" data-hs-scrub aria-label="时间步">
    <label class="hs-visually-hidden" for="sim-speed">速度</label>
    <select class="hs-select" id="sim-speed" data-hs-speed style="inline-size: auto"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select>
    <span class="hs-transport__time" data-hs-frame-label>1 / 24</span>
  </div>
</section>
<script>
document.addEventListener('hs:ready', function () {
  var play = document.getElementById('sim-play');
  function draw(i) {
    document.getElementById('sim-dot').setAttribute('cx', 40 + i * 14);
    document.querySelector('#sim-readout b').textContent = i + 1;
  }
  play.addEventListener('hs:frame', function (ev) { draw(ev.detail.index); });
  if (play._hsPlayback) draw(play._hsPlayback.index); /* 同步初始帧 */
});
</script>
```

- **类名与属性**：
  - 布局：`.hs-sim`（grid）> 视窗 + `.hs-transport`（换行的控制行；其中的 `.hs-range` 自动伸展；`.hs-transport__time` 靠右的等宽时间）。
  - 控制器：任意元素 `data-hs="playback"`，属性 `data-frames`（总帧数，默认 2）、`data-fps`（每秒帧数，默认 2）、`data-loop`（循环）、`data-start`（初始帧与重置目标，默认 0）。
  - 子元素：`[data-hs-play]`（播放 / 暂停切换；它的文字和 `aria-label` 会被替换为 `data-label-play` / `data-label-pause`，默认“播放 / 暂停”，所以不要在里面只放图标）；`[data-hs-step="-1|1"]`；`[data-hs-reset]`；`input[type="range"][data-hs-scrub]`（脚本设置 min / max / step、`--hs-fill` 与“第 i 步，共 N 步”的 `aria-valuetext`）；`[data-hs-speed]`（值作为速度倍数）；`[data-hs-frame-label]`（“i / N”）。
  - 输出：元素上的 `data-frame`（当前帧）与 `data-playing`；每次变化在元素上派发 `hs:frame`（`detail: { index, frames, playing }`）；`el._hsPlayback` 提供 `play()`、`pause()`、`set(i)`、`index`、`frames`。
- **状态**：从不自动播放；单步、拖动、重置都会先暂停；到最后一帧时停止（`data-loop` 时回到第一帧）；在最后一帧按播放从头开始；离开视口或标签页隐藏时暂停。
- **响应式**：控制行换行；`.hs-select` 默认宽 100%，在控制行里用 `style="inline-size: auto"` 收窄。
- **可访问性与键盘**：所有控制都是原生按钮、滑杆与下拉框；播放按钮在“播放 / 暂停”之间切换文字（不用 `aria-pressed`）；每一帧都能通过单步或拖动到达。
- **动效级别**：L4（读者控制的叙事步进）。减少动态时仍允许读者播放，但每帧的渲染不要再加补间（在 `hs:frame` 里检查 `HtmlStyle.motion.allowed()`）。
- **组合建议**：模拟视图 + 故事板（`.hs-storyboard`，关键帧的静态版本，见 [patterns.md](../patterns.md)）+ 参数控件（`HS.explorable`）。

## 交互地图

- **现状**：**未实现**。没有地图投影、底图、瓦片、地理数据（GeoJSON / TopoJSON）解析，也没有经纬度到屏幕坐标的换算。
- **组合方式**：
  1. 构建脚本读取地理数据，在构建时投影并简化，输出静态 SVG（每个区域一条带 id 与类名的路径；填充用 `--color-seq-*` 或 `--color-div-*` 语义 token，通过 CSS 类赋值）。
  2. 给 SVG 写明 `width` / `height`，直接放进无限画布的 `.hs-world` 里（`data-hs="panzoom"`，`data-surface="paper"`）。
  3. 图例用 `.hs-map-legend` 叠在视窗右下角，里面放 `.hs-legend.hs-legend--seq`（[data.md](data.md)）。
  4. 地点说明用 `.hs-hotspots` 的编号点 + 列表（[media.md](media.md)），或在 SVG 里用 `.ch-annot` 标注。
  5. 提供按地区排序的 `.hs-table` 作为等价物，打印时它就是地图的替代。
- **注意**：底图与数据色分工（底图用中性色，数据用色阶）；不要让地图成为读懂结论的唯一途径。

## 交互场景：CSS 三维与倾斜

- **用途**：`.hs-scene3d` 让一个对象（例如叠放的几层版面）在三维中略微倾斜，可切换视角；`.hs-tilt` 让展示对象轻微跟随精确指针转动。
- **何时用（何时不用）**：展示页、封面上的单个对象。正文、表格、代码不要倾斜。

```html
<div class="hs-scene3d">
  <div class="hs-scene3d__object" id="stack" style="--hs-rx: -14deg">
    <figure class="hs-plate"><p class="hs-plate__title">第 1 层</p></figure>
  </div>
</div>
<p><button class="hs-button hs-button--quiet hs-button--small" type="button" id="stack-tilt" aria-pressed="false">切换俯视</button></p>
<script>
document.addEventListener('hs:ready', function () {
  var btn = document.getElementById('stack-tilt'), obj = document.getElementById('stack');
  btn.addEventListener('click', function () {
    var top = btn.getAttribute('aria-pressed') !== 'true';
    btn.setAttribute('aria-pressed', top ? 'true' : 'false');
    obj.style.setProperty('--hs-rx', top ? '-40deg' : '-14deg');
  });
});
</script>

<figure class="hs-plate hs-tilt" data-hs="tilt" data-max="5">
  <p class="hs-plate__title">展示对象</p>
</figure>
```

- **类名与属性**：
  - `.hs-scene3d`（`perspective: 1100px`）> `.hs-scene3d__object`（`transform-style: preserve-3d`，`rotate: x var(--hs-rx, -14deg)`，以 `--duration-scene` + `--ease-spring-expressive` 过渡；子元素背面隐藏）。由页面脚本改变 `--hs-rx`。
  - `.hs-tilt` + `data-hs="tilt"`：只在精确指针（`pointer: fine`）且允许动效时，脚本按指针位置写入 `--hs-tilt-axis` 与 `--hs-tilt`（最大角度 `data-max`，默认 6°）；移动中 `data-tilting`；指针离开后以 spring 回正。
- **状态**：`--hs-rx`；`data-tilting`。
- **响应式**：触屏设备没有倾斜。
- **可访问性与键盘**：纯视觉效果，不承载信息；视角切换按钮要有文字。
- **动效级别**：`.hs-tilt` 为 L1（跟随指针）；`.hs-scene3d` 视角切换为 L3，减少动态（系统或读者设置）时没有旋转过渡，直接换到新角度。
- **组合建议**：整页最多一个空间效果。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 3D 模型加载（glTF、OBJ、PLY、STL） | 未实现 | 构建时转成点数组 → `HS.viewer3d(el, { points })`；或提供预渲染的图片序列，用回放控制器切换帧 |
| WebGL / 大规模点云 | 未实现 | 抽样到几千个点；更多点时改为静态渲染图 |
| 三维中的拾取与注释 | 未实现 | 注释写在图注或旁边的列表里 |
| 交互地图 | 未实现 | 见上文“交互地图”的五步组合 |
| 关系图的平移缩放 | 未实现（图探索器按舞台尺寸布局，不能平移缩放） | 节点少时不需要；节点多时先聚类，或改用构建时布局的 SVG + 无限画布 |
| 快照对比（实验台） | 无专属组件 | 页面脚本把当前参数与读数写进 `.hs-table` 的一行，或复制当前 SVG 到 `.hs-panels` 中并排比较 |
| 时间轴刷选 | 未实现 | 两个滑杆（起点、终点）+ `HS.explorable` |

## 实现现状与注意事项

- 无限画布受 `data-min` 限制：内容按最小缩放仍比舞台宽或高时，“适应窗口”把内容居中，两侧会被视窗裁切（视窗 `overflow: hidden`，页面本身不会横向溢出）；按最小缩放仍避不开叠加层时，内容在叠加层让出的区域里居中。
- 三维查看器观察视窗祖先链上的 `data-theme`、`class`、`data-surface`；只改内联 `style`（例如在外层改写一个颜色 token）时观察不到，请调用返回值的 `recolor()`。
- 三维取景只在初始化、舞台尺寸变化和字体加载后计算；读者放大或旋转后，点云可以伸到叠加层下面（叠加层半透明，按钮仍可点）。
- 关系图的标签几何来自浏览器实测（宽度与字形框）；隐藏的标签只是在图上不显示，节点的无障碍名称与“以列表查看关系”不受影响。选中节点后，不相邻的节点被淡化但标签照常参与放置。
- 标准控件只在初始化时补一次（之后删掉的生成按钮不会再补）；作者之后加进视窗的 `[data-pz]` / `[data-v3]` 按钮通过委托生效。
- 可排序列表的行为也在 `hs-spatial.js` 里，文档见 [feedback.md](feedback.md)。
