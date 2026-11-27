# 动效系统

## 什么时候读这份文件

要给页面加任何运动（状态过渡、揭示、数据转场、回放、滚动联动、视图转场、环境动画），或要判断某个动效在“减少动态”下会怎样时读。这里描述**已经实现**的机制：时间 token 在 [tokens.css](../assets/css/tokens.css)，CSS 工具类在 `assets/css/motion/motion.css`，JS 接口在 `assets/js/html-style.js`（核心）与 `assets/js/hs-motion.js`（模块）。研究依据与未采纳的提案见 `docs/research/motion-research.md`。

---

## 1. 判据：什么时候动

1. 只有“随时间变化”本身是要理解的内容（过程、状态转换、对象从哪里来到哪里去），或动效能确认读者的操作时，才用动效。装饰性运动默认不做。
2. 静态终态必须已经在 HTML 里表达结论：动效只负责“怎么变过去”。
3. 选能表达变化的**最低**级别（§2）。
4. 实验室以外，每页最多一个编排过的动效时刻；同一时刻最多一个 L3 场景动效；环境动效整页最多一个区域。
5. 读者控制叙事：超过 1 秒的过程拆成步骤，由滚动或按钮推进，可暂停、单步、回看。

## 2. 级别

| 级别 | 触发 | 时长与缓动 | 位移上限 | 中断 | 减少动态时 | 本系统中的载体 |
|---|---|---|---|---|---|---|
| **L0 直接操纵** | 指针、触摸、键盘的连续输入 | 跟随输入，无时长 | 由输入决定 | 输入永远优先 | 继续跟随 | `data-hs="panzoom"` 拖动/捏合、`data-hs="viewer3d"` 旋转、`data-hs="graph"` 拖节点、`data-hs="reorder"` 拖把手、`input[type=range]` 与 `.hs-var[data-hs-scrub]`、`data-hs="compare"` |
| **L1 反馈** | 单次输入的即时回应 | `--duration-feedback` 100ms（按压）、`--duration-fast` 160ms（悬停色）；`--ease-standard` | `--travel-nudge` 2px；缩放 ≥ `--scale-press` 0.97 | 新输入覆盖旧反馈 | 颜色保留；按压缩放归 1 | `.hs-button:active`、`.hs-press:active`、悬停底色与下划线、复制按钮状态 |
| **L2 状态** | 组件状态改变 | `--duration-state` 250ms，退出降为 `--duration-fast` 160ms；空间变化用 `--ease-spring` + `--duration-spring-fast` 225ms / `--duration-spring` 320ms | `--travel-small` 8px（浮层），`--travel-medium` 16px | CSS transition 自动从当前值反向 | 位移归零，变为同时长的淡化 | 手风琴展开、tabs 指示条、开关拇指、popover、tooltip、通知、对话框、抽屉、回到顶部 |
| **L3 场景** | 视图或区域重组 | `--duration-scene` 400ms；`--ease-in-out`（对象追踪）或 `--ease-spring-expressive` | `--travel-scene` 32px 或共享元素 | 新的视图转场跳过旧的；FLIP 从屏幕上的当前位置继续（§7） | 不做 FLIP 与视图转场，直接更新 | 灯箱共享元素转场、`HtmlStyle.flip`（表格排序、列表重排）、`HtmlStyle.transition`（筛选结果） |
| **L4 叙事** | 读者滚动或步进 | 每段 `--duration-narrative` 640ms；单次连续序列不超过 `--duration-story` 1000ms，更长的拆成步骤 | 由内容决定，不整屏位移 | 可暂停、单步、回放；滚动天然可逆 | 每步瞬时切换，保留读者手动步进 | `data-hs="playback"`、`HtmlStyle.tween`、`.hs-draw`、`.hs-reveal`（次要内容）、`.hs-text-reveal`、滚动驱动 `.hs-scroll-fade` / `.hs-scroll-draw` |
| **L5 环境** | 无输入，持续运行 | 周期 `--duration-ambient` 18s，小循环至少 `--duration-loop` 8s；`linear` | ≤ `--travel-small` 8px；透明度 0.55–1 | 全局“暂停背景动态”；离屏暂停（CSS 循环由 `hs-motion.js` 标记，JS 循环自行停止）；标签页隐藏时停止 | 不运行 | `.hs-ambient`（`--spin`、`--pulse`）、`.hs-live-dot`、`.dg-edge--flow`、三维视图的读者启动自转 |

## 3. 门控模型

动效是否运行由 `<html>` 上的几个属性决定：

| 属性 / 类 | 谁写 | 取值 | 作用 |
|---|---|---|---|
| `data-motion` | 读者覆写：页眉按钮 `[data-hs-motion-toggle]`、命令菜单“减少或恢复动态效果”、`HtmlStyle.motion.setOverride()`；保存在 `localStorage` 键 `html-style:motion` | `reduce` / `full` / 无 | 覆盖系统偏好 |
| `data-motion-state` | 解析结果：模板 `<head>` 里的内联引导脚本在首绘前写入；`html-style.js` 在偏好或覆写变化时更新 | `full` / `reduce` | 所有 motion.css 工具类与 JS 判断都读它 |
| `.hs-motion-ready` | `hs-motion.js` 加载时加在 `<html>` 上 | 类 | 只有它存在时，`.hs-reveal`（还须在 `data-hs="reveal"` 之下）与 `.hs-text-reveal` 的短语（元素还须带 `data-hs="text-reveal"`）才先隐藏，`.hs-draw` 才先未描绘；脚本没加载时内容保持可见 |
| `data-hs-offscreen` | `hs-motion.js`（IntersectionObserver）写在环境循环元素上 | 有 / 无 | 该循环离开视口时暂停（`animation-play-state: paused`），回到视口继续 |
| `data-ambient` | 读者：`[data-hs-ambient-toggle]`、命令菜单“暂停或继续背景动态”、`HtmlStyle.motion.setAmbient()`；保存在 `html-style:ambient` | `paused` / 无 | 停止全部 L5 环境动效、三维视图的自转与骨架屏微光（对所有读者都应可用，WCAG 2.2.2）；继续时不会自动恢复三维自转。唯一不停的是 `aria-busy` 按钮的忙碌旋转（它是进度提示，见 §11） |
| `.hs-js` | `html-style.js` | 类 | 标记核心脚本已运行 |

解析规则：`data-motion-state = data-motion（若为 reduce 或 full）否则（系统 prefers-reduced-motion: reduce ? reduce : full）`。没有 JS 时引导脚本仍会写入状态；连引导脚本也没有时，属性不存在，所有以 `:root[data-motion-state="full"]` 为前提的运动都不运行——**静态是安全默认**。

模板页眉只放了减少动态按钮；页面若使用 L5 环境动效，应在页面上放一个可见的 `[data-hs-ambient-toggle]` 按钮（其图标用 `[data-show="running"]` / `[data-show="paused"]` 切换）。

不同机制读取的开关不同（§11 详列）：

- **token 层**：tokens.css 在系统减少动态（且未覆写为 `full`）或 `data-motion="reduce"` 时把位移、缩放、错开归零，弹簧换成 standard，**时长不变**。所有用这些 token 写的过渡因此自动变成同时长的淡化。
- **motion.css 工具类与全部 JS 接口**：读 `data-motion-state`（JS 通过 `HtmlStyle.motion.allowed()`），读者覆写与系统偏好一样生效。
- **组件 CSS**：要么只用位移/缩放 token（命令菜单、提示框、popover、通知的进出，减少动态时变成同时长的淡化），要么读 `data-motion-state`（对话框/抽屉在 `reduce` 下改用淡入；骨架屏微光、文档与轮播的平滑滚动只在 `full` 下运行；详见 §6）。
- **唯一的例外**：跨文档视图转场（`@view-transition`）是 at-rule，不能按属性门控，只跟随系统偏好（§9、§14）。

## 4. Token

| 类别 | Token | 值 | 用于 |
|---|---|---|---|
| 时长 | `--duration-feedback` | 100ms | L1 按压、勾选、复制 |
| | `--duration-fast` | 160ms | L1 悬停；L2 退出 |
| | `--duration-state` | 250ms | L2 展开、tabs、popover、通知进入；根级视图转场的新旧快照 |
| | `--duration-scene` | 400ms | L3 视图转场 group、FLIP、灯箱；次要内容揭示；`HtmlStyle.roll` |
| | `--duration-narrative` | 640ms | L4 一步：路径描绘、`HtmlStyle.tween` 默认值、数据属性过渡 |
| | `--duration-story` | 1000ms | L4 单次连续序列的上限（规则值，无组件引用） |
| | `--duration-ambient` | 18000ms | L5 循环周期（规则：≥8s） |
| | `--duration-loop` | 8000ms | L5 小循环的最短周期：`.hs-live-dot`、`.dg-edge--flow` |
| | `--duration-spin` | 900ms | 忙碌指示旋转一圈（功能性，非环境动效；减少动态时周期放慢为 4 倍） |
| | `--duration-shimmer` | 1600ms | 骨架屏微光一次扫过 |
| | `--duration-follow` | 60ms | L0 指针跟随的平滑（`.hs-tilt` 倾斜中） |
| | `--duration-spring-fast` / `--duration-spring` / `--duration-spring-slow` / `--duration-spring-expressive` | 225 / 320 / 485 / 435ms | 与弹簧曲线配对的静止时刻（ζ0.9 对应 k1400 / 700 / 300；ζ0.8 对应 k380） |
| 缓动 | `--ease-standard` | cubic-bezier(0.2, 0, 0, 1) | 默认；颜色与透明度 |
| | `--ease-enter` | cubic-bezier(0.05, 0.7, 0.1, 1) | 进入视图 |
| | `--ease-exit` | cubic-bezier(0.4, 0, 1, 1) | 永久离开 |
| | `--ease-in-out` | cubic-bezier(0.4, 0, 0.2, 1) | 需要被追踪的对象：数据、重排、转场 group |
| | `--ease-linear` | linear | 滚动时间线、进度、恒速循环 |
| | `--ease-spring` | `linear()`，ζ0.9，过冲约 0.15% | 只用于 transform 类属性 |
| | `--ease-spring-expressive` | `linear()`，ζ0.8，过冲约 1.5% | 只用于 transform 类属性；场景级强调 |
| 错开 | `--stagger-dense` / `--stagger-step` / `--stagger-window` | 20 / 40 / 240ms | 列表逐项 / 展示短语逐段 / 总窗口上限 |
| | `--stagger-lead` | 80ms | 标题揭示第一段之前的停顿 |
| 位移 | `--travel-nudge` / `--travel-small` / `--travel-medium` / `--travel-scene` | 2 / 8 / 16 / 32px | L1 / L2 浮层 / 次要揭示 / L3 场景 |
| | `--parallax-distance` | 24px | 只用于装饰层的视差 |
| 缩放 | `--scale-press` / `--scale-enter` | 0.97 / 0.96 | 按压 / 浮层进入起点 |
| | `--scale-hover` / `--scale-grow` / `--scale-pop` | 1.025 / 1.06 / 1.12 | 缩略图悬停 / 播放按钮悬停 / 按下的拇指与激活的热点 |

减少动态时位移归零、缩放全部为 1、错开（含 `--stagger-lead`）为 0、弹簧换成 standard；时长 token 不变。

弹簧 `linear()` 由解析解离线生成并在浏览器回采验证（motion-research 附录 A）。同一 ζ 的归一化曲线与刚度无关，所以一条曲线配多个时长 token。弹簧曲线会越界（expressive 过冲 1.5%），**不要用于 opacity 或颜色**。

JS 中读时长：`HtmlStyle.ms('--duration-scene')` → `400`；读缓动：`HtmlStyle.token('--ease-in-out')`（字符串），或 `HtmlStyle.easing('--ease-in-out')` → 函数 `进度 → 缓动后进度`，与 CSS 用的是同一条曲线（支持关键字、`cubic-bezier()` 和弹簧 token 的 `linear()`；token 缺失或无法解析时返回第二个参数给的回退曲线，没有就是线性）。rAF 驱动的动效都用它。

## 5. CSS 工具类（`motion.css`）

| 类 | 效果 | 前提 | 减少动态 | 说明 |
|---|---|---|---|---|
| `.hs-reveal` | 次要内容进入视口时一次性淡入并上移 `--travel-medium`，`--duration-scene` | `html.hs-motion-ready[data-motion-state="full"]`，且元素自身或祖先带 `data-hs="reveal"` | 立即可见 | 只用于次要内容，**永不用于正文**；揭示后不再隐藏。没有该 hook 的 `.hs-reveal` 始终可见（不动）。过渡只挂在揭示态上，所以脚本晚于首次绘制运行时，内容是瞬间进入隐藏初态，而不是先淡出 |
| `.hs-stagger`（父）+ `--i` | 子元素按序号错开 `--stagger-dense`，前 12 项分摊窗口，之后同时 | 同上 | 错开归零 | `.hs-reveal` 自身另按 `--stagger-step` 错开，最多 6 段 |
| `.hs-text-reveal` > `span` | 展示标题按短语从下方遮罩升起（`--duration-scene`，`--stagger-step` 错开，第一段前停顿 `--stagger-lead`） | `data-hs="text-reveal"`；状态 `full`；JS 在进入视口 30% 时设 `data-play`（`data-hs-immediate` 立即播放） | 静止显示 | 作者手写短语级 `span`，不逐字拆分；最多 2 行、6 段。短语就是按顺序排列的真实文字，脚本不加 `aria-hidden`、不写 `aria-label`，所以用在 `h1`–`h3`、`p` 或 `span` 上都能被读屏完整读出。等待播放时短语透明（`opacity: 0` 不影响无障碍树） |
| `.hs-weight-shift` | 悬停或键盘聚焦时 Outfit 字重 400 → 640，`--duration-state` | 无 | 照常（属颜色/字形反馈） | 只用于一个展示标题；字重变化会改变字宽，预留空间 |
| `.hs-count` | 数字等宽并可预留宽度 `--hs-count-w` | 无 | — | 配合 `HtmlStyle.roll` |
| `.hs-parallax` | 随滚动在 ±`--parallax-distance` 内平移 | 支持 `animation-timeline: view()` 与 `animation-range`；状态 `full` | 不运行 | 只给装饰层，不给含文字的元素；无 JS 回退 |
| `.hs-scroll-fade` | 进入视口时透明度 0.15 → 1（`entry 0%`–`entry 60%`） | 同上 | 不运行 | 装饰性；不要用于高于视口的正文块 |
| `.hs-scroll-draw` | 其中的 `path` 随滚动描绘（`entry 10%`–`cover 55%`） | 同上 | 完整显示 | 路径需 `pathLength="1"` |
| `.hs-draw`（路径）+ `data-drawn`（路径或祖先） | 路径描绘 `--duration-narrative`，`--ease-in-out` | `hs-motion-ready` + 状态 `full`；`data-hs="draw"` 容器进入视口 35% 时设 `data-drawn` 并补 `pathLength="1"` | 完整显示 | 节点在线条画出之前就可见。未描绘初态不需要 hook：既没有 `data-hs="draw"` 也没有页面脚本设 `data-drawn` 的 `.hs-draw` 会一直不显示。过渡只挂在描绘态上 |
| `.dg-edge--flow` | 连线显示为 6/7 虚线并流动，`--duration-loop`（8s）一个周期 | 状态 `full` 且未暂停环境；离屏暂停 | 实线（虚线样式也写在门控规则里） | L5；需要静态时也表达方向，请另加箭头 `.dg-arrow` |
| `.hs-morph` | 其中 `path` 的 `d` 属性过渡 `--duration-narrative` | 无门控 | 照常 | 两条路径命令结构必须相同；`d` 的 CSS 过渡跨浏览器支持未核实 |
| `.hs-ambient`、`.hs-ambient--spin`、`.hs-ambient--pulse` | 漂移（±8px，18s 往返）/ 自转（36s 一圈）/ 透明度 0.55–1（6s 往返） | 状态 `full` 且未暂停环境；离屏暂停 | 不运行 | L5；不放在正文旁 |
| `.hs-live-dot` | 成功色小圆点脉动（`--duration-loop` 8s 往返） | 同上 | 静止 | “实时”状态标记，旁边必须有文字 |
| `.hs-tilt` | 指针悬停时最多倾斜 `data-max` 度（默认 6），离开后弹簧回位 | `data-hs="tilt"`，仅精细指针，状态 `full` | 不响应 | 克制的空间反馈 |
| `.hs-flip` | 给页面自写的 FLIP 用的过渡（`translate` `--duration-scene`，`opacity` `--duration-fast`） | 无 | 位移由页面自行判断 | 共享的 `HtmlStyle.flip` 不使用此类 |
| `.hs-press` | 任意自定义控件的按压缩放 `--scale-press` | 无 | 缩放归 1 | L1 |

数据图的几何没有 CSS 过渡类：`HtmlStyle.chart` 与页面脚本都用 `HtmlStyle.tween` 移动 SVG 属性（§7、§10）；不要再给图形加 CSS 过渡，它会叠在补间上。

## 6. 组件内置动效

| 组件 | 运动 | 门控 |
|---|---|---|
| `.hs-button` | 悬停底色 160ms；按下缩放 0.97（100ms） | token |
| `.hs-tabs` | 指示条位移与宽度 `--duration-spring` + `--ease-spring`（JS 写 `--hs-ind-x` / `--hs-ind-w`） | `data-motion-state="reduce"` 时不过渡，直接跳到当前 tab |
| `.hs-switch` | 拇指位移 225ms 弹簧；轨道颜色 160ms；按下拇指放大 `--scale-pop`（1.12） | `reduce` 时拇指直接到位、只剩颜色渐变；放大为 1 |
| `.hs-accordion` | `::details-content` 高度 250ms（依赖 `interpolate-size`，仅 Chromium）；箭头旋转 250ms | `reduce` 时高度与箭头都不过渡，原地展开 |
| `.hs-toc` / `.hs-doctree` `a::before` ✦ | 当前项出现时淡入 160ms、缩放 0.4 → 1（250ms 弹簧）；`.hs-doctree summary::after` 箭头旋转 250ms | `reduce` 时只淡入（缩放固定为 1）、箭头瞬时切换 |
| `.hs-stepper__button` | 按下缩放 `--scale-press`（100ms） | token（`reduce` 下缩放为 1） |
| `.hs-back-to-top` | 显隐：淡化 + 16px 位移 250ms | token |
| `.hs-tooltip` | 进入：淡入 + 2px，160ms（`@starting-style`）；退出：关闭态透明，160ms `--ease-exit` 淡出 | token（`reduce` 下只剩淡化） |
| `.hs-popover` | 进入：淡入 + 8px，250ms `--ease-enter`；退出：160ms `--ease-exit` 淡出 | token（同上） |
| `.hs-modal` / `.hs-drawer` | 淡入 + 8px + 缩放 0.96（250ms）/ 整宽滑入（320ms 弹簧）；遮罩淡入 | `data-motion-state="reduce"` 时改为淡入 |
| `.hs-command` | 同对话框 250ms | token（`reduce` 下只剩淡化） |
| `.hs-lightbox` | 打开淡入 250ms；缩略图到大图的共享元素视图转场 | 淡入两种状态相同（只有透明度）；转场跟随 `HtmlStyle.motion.allowed()` |
| `.hs-toast` | 进入 250ms + 8px（`--ease-enter`）；离开 160ms（`--ease-exit`） | token（`reduce` 下只剩淡化） |
| `.hs-skeleton` | 微光 `--duration-shimmer`（1.6s）循环 | 只在 `data-motion-state="full"` 且未暂停环境动效 |
| `.hs-button[aria-busy="true"]` | 旋转指示，`--duration-spin`（0.9s）一圈 | `reduce` 时放慢为 4 倍周期；不停止，因为它是唯一的进度提示 |
| `.hs-statbar__fill` | 比例条 `--duration-narrative` 过渡 | `reduce` 时瞬时 |
| `.hs-thumb`、`.hs-media__play`、`.hs-hotspot` | 悬停放大 `--scale-hover` 1.025 / `--scale-grow` 1.06 / `--scale-pop` 1.12 | token（减少动态下为 1） |
| `.hs-scene3d__object` | 旋转 400ms 弹簧（读者改变角度时） | `reduce` 时瞬时 |
| `.hs-carousel__track`、文档 `html` | 平滑滚动 | 只在 `data-motion-state="full"` |

## 7. JS 接口

全局对象是 `window.HtmlStyle`（模块内部习惯写 `var HS = window.HtmlStyle`）。页面脚本在 `document` 的 `hs:ready` 事件里使用它（flagship 即如此）。

**`HtmlStyle.motion`**（核心）

| 方法 | 说明 |
|---|---|
| `allowed()` | `data-motion-state` 不是 `reduce` 时为真。所有页面局部动效先检查它 |
| `ambientAllowed()` | `allowed()` 且未暂停环境动效 |
| `onChange(fn)` | 状态或环境开关变化时回调 `fn(state)` |
| `setOverride('reduce' \| 'full' \| null)` | 写入或清除读者覆写并保存 |
| `setAmbient(paused)` | 暂停或继续环境动效并保存 |

**`HtmlStyle.animate(el, keyframes, options, channel)`**（核心，WAAPI 封装）

- `keyframes`：关键帧对象数组（属性名用 camelCase 或 `--自定义属性`）。`options`：`duration`（毫秒数或 token 名如 `'--duration-scene'`，默认 `--duration-state`）、`easing`（CSS 缓动或 token 名，默认 `--ease-standard`）、`delay`、`fill`（默认 `'none'`）。
- 每个元素按 `channel`（默认 `'default'`）登记一个动画（`animation.id` 为 `'hs-' + channel`）。**打断**：同通道的新请求到来时，若旧动画还在运行（或暂停），先读出这些属性当前的计算值，作为新动画的第一帧（只有一帧时补在前面），再取消旧动画；不 `commitStyles()`，所以新动画结束后不留下任何内联样式。位置连续，速度不连续（缓动从头开始）。
- 结束：`fill: 'none'` 时终态就是基础样式；`fill: 'forwards'` / `'both'` 时，结束后把终态写成内联样式并释放动画，不让填充效果一直压着属性。
- 不允许动效或浏览器不支持 WAAPI 时：先取消同通道的旧动画（不提交），返回 `null`；`fill` 为 `'forwards'` / `'both'` 时把最后一帧写成内联样式（直接到终态），否则基础样式已是终态。
- `HtmlStyle.animate.cancel(el, channel)`：取消该通道的动画，不提交任何样式（元素回到基础样式）。
- 返回 `Animation`；需要等待结束时在任何取消之前取 `animation.finished`（被打断时它会以 `AbortError` 拒绝）。

**`HtmlStyle.tween(el, attrs, opts)`**（`hs-motion.js`）：用 rAF 补间元素**属性**（SVG 的 `x`、`height`、`d` 等）。数值直接插值；字符串在两端数字个数相同时逐个插值（适合命令结构相同的路径），个数不同（例如路径点数变了）时立即换成终值。`opts`：`duration`（毫秒，默认 `--duration-narrative`；`0` 为立即）、`ease`（`'in-out'` 默认 → `--ease-in-out`；`'out'` → `--ease-enter`；`'linear'` → `--ease-linear`；也可以直接给 token 名、CSS 缓动字符串或函数；token 无法解析时退回内置的三次曲线）、`delay`、`done`。同一元素的新补间从当前插值继续；旧补间里有、新补间没提到的属性直接跳到旧补间的终值。最后一帧写入精确终值。不允许动效时直接写终值（`done` 照样调用）；补间进行中切换到减少动态时，所有进行中的补间立即写入终值并调用 `done`，不会在新设置下继续走完。

**`HtmlStyle.roll(el, value, format)`**：数字从当前显示值滚到新值（不从 0 开始），`--duration-scene`，缓动 `--ease-enter`（减速；token 无法解析时退回三次缓出）。用减速曲线是因为每次输入都从当前显示值重新起滚：起步速度为 0 的 in-out 曲线会让拖动滑杆时数字几乎停住。起点取上一次滚动的值，第一次调用时取元素的 `data-value` 属性；两者都没有、值相同或不允许动效时直接显示。新值写回 `data-value`。滚动进行中切换到减少动态时直接显示终值。滚动期间 `textContent` 每帧改变，因此不要放在 `aria-live` 区域内；需要播报时在结束后调用 `HtmlStyle.announce`。

**`HtmlStyle.flip(container, mutate, keyAttr)`**：记录子元素**当前绘制的位置**（包括还没结束的 FLIP）→ 取消这些 FLIP（不提交）→ 执行 `mutate()` → 量出纯布局位置，对位移 ≥ 0.5px 的子元素用 `HtmlStyle.animate`（通道 `'flip'`、`--duration-scene`、`--ease-in-out`）从记录的位置平移回 0。因此连续快速重排时，每一项都从屏幕上所在的位置继续移动，结束后没有残留的内联 `translate`。子元素以 `keyAttr`（默认 `data-key`）对应；被 `hidden` 的跳过；不允许动效时只执行 `mutate()`（仍会先取消进行中的 FLIP）。表格排序（`data-hs="table"`）与列表重排（`data-hs="reorder"`）都用它。

**`HtmlStyle.transition(update)`**：同文档视图转场。浏览器不支持或不允许动效时直接执行 `update()`；若已有转场在运行，先 `skipTransition()`；返回 `updateCallbackDone`（业务逻辑只等它，不等 `ready` / `finished`）。不传 `types`，不管理焦点：调用方在 promise 完成后自行移动焦点。筛选 chip（`data-hs="filter"`）用它包裹列表更新。

**注册的模块**（`data-hs="…"`）：

| Hook | 作用 |
|---|---|
| `reveal` | 处理自身或后代的 `.hs-reveal`：允许动效时进入视口（底部内缩 12%、可见 12%；比视口高得多、永远到不了 12% 的元素一进入就算）后设 `data-revealed`；不允许时立即设。状态变为 `reduce` 时所有未揭示的立即揭示 |
| `text-reveal` | 给短语 `span` 编号 `--i`，进入视口 30% 时（`data-hs-immediate` 则立即）设 `data-play`；不改任何无障碍属性 |
| `draw` | 给 `.hs-draw` 补 `pathLength="1"`，进入视口 35% 时设 `data-drawn` |
| `playback` | 回放控制器，见下 |
| `tilt` | 精细指针下的倾斜，`data-max` 为最大角度 |

`hs-motion.js` 另外在加载时用一个 IntersectionObserver 观察文档里已有的 `.hs-ambient*`、`.hs-live-dot`、`.dg-edge--flow`：离开视口时写 `data-hs-offscreen`，motion.css 据此把动画暂停在当前相位，回到视口时继续。之后插入的循环元素不在观察之列。

**回放控制器** `data-hs="playback"`：

```html
<div data-hs="playback" data-frames="24" data-fps="4">
  <button type="button" data-hs-play data-label-pause="暂停">播放</button>
  <button type="button" data-hs-step="-1">上一步</button>
  <button type="button" data-hs-step="1">下一步</button>
  <button type="button" data-hs-reset>重置</button>
  <input type="range" class="hs-range" data-hs-scrub aria-label="步骤">
  <select data-hs-speed aria-label="速度"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select>
  <span data-hs-frame-label></span>
</div>
```

- 属性：`data-frames`（帧数）、`data-fps`（每秒帧数）、`data-loop`（循环）、`data-start`（起始帧）。速度 = `data-fps` × `data-hs-speed` 的值。
- 每次帧变化在根元素上派发 `hs:frame`（`detail: { index, frames, playing }`），并写 `data-frame`；播放中有 `data-playing`。页面监听 `hs:frame` 渲染对应状态。
- **从不自动播放**；单步、拖动滑杆、重置时先暂停；离开视口或标签页隐藏时暂停；播放到末帧（非循环）自动停止。
- 播放按钮在“播放/暂停”之间切换文字与 `aria-label`（文字取 `data-label-play` / `data-label-pause`，默认为按钮原文字与“暂停”），不使用 `aria-pressed`。滑杆的 `aria-valuetext` 为“第 n 步，共 N 步”。
- 编程控制：`el._hsPlayback.play()`、`.pause()`、`.set(i)`、`.index`、`.frames`。
- 减少动态时回放仍可用（读者主动发起）；每帧的渲染应瞬时切换，不叠加补间。

## 8. 滚动驱动

| 效果 | 类型 | 实现 | 回退 | 减少动态 |
|---|---|---|---|---|
| 阅读进度 `.hs-progress` | 连续，读者驱动 | `animation-timeline: scroll(root block)`，`scale` 0 → 1 | 不支持时 `data-hs="progress"` 用 rAF 合并的滚动监听写 `--hs-progress` | 保留（与滚动 1:1，非自发运动） |
| 装饰视差、淡入、描绘 | 连续 | `.hs-parallax`、`.hs-scroll-fade`、`.hs-scroll-draw`，以 `@supports ((animation-timeline: view()) and (animation-range: entry))` 检测 | 无（纯装饰） | 不运行 |
| 次要内容揭示、路径描绘、标题揭示 | 离散，只触发一次 | IntersectionObserver（`reveal`、`draw`、`text-reveal`） | 不支持 IO 时立即揭示 | 立即可见 |
| 滚动叙事 `.hs-scrolly` | 离散步骤 | 只提供布局与 sticky 舞台；步骤激活由页面脚本用 IntersectionObserver 完成（flagship：`rootMargin: '-45% 0px -45% 0px'`，当前步设 `data-current`） | 步骤文字本身完整 | 舞台更新瞬时完成 |
| 目录高亮 | 离散 | 滚动监听 + rAF + 缓存的标题位置（见 [交互系统](interaction.md) §5） | — | — |
| 锚点跳转 | 离散 | `:root[data-motion-state="full"] { scroll-behavior: smooth }`（与脚本 `scrollIntoView({ behavior: allowed ? 'smooth' : 'auto' })` 同样遵循 `data-motion-state`） | — | 直接跳转 |

规则：只**监视**滚动，不劫持；不改滚动速度或方向，不用纵向滚动驱动横向位移，不在文档上用 mandatory snap；`animation-timeline` 必须写在 `animation` 简写之后；装饰裁切用 `overflow: clip`，`overflow: hidden` 会把元素变成 view timeline 的滚动容器。

## 9. 视图转场

- **同文档**：`HtmlStyle.transition(update)`。默认样式：`::view-transition-group(*)` 为 `--duration-scene` + `--ease-in-out`；根级新旧快照 `--duration-state`；状态 `reduce` 时所有转场伪元素缩短为 `--duration-fast`（但 `HtmlStyle.transition` 在 `reduce` 下本就不发起转场）。
- **共享元素**：灯箱在转场期间临时给缩略图和大图设 `view-transition-name: hs-lightbox-media`，结束后清除，避免重名。自写共享元素时同样只在转场期间命名，命名元素尽量少。
- **跨文档**：motion.css 在 `@media (prefers-reduced-motion: no-preference)` 中声明 `@view-transition { navigation: auto; }`，同源页面之间默认 250ms 交叉淡化，不需要脚本（Chromium 中 `file://` 可用；Firefox 不支持，Safari 未测）。
- 转场不管理焦点；转场期间页面冻结，图片解码等准备工作在调用前完成。

## 10. 分主题指南

**SVG**：路径描绘用 `pathLength="1"` + `.hs-draw`，终态是完整路径；变形只在命令结构相同的路径之间（`.hs-morph` 或 `HtmlStyle.tween` 补间 `d`）；流动虚线 `.dg-edge--flow` 属于 L5，能由读者逐段步进时优先步进；被缩放的线条加 `vector-effect: non-scaling-stroke`。

**数据**：标记带稳定键（`HtmlStyle.chart` 用系列 id + x 或 `key`），按键复用节点保持对象恒常；转场最多两段（先尺度与坐标轴，再标记），四段合计不超过 1000ms；无关数据集之间直接切换或 250ms 交叉淡化；需要追踪的标记不错开；数值文字立即写终值，滚动数字只是装饰。首次绘制直接画终态（`HtmlStyle.chart` 即如此，比较型图表一打开就可读）；更新时只用一种机制：`HtmlStyle.tween` 补间 SVG 属性，`--duration-narrative`，打断时从当前插值继续，减少动态时瞬时。不要再给图形加 CSS 几何过渡。

**文字**：正文不做入场动画；`.hs-text-reveal` 只给展示标题，短语级 `span`，最多 2 行 6 段，总时长不超过 1000ms；不做逐字拆分、打字机、乱码解码；`.hs-weight-shift` 只用于一个标题。

**环境**：默认不运行环境动画；需要时整页最多一个区域，用 `.hs-ambient*`，周期 ≥8s、位移 ≤8px，提供可见的暂停按钮，不放在正文旁，不闪烁（任意 1 秒内不超过 3 次）。离开视口时 `hs-motion.js` 会把它暂停。

**3D 与空间**：只在空间关系本身是内容时使用；旋转由读者拖动或按键控制（`data-hs="viewer3d"`），自转只能由读者启动、减少动态时禁止、离屏或标签页隐藏时停止；CSS 3D（`.hs-scene3d`、`.hs-tilt`）只表达示意性深度；不做悬停自动倾斜之外的维度切换。

**媒体**：不自动播放有运动的视频；灯箱共享元素转场 400ms，减少动态时直接打开；悬停放大不超过 1.03（`.hs-thumb` 为 1.025）。

## 11. 减少动态矩阵（实现现状）

“系统”指 `prefers-reduced-motion: reduce`；“覆写”指 `<html data-motion>`。

| 机制 | 默认 | 系统减少 | `data-motion="reduce"` | 系统减少 + `data-motion="full"` |
|---|---|---|---|---|
| 用位移/缩放/错开/弹簧 token 的过渡 | 运动 | 同时长淡化 | 同时长淡化 | 运动 |
| motion.css 工具类（`data-motion-state` 门控） | 运行 | 停止 | 停止 | 运行 |
| JS 接口（`animate`、`tween`、`roll`、`flip`、`transition`、揭示、描绘、倾斜、三维自转、脚本滚动） | 运行 | 瞬时 | 瞬时 | 运行 |
| 页面脚本里分段编排的转场（如动效实验台的两段柱状图） | 运行 | 一步到位 | 一步到位；进行到一半时切换，剩下的段立即到位、待执行的段取消 | 运行 |
| L5 环境（另需未暂停；离屏时暂停） | 运行 | 停止 | 停止 | 运行 |
| 命令菜单、popover、提示框、通知的进出 | 运行 | 同时长淡化 | 同时长淡化 | 运行 |
| 开关拇指、tabs 指示条、手风琴高度与箭头 | 运行 | 直接到位（开关颜色仍渐变） | 直接到位 | 运行 |
| 对话框、抽屉进入 | 运行 | 淡入 | 淡入 | 运行 |
| 骨架屏微光（另需未暂停：加载可能无限期，循环超过 5 秒） | 运行 | 不运行 | 不运行 | 运行 |
| 文档与轮播的平滑滚动 | 平滑 | 直接跳 | 直接跳 | 平滑 |
| 跨文档视图转场 | 250ms | 不运行 | 运行，缩短为 160ms | 不运行 |
| 阅读进度条 | 跟随滚动 | 跟随 | 跟随 | 跟随 |
| 回放控制器、滑杆、拖动、平移缩放 | 读者驱动 | 读者驱动 | 读者驱动 | 读者驱动 |
| 忙碌旋转 | 0.9s 一圈 | 3.6s 一圈 | 3.6s 一圈 | 0.9s 一圈 |
| 比例条、悬停放大、开关拇指按压放大、目录 ✦ 缩放 | 运行 | 比例条瞬时，缩放为 1 | 比例条瞬时，缩放为 1 | 运行 |

实现规则：

1. 不使用全局 `animation-duration: 0.01ms !important` 一类写法；减少动态在 token 层归零位移、保留时长，`0ms` 过渡不会触发 `transitionend`。
2. WAAPI 与 rAF 动画不受 CSS 媒体查询影响，必须在 JS 中检查 `HtmlStyle.motion.allowed()`；需要响应切换时用 `HtmlStyle.motion.onChange`。
3. 等待动画结束时，用 `el.getAnimations()` 判断是否还有动画，或在取消前拿到 `finished`；不要依赖结束事件。
4. 自动开始且超过 5 秒的运动（L5）必须能被暂停，与减少动态是两个开关。

## 12. 性能规则

1. 只动 `transform` 类属性（优先独立的 `translate`、`scale`、`rotate`）与 `opacity`；共享层的过渡都显式列出属性，不用 `transition: all`。
2. 布局变化用 FLIP（`HtmlStyle.flip`）或视图转场，不直接过渡宽高；`::details-content` 的高度过渡依赖 `interpolate-size`，只在 Chromium 中生效，其余浏览器瞬时展开。
3. `filter`、`backdrop-filter`、大面积 `clip-path` 与大模糊阴影有绘制成本：页眉与视口控件的模糊是静态的，不对它们做动画。
4. 连续滚动效果优先用 CSS 滚动时间线；JS 滚动监听都用 `passive` 并以 rAF 合并。
5. 每个运动对象最多一个 rAF 循环，离屏（IntersectionObserver）或标签页隐藏（`visibilitychange`）时停止：回放控制器与三维视图已这样做；CSS 环境循环离屏时由 `hs-motion.js` 暂停（§7）。
6. `will-change` 不预设，只在实测出问题后临时加；注册自定义属性一律 `inherits: false`，且不注册主题颜色。
7. 几何测量放在 `document.fonts.ready` 之后（tabs 指示条即如此），宽度变化时重测。
8. 几百项以上的重排不做逐项动画；性能结论只来自实测，不宣称帧率。

## 13. 反模式

- 正文等脚本或滚动才出现；正文段落逐段错开淡入。
- 内容文字逐字拆分；打字机、乱码解码效果。
- 劫持滚动、平滑滚动库、文档级 mandatory snap、用纵向滚动驱动横向位移。
- 用滚动刷动 opacity 揭示高于视口的块（它会在一整屏的滚动里保持半透明）。
- 无暂停的自动循环、自转、闪烁；视差作用于含文字的元素。
- 计数器从 0 滚到终值；首次加载让比较型图表“生长”出来。
- 对 opacity 或颜色使用越界的弹簧曲线；`transition: all`。
- 动画裁掉焦点环（`clip-path`、`mask`、`overflow`）。
- 把 `animation-timeline` 写在 `animation` 简写之前（时间线被重置，静默失效）。
- 业务逻辑依赖视图转场的 `ready` / `finished`；取消动画后再等待 `finished`。
- preloader、帘幕式转场；出错时抖动输入框；高频操作用超过 400ms 的动画。

## 14. 规范边界与实现说明

1. **跨文档视图转场受 CSS at-rule 边界限制**：`@view-transition` 只能写在 `@media (prefers-reduced-motion: no-preference)` 中，无法按 HTML 属性 `data-motion-state` 门控。系统未开启减少动态而读者在页头切换为“减少动态”时，跨文档转场缩短为 `--duration-fast` 交叉淡化；系统要求减少动态时不启用。
2. **连续快速输入与方向转场**：`HtmlStyle.transition(update, opts)` 在已有视图转场运行期间收到新请求时，会直接跳过旧转场并同步执行 `update()`（不再叠加新转场），避免快速切换卡顿；传入 `{ types: ['forward'] }` 时透传给支持 `startViewTransition({ update, types })` 的浏览器。
3. **滚动叙事与物理弹簧范围**：滚动叙事当前步激活已由 `hs-motion.js` 的 `data-hs="scrolly"` 统一提供（在 `.hs-scrolly__step` 上维护 `data-active` 并派发 `hs:step` 事件）；本系统有意不内置 JS 物理弹簧积分器或距离修正时长公式，`HtmlStyle.animate` 打断时保持位置连续并从新曲线平滑过渡。
4. **离屏暂停**：`hs-motion.js` 同时监听页面加载时已存在及后续动态插入（`MutationObserver`）的环境循环元素并在离屏时暂停；未加载 `hs-motion.js` 的纯静态页仍受全局暂停与减少动态 CSS 门控。
5. **路径描绘与环境暂停按钮**：`.hs-draw` 的未描绘初态不强制绑定 `data-hs="draw"`（便于页面脚本直接控制 `data-drawn`），使用静态描绘时需配 `data-hs="draw"` 或脚本写入 `data-drawn`；模板页眉默认保持简洁，需要显式环境动效暂停按钮时在页头放置 `[data-hs-ambient-toggle]`（命令菜单始终包含该操作）。
