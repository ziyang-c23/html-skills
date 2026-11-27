# Motion 研究与取舍

研究日期：2026-11-23。目标浏览器为当前 Chrome、Safari、Firefox；交付形态为离线 `file://` 静态 HTML，脚本为经典 `defer`，运行时不依赖框架或 CDN。本文是研究与提案；采纳后的取值写在 `design-system/tokens.css`，用法见 [动效系统](../../skills/html-style/references/motion.md)，两者与本文不同之处以它们为准。

## 0. 读法

**访问状态**

| 状态 | 含义 |
|---|---|
| `fetched text` | 取得页面正文 |
| `read source` | 读取官方仓库源码、原始 Markdown 或 JSON |
| `interacted` | 在本地浏览器中操作并测量 |
| `not reachable` | 无法取得正文；只见到搜索摘要的也归入此类，不作为证据 |

没有使用 `viewed screenshot`。

**标签**

- 〔源〕：来源原文给出的事实或数值。
- 〔测〕：本地 Chromium 159 实测结果，见 §3。
- 〔建议〕：本项目的推导和建议值，不是任何来源的规定。

**取证方式**

- 主研究者与 6 个并行子任务在同一会话内完成访问。
- 以下来源由主研究者再次直接读取核对：
  - M3、Carbon、Fluent 的 token；
  - Chrome Modern Web Guidance（下称 MWG）中的滚动与动效指南；
  - Heer 项目页。
- spring 曲线由本项目脚本按官方参数计算，再回到浏览器中采样验证。

## 1. 结论摘要

1. **层级。** 动效分为六类：L0 直接操纵，L1 反馈，L2 状态，L3 场景，L4 叙事，L5 环境。L1–L3 时长由系统定义，都很短（100–400ms）。L4 尽量由读者驱动（滚动、步进）。L5 默认关闭或可暂停。
2. **时长阶梯。** 采用约 1.6 倍的模数阶梯：100 / 160 / 250 / 400 / 640 / 1000ms，环境循环为 18000ms。
   - 这与 Carbon 70–700ms、M3 50–1000ms、Fluent 50–500ms、Windows 83/167/250ms、NN/g 的 100–500ms（超过 500ms 显得拖沓）相互印证。
   - 400ms 以上只用于读者主动触发的叙事。
3. **缓动。** 共 7 条：standard、enter、exit、in-out、linear，外加 2 条由 M3 spring 参数离线生成的 `linear()`。opacity 与颜色永远不用越界曲线。
4. **中断。** 按动画类型区分：
   - 可逆状态用 CSS transition。浏览器会从当前值反向，并缩短反向时长〔测〕。
   - 一次性编排用 WAAPI，按“元素 × 通道”登记。
   - view transition 同时只能有一个，新的会使旧的立即结束〔测〕。
   - 需要携带速度的回弹只能用 JS spring。
5. **滚动。**
   - 连续映射用 CSS scroll-driven animation，以 `@supports ((animation-timeline: view()) and (animation-range: entry))` 检测。
   - 离散触发（次要内容出现、叙事步进）用 IntersectionObserver。
   - 纯装饰效果不提供 JS 回退。
   - 拒绝 scroll-jacking、改变滚动方向、文档级 mandatory snap 和平滑滚动库。
6. **View transition。** 同文档 VT 已在三引擎可用，用于场景级状态切换。跨文档 VT 在 Chromium 159 的 `file://` 页面之间可以触发〔测〕；但 Firefox 不支持，Safari 未测，只能作为不依赖 JS 的增强。
7. **数据转场。**
   - 按稳定 key 保持对象恒常。
   - 最多两段 staging：先坐标轴/尺度，再标记。
   - 无关数据集之间的切换用淡化或直接切换。
   - 需要追踪的标记默认不做 stagger。
8. **Reduced motion 不是“全部归零”。**
   - 保留颜色/透明度反馈和用户的直接操纵。
   - 空间位移、缩放、视差、自动循环和模糊变化，改为瞬时或淡化。
   - 不定进度的加载指示改为慢速或静态文字。
   - 放弃全局 `0.01ms`/`0ms !important` 写法。MWG 明确反对这种写法，而且 `0ms` transition 不会触发 `transitionend`〔测〕。
9. **性能。**
   - 只动 transform 和 opacity，包括独立的 `translate`/`scale`/`rotate`。
   - 用 CSS scroll-driven animation 代替 scroll 监听。
   - `will-change` 只在发现问题后临时使用。
   - 每页最多一个 rAF 循环，离屏或页面隐藏时停止。

## 2. 来源记录

### 2.1 设计系统 token 与平台动效规范

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| M1 | [Carbon Motion overview](https://www.carbondesignsystem.com/building-blocks/foundations/motion/overview) | fetched text | 两种风格：productive / expressive。<br>三类曲线（productive）：standard `0.2,0,0.38,0.9`、entrance `0,0,0.38,0.9`、exit `0.2,0,1,0.9`。<br>6 个时长 token：70/110/150/240/400/700ms；检查表要求微交互 90–120ms。<br>时长随距离与尺寸增长。<br>“离开但仍在附近”的元素（侧栏）用 standard 而非 exit。 | **改造**。采用风格分级、时长区间和“暂离用 standard”规则。曲线统一用 M3 家族，避免两套曲线并存。 |
| M2 | [Carbon Motion choreography](https://www.carbondesignsystem.com/building-blocks/foundations/motion/choreography) | fetched text | 表格内容 stagger 20ms，总时长控制在 500ms 内。<br>出现顺序：外壳/导航 → 静态正文 → 动态内容 → 主操作 → 数据可视化。<br>沿进入方向前进表示确认，反向表示取消。<br>运动路径沿网格，不走对角。 | **采纳**：20ms 预算、出现顺序、“反向 = 取消”。<br>不走对角只限 UI 位移；数据标记按数据位置移动。 |
| M3 | [Carbon motion `tokens.ts`](https://github.com/carbon-design-system/carbon/blob/main/packages/motion/src/tokens.ts) | read source | 曲线数组与文档一致 | 仅作核对 |
| M4 | [IBM Motion](https://github.com/IBM/motion)（`src/getDuration.js`）；生成器 ibm.github.io/motion | 源码：read source；生成器：not reachable（只有 JS 外壳） | 位移时长对距离做仿射插值：<br>• productive：100px → 90ms，1400px → 190ms；<br>• expressive：128 → 268ms；<br>• narrative：201 → 369ms。 | **改造**为距离修正规则（约 +0.1ms/px，按层级封顶），见 §5.3。 |
| M5 | m3.material.io（easing-and-duration tokens-specs、how-it-works、specs、expressive 博文） | not reachable | 只返回 “This website requires JavaScript”。搜索摘要中出现的“Web: convert springs to curves”数值未读到原文，不采用。 | 改读官方 token 源码（M6–M9）。 |
| M6 | [Compose `MotionTokens.kt`](https://raw.githubusercontent.com/androidx/androidx/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/MotionTokens.kt)（VERSION v0_103） | read source | 时长：<br>• short1–4 = 50/100/150/200ms<br>• medium1–4 = 250/300/350/400ms<br>• long1–4 = 450/500/550/600ms<br>• extra-long1–4 = 700/800/900/1000ms<br>曲线：<br>• standard `0.2,0,0,1`<br>• emphasized-decelerate `0.05,0.7,0.1,1`<br>• emphasized-accelerate `0.3,0,0.8,0.15`<br>• legacy `0.4,0,0.2,1`<br>• legacy-accelerate `0.4,0,1,1` | **采纳** standard、emphasized-decelerate、legacy、legacy-accelerate，作为 html-style 的曲线来源。 |
| M7 | Compose [`StandardMotionTokens.kt`](https://raw.githubusercontent.com/androidx/androidx/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/StandardMotionTokens.kt) / [`ExpressiveMotionTokens.kt`](https://raw.githubusercontent.com/androidx/androidx/androidx-main/compose/material3/material3/src/commonMain/kotlin/androidx/compose/material3/tokens/ExpressiveMotionTokens.kt)（v0_14_0） | read source | spatial spring：<br>• standard：ζ0.9，k 1400 / 700 / 300<br>• expressive：ζ0.6/k800、ζ0.8/k380、ζ0.8/k200<br>effects spring 一律 ζ1.0，k 3800 / 1600 / 800。 | **采纳** standard ζ0.9 和 expressive ζ0.8/k380，用来生成 `linear()`（§5.2）。<br>**不采纳** expressive fast（ζ0.6）作默认：它约有 9.5% 的过冲。 |
| M8 | [MDC-Android motion `tokens.xml`](https://raw.githubusercontent.com/material-components/material-components-android/master/lib/java/com/google/android/material/motion/res/values/tokens.xml)（Version 34.0.0） | read source | spring 数值与 M7 相同。<br>emphasized 是两段路径：`M 0,0 C 0.05, 0, 0.133333, 0.06, 0.166666, 0.4 C 0.208333, 0.82, 0.25, 1, 1, 1`。<br>本文件的 emphasized-accelerate/decelerate 为 `0.3,0,0.8,0.2` / `0.1,0.7,0.1,1`，与 Compose 不一致。 | 记录差异，取 Compose 值（MDC 的 Motion.md 与 Compose 一致，见 M9）。<br>emphasized 路径保留为可选的 `linear()`，见附录 A。 |
| M9 | [MDC-Android `docs/theming/Motion.md`](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md) | read source | “duration should increase as the area/traversal of an animation increases”。<br>spring 档位：开关这类小组件用 fast，全屏用 slow，其余用 default。<br>effects spring 用于不应过冲的颜色和透明度。<br>形状与颜色同时变化时，分别用 spatial 和 effects 两条 spring。 | **采纳**“空间/效果分离”，以及按尺寸选 fast/default/slow。 |
| M10 | [Fluent 2 Motion](https://fluent2.microsoft.design/motion) | fetched text | 大元素给更多时间。<br>linear 只用于恒速运动（如旋转）。<br>顶层导航用快速淡化，不用滑动。<br>stagger 用短偏移并逐渐缩短；非常大的组不做 stagger。<br>提供 no-motion 设置。<br>信息用 live region 传达，不靠动效。 | **采纳**全部原则。 |
| M11 | Fluent UI tokens：[`durations.ts`](https://github.com/microsoft/fluentui/blob/master/packages/tokens/src/global/durations.ts) / `curves.ts` | read source | 时长 50/100/150/200/250/300/400/500ms。<br>曲线如 decelerateMid `0,0,0,1`、accelerateMid `1,0,1,1`、easyEase `0.33,0,0.67,1`。 | 只作数值校准。<br>〔建议〕`1,0,1,1` 不用于可见时间超过 150ms 的退出，起步太突兀。 |
| M12 | Fluent react-motion presets（fluentui 仓库源码） | read source | fade 默认 200ms；collapse 退出时先淡出，再收起尺寸。 | **采纳**“退出按进入的逆序”：先淡出内容，再收高度。 |
| M13 | [Windows: Timing and easing](https://learn.microsoft.com/en-us/windows/apps/design/motion/timing-and-easing) 及 directionality & gravity 页 | fetched text | 83/167/250ms。<br>进入 `0,0,0,1`，退出 `1,0,1,1`。<br>返回导航更快，并使用减速曲线。 | 数值校准。<br>**采纳**“返回更快”。 |
| M14 | [Apple HIG: Motion](https://developer.apple.com/design/human-interface-guidelines/motion)（经官方 JSON 读取） | fetched text | 有目的地加动效。<br>动效应可选，不能是传达重要信息的唯一方式。<br>反馈动画要简短。<br>高频交互一般不加动效。<br>允许取消，不让人等待动画结束。 | **采纳** |
| M15 | SwiftUI `Animation.spring(duration:bounce:)` 文档（官方 JSON） | fetched text | 默认 duration 0.5、bounce 0（临界阻尼）；snappy 0.15、bouncy 0.3、smooth 0。 | **采纳**“时长 + 弹性”的作者心智模型。 |
| M16 | [WWDC23: Animate with springs](https://developer.apple.com/videos/play/wwdc2023/10158/) | fetched text（transcript） | 有初速度时，spring 是唯一能保持连续的动画。<br>bounce 约 0.15 显得轻快，0.3 明显，超过 0.4 要谨慎。<br>“不确定就用 bounce 0”。 | **采纳**；默认 bounce ≤ 0.2。 |
| M17 | [WWDC18: Designing Fluid Interfaces](https://developer.apple.com/videos/play/wwdc2018/803/) | fetched text（transcript，只取得前约 49/63KB） | 一切立即响应，允许持续重定向和打断。<br>进入/退出用对称路径。<br>从 100% 阻尼开始；动量手势用 80% 阻尼。 | **采纳**中断原则。 |

### 2.2 原则、研究与作品惯例

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| N1 | [NN/g: Executing UX Animations — Duration and Motion Characteristics](https://www.nngroup.com/articles/animation-duration/) | fetched text | 多数动画在 100–500ms。<br>简单反馈约 100ms；较大的屏幕变化 200–300ms。<br>到 500ms 开始“拖沓”。<br>弹层出现 300ms，消失 200–250ms。<br>越频繁的动画越短越轻。 | **采纳**为阶梯上限和退出缩短比。<br>**不采纳**文中“opacity 计算昂贵”的说法，与 P17 合成层资料相反。 |
| N2 | [NN/g: The Role of Animation and Motion in UX](https://www.nngroup.com/articles/animation-purpose-ux/) | fetched text | 合法用途：反馈、状态变化、空间隐喻、示能。<br>锚点平滑滚动能让人知道仍在同一页。 | **采纳** |
| N3 | [NN/g: Scroll-Triggered Text Animations Delay Users](https://www.nngroup.com/articles/scroll-animations/) | fetched text | 只用于次要内容，不用于正文；只触发一次。 | **采纳**。揭示只用于次要内容，正文步骤不做入场隐藏。 |
| N4 | [NN/g: Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/) | fetched text | 多数受试者至少轻度迷失；任务型用户最反感。<br>改变滚速/方向，同时文字在变，效果最差。<br>移动端更糟。<br>应保留不劫持的区段，避免改变滚动方向。 | **采纳**为反模式依据。 |
| N5 | Willenskomer, “Creating Usability with Motion: The UX in Motion Manifesto”<br>[Medium 原文](https://medium.com/ux-in-motion/creating-usability-with-motion-the-ux-in-motion-manifesto-a87a4584ddc)；UX Magazine 2022 转载（[作者页](https://uxmag.com/contributors/issara-willenskomer)） | Medium：not reachable（403）<br>转载：fetched text | 区分 realtime 与 non-realtime。<br>12 条原则：easing、offset & delay、parenting、transformation、value change、masking、overlay、cloning、obscuration、parallax、dimensionality、dolly & zoom。<br>其中只有 easing、offset & delay 源于迪士尼原则。<br>“简单的透明度淡化往往无法说明对象从哪里来”。 | **改造**：value change、masking、transformation、offset & delay、cloning 作为命名技术。<br>parallax 和 dimensionality 受限使用。 |
| N6 | [Twelve basic principles of animation（Wikipedia）](https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation) | fetched text（二手；原著 Thomas & Johnston 1981 未读） | 12 条迪士尼原则 | **改造**：只取 slow in/out、staging、follow-through/overlap、timing。<br>squash 和 exaggeration 不用于阅读型界面。 |
| N7 | [Val Head: Including Animation In Your Design System](https://www.smashingmagazine.com/2019/02/animation-design-system/) | fetched text | 原则要配实现细节。<br>三条曲线即可：自定义的 ease-out、ease-in、ease-in-out。<br>时长随复杂度和尺寸变化，也可随视口变化。<br>命名效果库要尽量小。 | **改造**：曲线收敛为 7 条，并按用途命名。 |
| N8 | [Val Head: Designing With Reduced Motion For Motion Sensitivities](https://www.smashingmagazine.com/2020/09/design-reduced-motion-sensitivities/) | fetched text | 触发源：大幅缩放、旋转、视差。颜色淡化、透明度、小幅缩放不太可能有问题。<br>可以只换属性（transform → opacity），保留时序。<br>视差和夸张的平滑滚动应大幅减少或移除。<br>动效多的站点提供开关，初值取系统设置。 | **采纳** |
| N9 | [Val Head: Designing Safer Web Animation For Motion Sensitivity（A List Apart）](https://alistapart.com/article/designing-safer-web-animation-for-motion-sensitivity/) | fetched text | 三个因素：运动的相对尺寸、方向与速度是否匹配、移动距离。 | **采纳**为 reduced-motion 风险分级依据。 |
| N10 | Rachel Nabors：[Communicating Animation（ALA）](https://alistapart.com/article/communicating-animation/)、[Patterns and Purpose（ALA，Animation at Work 节选）](https://alistapart.com/article/patterns-and-purpose/)；个人站 rachelnabors.com | ALA 两篇：fetched text<br>个人站：not reachable（证书错误） | 时长阶梯可以像模数字阶。<br>200–300ms 是主力；人移动视线需要 70–700ms。<br>人发起的动作用 ease-out，系统反应用 ease-in。<br>判断是否装饰：问“用户能从这个动画学到什么？” | **采纳**模数阶梯和装饰判定问题。 |
| N11 | Heer & Robertson 2007, “Animated Transitions in Statistical Data Graphics”<br>[项目页](https://vis-ucb-maneesh.stanford.edu/papers/animated_transitions/)；PDF：[UW](https://idl.cs.washington.edu/files/2007-AnimatedTransitions-InfoVis.pdf)、项目页 PDF | 项目页：fetched text（摘要与 staging 示例）<br>PDF：not reachable（UW 连接被关闭；项目页 PDF 取回的是二进制，经文本转换后损坏、无法解析；vis.stanford.edu 返回 404） | 两个受控实验表明，动画转场能显著改善图形感知。<br>staging 示例：散点 → 点图（先移动 x 并更新坐标轴）→ 条形。<br>设计原则来自子任务读取的二手课程讲义（URL 未保留），与作者 UW CSE512 讲义的搜索摘要一致：转场中保持图形有效、映射一致、减少遮挡、优先简单转场、复杂转场分段、slow-in/slow-out。 | **采纳**对象恒常、两段 staging、简单优先。<br>原文未能直读，不引用其中的具体时长。 |
| N12 | [Bostock: Object Constancy](https://bost.ocks.org/mike/constancy/) | fetched text | 用 key 函数让元素在转场中可被追踪：靠前注意阶段的运动感知，而不是逐个读标签。<br>无关数据集之间用淡化或直接切换。<br>按索引 join 会误导。 | **采纳** |
| N13 | [d3-transition](https://d3js.org/d3-transition) | fetched text | 默认 duration 250ms、easeCubic（in-out）、delay 0。<br>同名的新转场在开始时打断旧转场。<br>按元素设置 delay 有助于感知重排。 | **采纳**中断语义；stagger 规则见 N14。 |
| N14 | [Rodrigues et al. 2024, Comparative Evaluation of Animated Scatter Plot Transitions（arXiv:2401.04692）](https://arxiv.org/abs/2401.04692) | fetched text（读取前约 57%） | 引用 Chevalier 等：stagger 对多目标追踪的影响 “negligible, or even negative”。 | **改造**：需要追踪的数据标记默认不 stagger；排序时可选 ≤10ms/项。 |
| N15 | [NumberFlow](https://number-flow.barvian.me/)（文档与 `lite.ts` 源码） | fetched text + read source | 默认 transform 900ms、opacity 450ms；`trend` 控制数字滚动方向。<br>可访问性：用 ElementInternals 把完整值设为可访问名称，非当前数字设为 inert。<br>以下情况不播放动画：不支持 `mod()`/`linear()`/`@property`，页面不可见，或用户选择 reduce。<br>不支持非拉丁数字与 RTL。 | **改造**：数值滚动只是装饰层，真实值始终在文本或名称中。中文场景需另行处理。 |
| N16 | [Awwwards evaluation system](https://www.awwwards.com/about-evaluation/) | fetched text | Design 40%、Usability 30%、Creativity 20%、Content 10%；动效不单列。 | 背景参考 |
| N17 | [Codrops: Joffrey Spitzer Portfolio（2026-02-18）](https://tympanus.net/codrops/2026/02/18/joffrey-spitzer-portfolio-a-minimalist-astro-gsap-build-with-reveals-flip-transitions-and-subtle-motion/) | fetched text | 技术栈：Lenis + Three.js + Swup。<br>标题逐字：1s expo.out，stagger 0.01s。<br>段落逐行：0.9s，stagger 0.04s。<br>画廊：0.8s，stagger 0.1s。<br>离开页面时反向播放；共享元素用 Flip。<br>文中没有可访问性讨论。 | **不采纳**其时长和逐字拆分。<br>**采纳**“离开 = 进入逆放”的编排思路。 |
| N18 | [Codrops: Animating with Agents（2026-10-26）](https://tympanus.net/codrops/2026/10/26/animating-agents-gsap-animaxxing/) | fetched text | 风格预设：Press 0.3–0.5s，无过冲，退出快于进入。<br>稳健性：<br>• JS 慢或被阻止时，内容在短期限后仍显示；<br>• 字体加载后再拆分；宽度会变的词预留空间；<br>• 返回键跳过 outro；outro 卡住就放弃；第二次点击被忽略。<br>可访问性：<br>• reduce 时 hero 直接静止；<br>• 循环有暂停按钮，离屏时暂停；<br>• hover 效果都有对应的 focus 效果。<br>删去了 smooth scroll、scrubbed video 和 preloader。 | **采纳**稳健性规则。<br>**不采纳**文中仍在使用的逐字拆分。 |

### 2.3 Web 平台 API

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| P1 | [MDN Scroll-driven animations](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Scroll-driven_animations)，以及 `animation-timeline`、`animation-duration`、timeline range names 参考页（mdn/content 原始 Markdown） | fetched text / read source | `animation` 简写会重置 `animation-timeline`，必须写在其后。<br>时长 `auto` 会填满整条时间线；MDN 提示 Firefox 曾需要写 `1ms`。<br>说明了 `entry` 与 `cover`/`contain` 的等价关系。<br>元素与容器同高时，动画区间为 0px。 | **采纳**声明顺序与范围语义。<br>`auto` 与 `1ms` 的差异见 T2。 |
| P2 | [Chrome: Scroll-driven animations](https://developer.chrome.com/docs/css-ui/scroll-driven-animations?hl=en) | fetched text | 支持：Chrome 115、Firefox 159、Safari 26。<br>绝对定位元素沿包含块链查找最近的滚动容器。<br>`view()` 不能指定滚动容器。<br>范围基于未变换的主盒。<br>动画元素与被追踪的 subject 可以不是同一个元素。<br>`timeline-scope` 让兄弟元素引用命名时间线。 | **采纳** |
| P3 | [Chrome: scroll animation performance case study](https://developer.chrome.com/blog/scroll-animation-performance-case-study) | fetched text | CSS 版本完全不受主线程重负载影响。 | **采纳**：连续滚动映射优先用 CSS。 |
| P4 | [scroll-driven-animations.style](https://scroll-driven-animations.style/) | fetched text | 提供范围可视化工具。<br>Baseline newly available（Firefox 159，2026-10）。<br>横向 pin 演示：<br>• 500vh 区段，区段本身 `overflow: visible`；<br>• 内层 `position: sticky`；<br>• `translateX(calc(-100% + 100vw))`；<br>• `animation-range: contain 0% contain 100%`。 | **改造**：只借用 sticky 与范围写法。<br>**不采纳**用纵向滚动驱动横向位移。 |
| P5 | Chrome Modern Web Guidance（[源仓库](https://github.com/GoogleChrome/modern-web-guidance-src)、[发布页](https://developer.chrome.com/docs/modern-web-guidance/)）：[scrollytelling](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-behaviors/scrollytelling/guide.md)、[scroll-entry-exit-effects](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-behaviors/scroll-entry-exit-effects/guide.md)、[parallax-scroll-effects](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-behaviors/parallax-scroll-effects/guide.md) | read source（主研究者直接读取） | 必须用 `@supports ((animation-timeline: view()) and (animation-range: entry))` 过滤只部分实现的浏览器。<br>不要用 scroll-timeline polyfill。<br>纯装饰效果不提供回退。<br>回退方式：连续效果用 scroll 监听，view 类效果用 101 级 threshold 的 IntersectionObserver。<br>由 JS 先加 class 再隐藏元素，这样脚本不运行时内容仍可见。<br>JS 回退也要自行检查 reduced motion。 | **采纳**为滚动策略骨架。 |
| P6 | MWG [motion](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-behaviors/motion/guide.md) | read source（主研究者直接读取） | 只动 opacity 和 transform（含独立 transform 属性）。<br>clip-path/mask 会裁掉元素自身的焦点框。<br>自动开始、持续超过 5 秒的运动需要可见的暂停控件，reduced motion 不能替代它。<br>标签在“暂停/播放”之间切换时，不要再设 `aria-pressed`。<br>**不要全局设 `animation-duration: 0.01ms`**；保留颜色类非运动过渡。<br>完全移除的动画用 `no-preference` 包裹，只调参数的用 `reduce`。<br>减少动态时 `animationend`/`transitionend` 可能不触发，应改为检查 `getAnimations()` 是否为空。 | **采纳**。这直接否定了全局 reduce 写法。 |
| P7 | MWG [physics-based-easing](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-behaviors/physics-based-easing/guide.md) | read source（主研究者直接读取） | `linear()` 必须配显式时长。<br>越界（弹性）曲线不要用于 opacity。<br>先写 `ease-out` 作回退，再写 `linear()`。 | **采纳** |
| P8 | MWG [same-document-transitions](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/same-document-transitions)、[group-element-transitions](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/group-element-transitions)、[cross-document-transitions](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/cross-document-transitions)、[dynamic-sibling-animations](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/dynamic-sibling-animations)、[dynamic-sort](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/dynamic-sort) | read source（子任务） | VT 不管理焦点，应在 `finished` 之后移动焦点。<br>只给主要内容命名。<br>有运行中动画的元素不要参与转场，否则看起来像暂停。<br>列表重排时设 `::view-transition{pointer-events:none}` 和 `:root{view-transition-name:none}`。<br>`@view-transition` 放进 `no-preference`。<br>`sibling-index()` stagger 用字面量时间做 `@supports` 检测，`@supports` 里不能用 `var()`。<br>超过“几百项”的重排跳过转场。 | **采纳** |
| P9 | [Chrome: Same-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/same-document?hl=en) | fetched text（约 49/55KB） | 同一时间只允许一个 VT，新的会使旧的跳到结尾；重名会跳过转场。<br>update 回调期间页面冻结，网络请求要提前完成。<br>group 动画宽高会每帧 layout。<br>共享轴示例：旧视图 90ms `0.4,0,1,1` 淡出，加 300ms `0.4,0,0.2,1` 的 30px 位移；新视图 210ms `0,0,0.2,1`、延迟 90ms 淡入。<br>reduced motion 不等于不要动画，应换成更轻的动画。<br>支持 types。 | **采纳**；30px 作为场景位移上限的参考。 |
| P10 | [Chrome: Cross-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document?hl=en) | fetched text | 必须同源，且两页都 opt-in。<br>地址栏、书签、刷新不触发。<br>Chrome 中超过 4 秒会跳过。<br>`pagereveal` 监听必须放在 head 的经典同步脚本里（不能 defer）。<br>types 不会自动跨页传递。 | **改造**：只用 CSS 层的 `@view-transition`，不依赖 `pagereveal`。 |
| P11 | [MDN View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API)，以及 Using 指南、`skipTransition()` | fetched text | 文档 hidden 时整体跳过。<br>旧快照是静态图，新视图是活 DOM。<br>重名会使 `ready` reject。<br>`match-element` 自动命名。<br>`skipTransition()` 只跳过动画，不跳过 DOM 更新。 | **采纳** |
| P12 | [MDN: Using the Web Animations API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API/Using_the_Web_Animations_API)，以及 `Element.animate`、`commitStyles`、`persist`、`updatePlaybackRate` | fetched text | WAAPI 默认 easing 是 linear。<br>cancel 时 `finished` 会 reject。<br>不推荐无限期 `fill: forwards`，应改用 `commitStyles()`。<br>scroll timeline 与 CSS 控制的动画不会被自动移除。<br>`updatePlaybackRate` 异步生效。 | **采纳**为可取消的编排层。 |
| P13 | [Chrome: CSS linear() easing](https://developer.chrome.com/docs/css-ui/css-linear-easing-function?hl=en)；[linear-easing-generator 源码](https://github.com/jakearchibald/linear-easing-generator) | fetched text / read source（生成器页面只有 UI，改读源码） | 支持：Chrome 113、Firefox 112、Safari 17.2。<br>生成器默认 spring：mass 1、stiffness 100、damping 10，用 Ramer–Douglas–Peucker 简化。 | **改造**：本项目用同类方法（解析解 + RDP）离线生成 token，见 §5.2 与附录 A。 |
| P14 | [MDN `@property`](https://developer.mozilla.org/en-US/docs/Web/CSS/@property)；[web.dev: @property performance](https://web.dev/blog/at-property-performance) | fetched text | `inherits: false` 的注册属性明显更快。<br>自定义属性的动画（注册与否）都在主线程上运行。 | **改造**：只用于小面积的数值、进度、渐变角，不替代大图层的 transform。 |
| P15 | MDN：`@starting-style`、`transition-behavior`、`overlay`、`::details-content`、`interpolate-size`、`overflow` | fetched text | `@starting-style` 只作用于 transition，须写在原规则之后。<br>顶层元素退出需要 `display` 与 `overlay` 的 `allow-discrete`，而 `overlay` 仅 Chromium 支持。<br>`interpolate-size` 不能默认全站开启，需写在 `:root`，且仅 Chromium 支持。<br>`overflow: hidden` 会成为 view timeline 的最近滚动容器；装饰性裁切改用 `clip`。 | **采纳**。`interpolate-size` 只作 Chromium 增强。 |
| P16 | [Paul Lewis: FLIP Your Animations](https://aerotwist.com/blog/flip-your-animations/) | fetched text | First / Last / Invert / Play。<br>交互后约 100ms 内可做准备计算。<br>不要在动画中途重新测量。<br>内容可能变形。 | **采纳**：在大列表或需要可中断的重排中，用 FLIP 代替 VT。 |
| P17 | web.dev：[animations-guide](https://web.dev/articles/animations-guide)、[animations-overview](https://web.dev/articles/animations-overview)、[stick-to-compositor-only-properties](https://web.dev/articles/stick-to-compositor-only-properties-and-manage-layer-count) | fetched text | 现代浏览器只能廉价地动画 transform 与 opacity。<br>避免触发 layout/paint 的属性；blur 类效果绘制慢。<br>每个层都占内存，不要无谓提升。<br>`will-change` 只在发现问题时使用。 | **采纳** |
| P18 | [Chrome: Hardware-accelerated animation capabilities](https://developer.chrome.com/blog/hardware-accelerated-animations)（2021） | fetched text | 默认硬件加速的只有 opacity、filter、transform；background-color、clip-path 当时“即将加入”。<br>Chromium 89 起 SVG 动画硬件加速。 | **改造**：clip-path 是否已合成未能核实，按绘制成本对待。 |
| P19 | [MDN `will-change`](https://developer.mozilla.org/en-US/docs/Web/CSS/will-change) | fetched text | 最后手段；用脚本开关；不要放在 body 上；会预先建立层叠上下文。 | **采纳** |
| P20 | CSS animation triggers：MDN [`timeline-trigger`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/timeline-trigger) / [`animation-trigger`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/animation-trigger)、BCD、webstatus.dev | fetched text | 滚动触发（不是滚动刷动）的动画。<br>动作：play-once / play / play-forwards / play-backwards / pause / reset。<br>触发名是全局的，需要 `trigger-scope`。<br>只有 Chrome 146 支持（实验性）。 | **不采纳**作核心机制，将来可作 Chromium 增强。 |
| P21 | [webstatus.dev](https://webstatus.dev/)、[MDN browser-compat-data](https://github.com/mdn/browser-compat-data)（2026-11-23 读取） | read source（JSON） | 见 §3.2 支持矩阵。 | 采纳为支持依据。 |
| P22 | [W3C CSS Transitions Level 1](https://www.w3.org/TR/css-transitions-1/) | fetched text（截断于 §3.1 之前） | 反向缩短因子（reversing shortening factor）只见于搜索摘要。 | 以本地实测 T5 代替。 |

### 2.4 库与生态（只学概念，不进运行时）

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| R1 | GSAP 文档：[ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/)、matchMedia、SplitText、许可页 | not reachable（返回机器人验证页） | — | 改读 R2 |
| R2 | [GSAP GitHub](https://github.com/greensock/GSAP)：README、`types/scroll-trigger.d.ts`、`types/split-text.d.ts`、`src/SplitText.ts`（v3.15.1）；[greensock/gsap-skills](https://github.com/greensock/gsap-skills) | read source | 已免费（含 SplitText），但仍是专有的“no charge”许可。<br>ScrollTrigger：<br>• start/end 写法为“触发元素边 视口边”；<br>• scrub 的数值是追赶秒数；pinSpacing 负责补位；<br>• containerAnimation 不能 pin/snap，且须 `ease: none`；<br>• resize 后 200ms 防抖再 refresh；<br>• scrub 与 toggleActions 同时存在时 scrub 优先。<br>SplitText：<br>• 默认在父元素设 `aria-label`，子块设 `aria-hidden`；<br>• 字体加载或宽度变化时重新拆分；<br>• 用 `Intl.Segmenter` 切分字素。 | **不采纳**运行时依赖。<br>**改造**：<br>• 沿用其范围语汇；<br>• pin 换成 sticky；<br>• snap 换成原生 scroll-snap，只用于画廊；<br>• 字体就绪后再测量。 |
| R3 | [Webflow: GSAP becomes free](https://webflow.com/blog/gsap-becomes-free) | fetched text | 标准许可扩展到商业用途。 | 背景 |
| R4 | [Motion（motion.dev）](https://motion.dev/) 的 spring / css / scroll / inView / accessibility 文档；`motion-dom` 中的 spring.ts 源码 | fetched text + read source | 以 `visualDuration` + `bounce` 设定 spring。<br>文档默认值与源码不一致：bounce 0.25 vs 0.3，stiffness 1 vs 100。<br>`spring().toString()` 输出 CSS 时长加 `linear()`。<br>scroll() 尽量用 ScrollTimeline，pin 交给 sticky。<br>inView 基于 IO，默认只触发一次。<br>`reducedMotion="user"` 关闭 transform/layout 动画，保留 opacity 与背景色。 | **不采纳**依赖。<br>**采纳**它的 reduce 策略和“默认一次、离开即暂停”。 |
| R5 | [Lenis README](https://github.com/darkroomengineering/lenis) | fetched text | 基于原生滚动，默认 lerp 0.1。<br>锚点需 `anchors: true`。<br>不支持 CSS scroll-snap。<br>Safari 上限 60fps，低电量模式 30fps；在 iframe 上失效；嵌套滚动需要额外配置。<br>默认尊重 reduced motion。<br>项目宣言称真正目的是同步 WebGL 与 DOM。 | **不采纳**：html-style 没有 WebGL 同步需求，原生滚动加 CSS SDA 已能覆盖。 |
| R6 | [Scrollama](https://github.com/russellsamora/scrollama) | read source | 提供 step 的 enter/exit/progress 回调；pin 交给 CSS sticky。 | **改造**：步骤少时用原生 IO 实现。 |
| R7 | [three.js Responsive Design](https://threejs.org/manual/#en/responsive) | fetched text | 显示尺寸与绘图缓冲区分离。 | 沿用此前结论。 |

### 2.5 运动无障碍

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| A1 | [WCAG 2.2 Understanding 2.3.3 Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html) | fetched text | 由交互触发的运动动画应能关闭，除非是必要的。<br>“运动”的定义原本不含颜色、模糊、透明度变化，但同页勘误改为不排除 blurring。<br>滚动本身是必要的，并由用户控制；视差常属非必要。 | **采纳**；动画模糊按运动处理。 |
| A2 | [2.2.2 Pause, Stop, Hide](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html) | fetched text | 自动开始、持续超过 5 秒、与其他内容并列的运动，需要暂停/停止/隐藏机制。<br>聚焦、悬停、滚入视口也算“自动开始”。<br>只在聚焦时暂停不算机制。<br>建议提供一个统一控制。 | **采纳**；提供全局暂停开关。 |
| A3 | [2.3.1 Three Flashes or Below Threshold](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) | fetched text | 任意 1 秒内闪烁不超过 3 次，或低于面积阈值。 | **采纳**：任何偏好下都不做闪烁。 |
| A4 | [Technique C39](https://www.w3.org/WAI/WCAG22/Techniques/css/C39) | fetched text | 测试步骤：开启 reduce → 判断动画是否必要 → 非必要的须被抑制。<br>也可以先写静态样式，再在 no-preference 中加动画。 | **采纳** |
| A5 | [web.dev: prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion) | fetched text（服务器返回中文机翻） | 可以用 `media` 只为 no-preference 加载动画样式表；用 `<picture>` 切换动图与静图。<br>JS 动画要监听 change 事件。<br>强制用户样式表的 1ms 技巧停不了 WAAPI。 | **采纳** |
| A6 | [Tatiana Mac: no-motion-first](https://www.tatianamac.com/posts/prefers-reduced-motion) | fetched text | no-preference 是“未经同意”的模型；动画应是增强，而不是理解的前提。 | **采纳** no-motion-first 写法（用 `no-preference` 包裹）。 |
| A7 | [WebKit: Responsive Design for Motion](https://webkit.org/blog/7551/responsive-design-for-motion/) | fetched text | 触发类型：<br>• 缩放/变焦（含效果类似的模糊）；<br>• 旋转与漩涡；<br>• 多速度或多方向运动；<br>• 维度或平面切换；<br>• 文字块附近持续的周边运动。<br>“不要减得太多”：只移除已知的触发源。 | **采纳**为矩阵行。 |
| A8 | [Apple HIG: Accessibility（Motion 部分）](https://developer.apple.com/design/human-interface-guidelines/accessibility) | fetched text | Reduce Motion 时：<br>• 收紧 spring，减少回弹；<br>• 动画直接跟随手势；<br>• 避免 z 轴深度动画；<br>• x/y/z 位移改为淡化；<br>• 避免进出模糊。 | **采纳** |
| A9 | [MDN prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion) | fetched text | reduce 意味着移除、减少或替换运动。<br>大物体的缩放/平移是前庭触发源。<br>示例把缩放脉冲换成溶解。 | **采纳** |
| A10 | [Michelle Barker: Respecting Users' Motion Preferences](https://www.smashingmagazine.com/2021/10/respecting-users-motion-preferences/) | fetched text | reduced motion 不等于无动效；几像素的小箭头位移不太可能有问题。<br>一刀切的 `none !important` 难以定制，颜色突变可能更刺眼。<br>建议提供站内开关。 | **采纳** |
| A11 | [Andy Bell: modern-css-reset](https://github.com/Andy-set-studio/modern-css-reset) | read source | 原版 reset 中有 `0.01ms !important` 片段，2023 年的新版已删除该段。 | **不采纳**（与 P6 一致）。 |
| A12 | [Eric Bailey: Paint the Picture, Not the Frame（ALA）](https://alistapart.com/article/paint-the-picture-not-the-frame/) | fetched text | 改变滚动行为，核心是同意问题。<br>scrollytelling 与 scrolljacking 是两回事。<br>“返回顶部”要尊重 reduce，并移动焦点。 | **采纳** |
| A13 | Eric Bailey, “Revisiting prefers-reduced-motion”（css-tricks.com） | not reachable（机器人验证页） | 只见于 A10 的转引。 | 不作直接依据。 |
| A14 | [Adrian Roselli: You Know What? Just Don't Split Words into Letters](https://adrianroselli.com/2026/02/you-know-what-just-dont-split-words-into-letters.html) | fetched text | generic 角色不允许 aria-label；aria-label 可能不被翻译。<br>SplitText 在多数读屏组合下失败，只有 NVDA/Firefox 与 TalkBack/Chrome 正常。 | **采纳**：内容文字禁止逐字拆分。 |
| A15 | [Val Head: Animating variable fonts with CSS](https://valhead.com/2020/11/15/animating-variable-fonts-with-css/) | fetched text | `font-variation-settings` 可以动画，但不能硬件加速，会引起重绘；生产中要谨慎。 | **改造**：只用于短的展示标题，预留宽度；reduce 时静止。 |

### 2.6 不可达汇总

| 来源 | 原因 | 替代 |
|---|---|---|
| m3.material.io（4 个页面） | 页面只返回 JS 提示 | Compose 与 MDC 源码（M6–M9） |
| medium.com：UX in Motion 原文、“Disney is Dead” | 403 | UX Magazine 转载 |
| rachelnabors.com | 证书错误 | ALA 文章 |
| ibm.github.io/motion | 只有 JS 外壳 | IBM/motion 源码 |
| gsap.com（文档与许可页） | 机器人验证 | GitHub 源码 |
| css-tricks.com | 机器人验证 | A10 转引 |
| Heer & Robertson 原文 PDF | 连接关闭 / 404 / 二进制损坏 | 项目页摘要 + 二手讲义 |
| semanticscholar.org | 空响应 202 | — |
| W3C css-transitions-1 §3.1 | 抓取在该节之前截断 | 实测 T5 |
| WWDC18 transcript 后约 23% | 只取得部分 | 已读部分 |
| Chrome 滚动触发动画博客 | 只取得机器翻译版 | MDN 与 BCD |

## 3. 本地实测（Chromium 159，headless）

**环境**

- Playwright 驱动 HeadlessChrome 159.0.8154.6，运行于 Linux 环境。
- 视口 1000×800。
- 除 T4 中的 http 对照外，所有夹具都以 `file://` 打开。
- 夹具与测量脚本不随仓库发布；复测时按下表各项的描述重建夹具即可。

**未覆盖**

- Safari、Firefox；
- 真实设备与 GPU 帧时间；
- 读屏软件。

### 3.1 结果

| # | 项目 | 方法 | 结果 | 对 html-style 的含义 |
|---|---|---|---|---|
| T1 | 特性检测 | `CSS.supports` 与 API 探测 | 支持：<br>• scroll-driven：`animation-timeline: view()/scroll()`、`animation-range`、命名 `timeline-scope`；<br>• 触发与 VT：`animation-trigger`/`timeline-trigger`、VT 的 name/class/`match-element`/group、`Element.startViewTransition`、`document.activeViewTransition`、`pagereveal`/`pageswap`；<br>• 时间线与属性：`ScrollTimeline`/`ViewTimeline`、`@starting-style`、`registerProperty`；<br>• 缓动与尺寸：`linear()`、`allow-discrete`、`overlay`、`interpolate-size`、`calc-size()`、`sibling-index()`/`sibling-count()`；<br>• 其他：`scroll-target-group`、`::details-content`、`:target-current`、`moveBefore`、`ariaNotify`、`CSS.highlights`、`scrollend`、`Intl.Segmenter`。<br>不支持：`timeline-scope: all`。<br>其他：`self.origin` 为 `"null"`，`isSecureContext` 为 true。 | Chromium 可作为全部增强的上限。<br>其余引擎以 §3.2 为准。 |
| T2 | 滚动驱动范围 | 6 个 200px 方块并排，在不同 scrollY 读取 opacity | 进入 100px 时（scrollY 500）：<br>• `entry 0% entry 100%` 为 0.5；不写时长、写 `1ms`、写 `auto` 三者一致；<br>• 完整 `cover` 为 0.1（cover 长度 1000px），`auto` 与 `1ms` 一致；<br>• `animation-timeline` 写在简写之前：任何位置都是 1（时间线被重置，静默失效）。<br>2400px 高的元素：<br>• `entry 0% entry 100%` 进入 300px 时为 0.375（= 300/800，entry 长度等于滚动容器高度）；<br>• `entry 0% entry 240px` 进入 300px 时为 1；<br>• `cover 0% cover 10%` 进入 300px 时为 0.938。<br>`scroll(root)` 进度条在 500/5400 处 scaleX = 0.0926。 | 声明顺序必须正确。<br>`auto` 即可（Chromium 中 `1ms` 无差异）。<br>不要用滚动刷动 opacity 来揭示高块：它会在整整一屏的滚动距离里保持半透明。 |
| T3 | 同文档 VT（`file://`） | `startViewTransition` 各种情况 | 可用。UA 默认的 group、新旧淡化、plus-lighter 动画都是 250ms（effect 层 easing 报告为 linear，未检查关键帧级 easing）。<br>转场期间 `activeViewTransition` 与 `:active-view-transition` 为真。<br>重名：`ready` 以 InvalidStateError reject，`updateCallbackDone` resolve 且 DOM 已更新，`finished` resolve。<br>`skipTransition()`：`ready` 以 AbortError reject，DOM 已更新。<br>运行中再启动第二个 VT：第一个的 `finished` 在 0ms 内 resolve（被推到结尾）。<br>`types: ['forward']` 能被 `:active-view-transition-type(forward)` 匹配。<br>VT 不改变焦点。<br>update 回调抛错：`updateCallbackDone` 与 `ready` 都 reject。 | 业务逻辑只等 `updateCallbackDone`。<br>快速连续输入时不要每次都发起 VT。<br>焦点必须自行管理。 |
| T4 | 跨文档 VT | A → B 链接导航，监听 `pageswap`/`pagereveal` | `file://` 下两端的 `viewTransition` 都非空（origin 为 `"null"`）。<br>http://127.0.0.1 对照组结果相同。 | Chromium 中离线页面集合可用纯 CSS 跨页转场。<br>Safari 与 Firefox 未测。 |
| T5 | transition 反向 | 1000ms linear 位移，300ms 时撤销 | 新反向 transition 时长 283ms（与已走过的比例相当）。 | 可逆状态交给 CSS transition，自动得到连续反向。 |
| T6 | 结束事件 | 0ms 与 0.01ms 的 transition/animation | transition：0ms 不产生 CSSTransition，也不触发 `transitionend`；0.01ms 触发。<br>animation：0s 与 0.01ms 都触发 `animationstart`/`animationend`。 | 全局 reduce 写法（`transition-duration:0ms!important`）会让等待 `transitionend` 的代码挂起。 |
| T7 | WAAPI 中断 | cancel / reverse / commitStyles | 默认 easing 为 linear。<br>cancel 前取得的 `finished` 以 AbortError reject。<br>**cancel 后再读取 `finished` 会得到一个新的 pending promise，等待它会永远挂起。**<br>暂停在 300ms 时 `reverse()`：currentTime 保持 300，位置 30px，没有跳变。<br>`commitStyles()` 后 cancel，内联 `translateX(50px)` 被保留。 | 先取 promise 再 cancel。<br>用 commitStyles 持久化终态。 |
| T8 | `linear()` spring 精度 | 用 `--ease-spring-expressive` 跑 1000ms，在 12 个时刻采样并与解析解比较 | 最大偏差约 0.0012（例如 618ms：1.0141 vs 1.0152）。 | token 在 0.5% 误差内复现了 spring。 |
| T9 | 偏好变化 | `emulateMedia` 切换 reduce | `matchMedia(...).change` 依次触发 true、false。 | 运行时监听可用。 |
| T10 | `scrollend` | 平滑滚动 3000px | 约 937ms 后触发。 | TOC 点击后可用它恢复 scrollspy（见交互文档）。 |

### 3.2 支持矩阵（Chrome / Safari / Firefox 首个稳定版）

数据来自 MDN BCD 与 webstatus.dev，2026-11-23 读取（子任务 B）。Chromium 159 一列为本地实测。

| 能力 | Chrome | Safari | Firefox | Chromium 159〔测〕 |
|---|---|---|---|---|
| Scroll-driven animations（CSS + `ScrollTimeline`/`ViewTimeline`） | 115 | 26 | 159 | ✓ |
| `animation-range` / 命名 `timeline-scope` | 115 / 116 | 26 / 26 | 159 / 159 | ✓ / ✓ |
| `timeline-scope: all` | 需 flag | 26 | 159 | ✗ |
| 滚动触发动画（`timeline-trigger`） | 146（实验） | — | — | ✓ |
| 同文档 VT | 111 | 18 | 144 | ✓ |
| 跨文档 VT（`@view-transition`） | 126 | 18.2 | 仅 preview | ✓（`file://` 亦可） |
| `view-transition-class` / types / `match-element` | 125 / 125 / 137 | 18.2 / 18.2 / 18.4 | 144 / 147 / 144 | ✓ |
| 嵌套 group / 元素级 VT | 140 / 147 | — | — | ✓ |
| `linear()` | 113 | 17.2 | 112 | ✓ |
| `@property` | 85 | 16.4 | 128 | ✓ |
| `@starting-style` / `transition-behavior` | 117 / 117 | 17.5 / 17.4 | 129 / 129 | ✓ |
| `overlay` | 117 | — | — | ✓ |
| `interpolate-size` / `calc-size()` | 129 | preview | — | ✓ |
| `::details-content` | 131 | 18.4 | 143 | ✓ |
| `scrollend` | 114 | 26.2 | 109 | ✓ |
| `content-visibility` | 108 | 26 | 130 | ✓ |
| `text-wrap: balance` | 114 | 17.5 | 121 | ✓ |
| `prefers-reduced-motion` | 74 | 10.1 | 63 | ✓ |
| `animation-composition` | 112 | 16 | 115 | ✓ |
| `sibling-index()` / `sibling-count()` | 138 | 26.2 | 154（WPT 0.36） | ✓ |

## 4. 跨系统数值对照

| 用途 | Carbon | M3 | Fluent | Windows | NN/g | 其他 | html-style〔建议〕 |
|---|---|---|---|---|---|---|---|
| 微反馈 | 70 / 110（检查表 90–120） | 50–150 | 50–150 | 83 | 约 100 | Nabors：200–300 为主力 | 100 |
| 悬停、小淡化、状态退出 | 110–150 | 150 | 150 | 167 | — | MDC snackbar 退出 75 | 160 |
| 组件状态 | 150–240 | 200–300 | 200–250 | 250 | 200–300 | D3 默认 250；VT UA 默认 250〔测〕 | 250 |
| 大展开 / 场景 | 400 | 400–500 | 300–500 | — | 400“很慢”，500“拖沓” | Chrome VT 示例 300 | 400 |
| 叙事 / 背景变暗 | 700 | 600–1000 | — | — | — | Heer 引 Robertson 等的约 1s（仅二手） | 每段 640；单次连续 ≤ 1000 |
| 进入 / 退出不对称 | 暂离用 standard | — | fade 默认对称 | 返回更快 | 出现 300 / 消失 200–250 | Codrops N18：退出更快 | 退出降一级 |

## 5. Motion token 提案〔建议〕

### 5.1 时长

| token | 值 | 级别 | 用途 |
|---|---:|---|---|
| `--duration-feedback` | 100ms | L1 | press/active、复制成功图标、复选框勾选 |
| `--duration-fast` | 160ms | L1 / L2 退出 | hover 色调、下划线、tooltip 淡入淡出、L2 的退出 |
| `--duration-state` | 250ms | L2 | disclosure、tab 指示条、popover/toast 进入、校验信息出现 |
| `--duration-scene` | 400ms | L3 | view transition、lightbox、共享元素、列表重排、面板切换 |
| `--duration-narrative` | 640ms | L4 | 数据转场的单段、单段 SVG 路径、步进叙事的一步 |
| `--duration-story` | 1000ms | L4 上限 | 一次不间断程序化序列的总时长上限 |
| `--duration-ambient` | 18000ms | L5 | 环境循环周期（不少于 8s） |
| `--duration-spring-fast` | 225ms | L2 | 开关钮、小浮层定位（ζ0.9，k1400） |
| `--duration-spring` | 320ms | L2 | 抽屉、拖放落位（ζ0.9，k700） |
| `--duration-spring-slow` | 485ms | L3 | 大面板（ζ0.9，k300） |
| `--duration-spring-expressive` | 435ms | L3 | 场景级强调（ζ0.8，k380） |

**规则**

1. 同一级别中，退出比进入降一级：250 → 160，400 → 250（N1、M13）。
2. 高频或反复操作只用 L1；超过 400ms 的动画只能由读者主动触发（N1、M14）。
3. spring 的时长是“静止”时刻。视觉上 90% 的位移分别在 41%（ζ0.9）和 35%（ζ0.8）时长处完成，体感比数值短（附录 A）。

### 5.2 缓动

| token | 值 | 来源 | 用于 | 禁用于 |
|---|---|---|---|---|
| `--ease-standard` | `cubic-bezier(0.2, 0, 0, 1)` | M3 standard（M6） | 起止都在屏内的 UI 变化；可逆 transition | — |
| `--ease-enter` | `cubic-bezier(0.05, 0.7, 0.1, 1)` | M3 emphasized-decelerate（M6） | 进入视图：popover、dialog、toast、次要内容揭示 | 退出 |
| `--ease-exit` | `cubic-bezier(0.4, 0, 1, 1)` | M3 legacy-accelerate（M6）；Chrome VT 示例（P9） | 永久离开：关闭、删除 | 暂离元素（改用 standard，M1） |
| `--ease-in-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | M3 legacy（M6）；Chrome VT 示例（P9） | 需要被追踪的对象与数据标记；VT group | — |
| `--ease-linear` | `linear` | — | 滚动时间线（必须）、进度、恒速旋转、环境循环 | 有起止的 UI 位移 |
| `--ease-spring` | 见下方代码块 | M7 standard spatial（ζ0.9）→ 本项目生成 | 用户触发的空间变化：开关钮、抽屉、浮层定位、拖放落位 | opacity、颜色 |
| `--ease-spring-expressive` | 见下方代码块 | M7 expressive default spatial（ζ0.8）→ 本项目生成 | 场景级空间强调：媒体放大落位、共享元素到位 | opacity、颜色；反复交互 |

**约束**

- spring `linear()` 只用于 transform（P7、M9）。颜色与透明度用 `--ease-standard`，或不过冲的 effects 曲线。
- token 是自定义属性。浏览器不支持 `linear()` 时，整条声明在计算值阶段失效，回退到初始值 `ease`；在声明前另写一条非 `var()` 的值并不能起回退作用。目标浏览器均已支持（P13）。若需要精确回退，用 `@supports (transition-timing-function: linear(0, 1))` 分支。
- 同一 ζ 的归一化曲线与刚度无关，刚度只改变时长。因此每个 ζ 只需要一条 `linear()`，用不同的时长 token 配合即可（附录 A）。

### 5.3 距离与形变

| token | 值 | 用途 |
|---|---:|---|
| `--travel-nudge` | 2px | L1 按压、图标微移 |
| `--travel-small` | 8px | L2：popover/tooltip/toast/校验信息的出入偏移 |
| `--travel-medium` | 16px | L2/L3：次要内容揭示、面板内容切换 |
| `--travel-scene` | 32px | L3 场景出入，接近 Chrome VT 示例的 30px（P9） |
| `--parallax-distance` | 24px | 只用于装饰层 |
| `--scale-press` | 0.97 | 按压 |
| `--scale-enter` | 0.96 | 浮层与对话框进入的起始缩放 |

**规则**

- 离开画布的面板按自身尺寸的 100% 位移，不用 token。
- 距离修正（改造自 M4，〔建议〕）：
  - L2：距离 d ≤ 100px 时直接用 token；100–600px 时为 `250ms + 0.1ms × (d − 100)`，封顶 320ms；超过 600px 按 L3 处理。
  - L3：d > 300px 时为 `400ms + 0.1ms × (d − 300)`，封顶 500ms（N1）。更远的位移改用共享元素或交叉淡化。
- 大面积表面（约半个视口以上）的缩放幅度不超过 ±5%；任何尺寸都不做整屏擦除和变焦（A7、A9、N9）。
- UI 图标旋转不超过 180°（展开箭头）。除不定进度指示外不做持续旋转。
- 不对模糊做动画（A1 勘误、A8）。

### 5.4 Stagger

| token | 值 | 用途 |
|---|---:|---|
| `--stagger-dense` | 20ms | 表格行、列表项、网格卡片（M2） |
| `--stagger-step` | 40ms | 展示型标题的行或短语（N17 的行间隔为 0.04s），最多 6 段 |
| `--stagger-window` | 240ms | 第一项与最后一项开始时间之差的上限 |

**计算**

- `delay(i) = min(i, cap) × step`，其中 `cap = floor(240 / step)`：dense 为 12，step 为 6。
- 超出 cap 的项与最后一批同时开始。
- 例：30 行表格，每行 250ms，最后一批在 240ms 开始、490ms 结束，满足 M2 的 500ms 预算。
- 可选的递减偏移（M10）：`step × (1 − i / (2 × cap))`。

**不做 stagger 的情况**

- 需要被追踪的数据标记（N14）；
- 超过 24 项的集合（M10 说“非常大的组”不做，24 这一数值是本项目设定）；
- 正文（N3）；
- reduce 模式（延迟归零）。

**实现**

- 支持时用 CSS `sibling-index()`，其余情况由脚本写入 `--i`。
- `@supports` 检测须写字面量，不能用 `var()`（P8）：`@supports (transition-delay: calc(sibling-index() * 1ms))`。

### 5.5 Token 代码（提案原稿；采纳后的取值以 tokens.css 为准）

```css
:root {
  /* 时长：约 1.6 倍模数阶梯 */
  --duration-feedback: 100ms;
  --duration-fast: 160ms;
  --duration-state: 250ms;
  --duration-scene: 400ms;
  --duration-narrative: 640ms;
  --duration-story: 1000ms;
  --duration-ambient: 18000ms;
  --duration-spring-fast: 225ms;        /* ζ0.9, k1400 → 224ms 静止 */
  --duration-spring: 320ms;             /* ζ0.9, k700  → 317ms */
  --duration-spring-slow: 485ms;        /* ζ0.9, k300  → 484ms */
  --duration-spring-expressive: 435ms;  /* ζ0.8, k380  → 435ms */

  /* 缓动 */
  --ease-standard: cubic-bezier(0.2, 0, 0, 1);
  --ease-enter: cubic-bezier(0.05, 0.7, 0.1, 1);
  --ease-exit: cubic-bezier(0.4, 0, 1, 1);
  --ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
  --ease-linear: linear;
  /* ζ0.9（M3 standard spatial）。仅用于 transform，与 --duration-spring-* 配对 */
  --ease-spring: linear(0, 0.006 1.3%, 0.022 2.7%, 0.091 5.9%, 0.179 8.9%, 0.493 18.7%, 0.588 22.1%, 0.668 25.4%, 0.736 28.6%, 0.794 31.9%, 0.844 35.4%, 0.885 39.1%, 0.922 43.3%, 0.95 47.9%, 0.986 58.9%, 1 72.9%, 1);
  /* ζ0.8（M3 expressive default spatial），在 61.8% 处过冲 1.5%。仅用于 transform */
  --ease-spring-expressive: linear(0, 0.006 1.4%, 0.025 2.8%, 0.101 6.1%, 0.198 9.2%, 0.534 18.8%, 0.633 22.1%, 0.717 25.2%, 0.786 28.2%, 0.845 31.4%, 0.893 34.6%, 0.933 38%, 0.964 41.8%, 0.987 45.8%, 1.012 55.2%, 1.015 64.5%, 1);

  /* 错开 */
  --stagger-dense: 20ms;
  --stagger-step: 40ms;
  --stagger-window: 240ms;

  /* 距离与形变 */
  --travel-nudge: 2px;
  --travel-small: 8px;
  --travel-medium: 16px;
  --travel-scene: 32px;
  --parallax-distance: 24px;
  --scale-press: 0.97;
  --scale-enter: 0.96;
}

/* 减少动态：时长不归零，位移、缩放、错开归零，spring 换成 standard。
   使用这些 token 的过渡因此自动变成“同时长的淡化”（N8 的换属性原则）。
   站内开关写 <html data-motion="reduce|full">，初值取系统偏好；data-motion="full" 可让用户主动恢复。 */
@media (prefers-reduced-motion: reduce) {
  :root:not([data-motion="full"]) {
    --travel-nudge: 0px; --travel-small: 0px; --travel-medium: 0px; --travel-scene: 0px; --parallax-distance: 0px;
    --scale-press: 1; --scale-enter: 1;
    --stagger-dense: 0ms; --stagger-step: 0ms; --stagger-window: 0ms;
    --ease-spring: var(--ease-standard); --ease-spring-expressive: var(--ease-standard);
  }
}
:root[data-motion="reduce"] {
  --travel-nudge: 0px; --travel-small: 0px; --travel-medium: 0px; --travel-scene: 0px; --parallax-distance: 0px;
  --scale-press: 1; --scale-enter: 1;
  --stagger-dense: 0ms; --stagger-step: 0ms; --stagger-window: 0ms;
  --ease-spring: var(--ease-standard); --ease-spring-expressive: var(--ease-standard);
}
```

L4 与 L5 的效果（视差、环境循环、标题揭示、滚动揭示）不能只靠上面的 token 归零。它们的样式本身就写在 `@media (prefers-reduced-motion: no-preference)` 内，并且在 `:root:not([data-motion="reduce"])` 下才启用，见 §10。

## 6. 动效层级

| 级别 | 触发 | 时长 | 缓动 | 位移/形变上限 | 并发 | 中断 | reduce | 例子 |
|---|---|---|---|---|---|---|---|---|
| **L0 直接操纵** | 指针、滚动、键盘的连续输入 | 跟随输入，无时长；释放后用 spring | 跟随；释放用 `--ease-spring` 或 JS spring | 由输入决定；越界用小幅回弹 | 只有被操纵的对象 | 输入永远优先 | 保留跟随；释放后直接到位 | 拖动节点、滑杆、平移缩放、scrub |
| **L1 反馈** | 单次输入的即时回应 | 100–160ms | standard / enter | ≤ 2px，缩放 ≥ 0.97 | 不限（局部） | 新输入覆盖旧反馈 | 保留颜色/透明度，去掉位移和缩放 | 按压、hover、复制成功 |
| **L2 状态** | 组件状态改变 | 160–250ms（退出 160） | enter/exit；空间变化用 spring | ≤ 16px，或自身展开 | 每组件 1 个 | CSS transition 自动反向 | 位移归零变淡化；尺寸瞬时 | disclosure、tabs、popover、toast、校验信息 |
| **L3 场景** | 视图或区域级重组 | 250–400ms（退出 250） | in-out / standard / spring-expressive | ≤ 32px，或共享元素 | 全页同时 1 个 | 新 VT 使旧 VT 结束；FLIP 从当前位置重算 | 交叉淡化 ≤ 250ms，无位移缩放 | VT、lightbox、排序/筛选重排、面板切换 |
| **L4 叙事** | 读者滚动或步进 | 滚动驱动：无时长。程序化：每段 400–640ms，连续不超过 1000ms，更长的拆成步骤 | 滚动用 linear；程序化用 in-out | 由内容决定；禁止整屏位移 | 一个焦点叙事 | 可回放、暂停、单步；滚动天然可逆 | 改为离散步骤与静态终态；保留读者手动步进 | scrollytelling、数据 staging、路径绘制、时间轴回放 |
| **L5 环境** | 无输入、持续运行 | 周期 ≥ 8s（默认 18s） | linear | 低幅：opacity ±0.1，位移 ≤ 8px | 最多 1 个区域 | 离屏或页面隐藏时暂停；全局暂停按钮 | 关闭 | 背景光场、星点 |

**选级原则**

1. 选能表达变化的最低级别。
2. 同一时刻只能有一个 L3。
3. L4 必须由读者控制或可控。
4. L5 不出现在正文栏旁边（A7 的“文字块附近的周边运动”）。
5. 同一元素上的多个效果写到不同属性（例如 `translate` 与 `scale`，或嵌套元素），避免互相覆盖。

## 7. 编排与空间连续性

1. **出现顺序**沿用 M2：外壳 → 静态正文 → 动态内容 → 主操作 → 数据可视化。
   - 在 html-style 中，正文在首屏就静态可见，没有入场动画。
   - 只有 hero 标题或装饰可以入场：整段序列 ≤ 1000ms，且内容默认可见。
2. **进出不对称。** 进入用 enter 曲线，退出用 exit 曲线，退出时长降一级。
   - 退出按进入的逆序：先淡出内容，再收起容器（M12）。
   - 暂时离开、随后会被唤回的面板，用 standard 曲线，沿原路返回（M1）。
3. **方向即语义。** 沿进入方向前进表示确认，反向表示取消（M2）；返回比前进更快（M13）。
   - 步进叙事中，“下一步”与“上一步”的运动方向相反。
   - 用 VT `types`（forward/back）区分方向（P9）。
4. **对象身份。** 同一对象跨状态存在时，用共享元素（VT 命名、FLIP），不要用交叉淡化。淡化无法说明对象从哪里来（N5 cloning）。
5. **一个焦点运动。** 场景中只有一个主运动，次要元素同步、不各自表演（M10）。
6. **稳定读数。** 数据或图形变化后，保留一段不再有自动运动的观察期。下一次程序化变化由读者触发。
7. **路径。** UI 位移沿网格水平或垂直，不走对角（M2）；数据标记按数据位置移动，可以走斜线。

## 8. 中断与反向

| 情形 | 机制 | 规则 | 依据 |
|---|---|---|---|
| 二元状态：hover、展开、按下、选中 | CSS transition | 浏览器从当前值出发，反向时长按已走比例缩短 | T5 |
| 一次性编排：揭示、强调、数值滚动 | WAAPI | 每个元素的每个“通道”最多一个 Animation。新请求到来时：若是当前动画的逆向，用 `reverse()`；否则先读当前计算值，再 `cancel()`，从当前值开始新动画 | T7、P12 |
| 持久化终态 | WAAPI | 用 `commitStyles()` + `cancel()`，不用无限期 `fill` | P12、T7 |
| 等待结束 | WAAPI | 在 `cancel()` 之前取得 `finished`；cancel 之后不要再 await 它 | T7 |
| 场景切换 | view transition | 同时只有一个；运行中有新输入时直接更新 DOM（不再发起 VT），或将输入防抖 150–250ms〔建议〕；业务只等 `updateCallbackDone` | T3、P9 |
| 可携带速度的回弹（拖动释放、重定向） | JS spring 积分器 | 使用与 token 相同的 ζ/k，携带释放速度；CSS `linear()` spring 每次都从零速开始 | M16、M17 |
| 滚动驱动 | CSS SDA | 天然可逆，无需处理 | P1 |
| 一次性揭示 | IO | 揭示后不再隐藏，不随上下滚动重复播放 | N3 |
| 数据转场中途来了新数据 | WAAPI/FLIP | 从当前插值位置重新出发（D3 语义） | N13 |
| 页面离开（outro） | — | 第一次输入生效，第二次点击忽略；返回键跳过 outro；outro 超过“时长 + 100ms”未完成就直接导航 | N18 |
| 播放型时间轴 | 计时器 | 页面隐藏、切换到 reduce、播放到末尾时停止；重新开始必须由用户显式触发 | A2 |
| 任何动画进行中 | — | 不阻塞输入，不让人等待动画结束 | M14、M17 |

**WAAPI 通道登记示意**（〔建议〕，供 runtime 重构参考）

```js
const channels = new WeakMap();                 // el -> Map(channel -> Animation)
function play(el, channel, keyframes, options = {}) {
  const map = channels.get(el) || new Map();
  channels.set(el, map);
  const prev = map.get(channel);
  if (prev && options.reverseOf === prev.id && prev.playState === 'running') {
    prev.reverse();                              // 逆向：保持位置连续
    return prev;
  }
  let from = null;
  if (prev) { from = getComputedStyle(el).translate; prev.cancel(); }   // 先读当前值再取消
  if (motionReduced()) { applyFinalState(el, keyframes); return null; }  // 直接落到终态
  const frames = from ? [{ translate: from }, ...keyframes.slice(1)] : keyframes;
  const anim = el.animate(frames, { fill: 'both', ...options });
  map.set(channel, anim);
  const done = anim.finished;                    // 在任何 cancel 之前取得
  done.then(() => { anim.commitStyles(); anim.cancel(); }, () => {});
  return anim;
}
```

## 9. 分主题策略

### 9.1 微交互

| 对象 | 动效 | token | reduce |
|---|---|---|---|
| 按钮 | hover 底色 160ms standard；按压 `scale(var(--scale-press))` 或下移 1px，100ms；松开回到 160ms；焦点框立即出现，不对 outline 做动画 | feedback / fast | 只保留底色 |
| 链接 | 下划线粗细或偏移 160ms，只占小面积绘制；状态不只靠颜色 | fast | 保留 |
| 复制 | 标签“复制”→“已复制”，图标交叉淡化 160ms，2s 后恢复〔建议〕；同时写入 `role=status` | fast | 保留淡化 |
| 开关（switch） | 拇指位移 `--ease-spring` 225ms；轨道颜色 160ms standard（effects，不过冲） | spring-fast / fast | 拇指直接到位 |
| 复选框 | 勾号描绘（stroke-dashoffset）160ms | fast | 瞬时 |
| 输入框 | 焦点框立即出现；校验信息 250ms 淡入，加 `--travel-nudge` 位移；**不做抖动** | state | 只淡入 |
| disclosure | `::details-content` 透明度 250ms；Chromium 中加 `interpolate-size` 让高度 250ms 过渡，其余浏览器高度瞬时 | state | 高度瞬时，内容淡入 |
| tooltip | 悬停 700ms 后出现、移入另一触发器时 300ms（Radix 默认值，见交互文档）；聚焦时立即出现；淡入淡出 100ms | feedback | 保留淡化 |
| 加载 | 1s 内不显示指示；1–10s 显示不定进度；超过 10s 显示百分比并可取消（NN/g，见交互文档 F8）；旋转为 linear，每圈 1s | — | 显著减速或改为静态“加载中…” |
| 骨架屏 | 微光循环只在 no-preference 下出现 | — | 静态底色 |

### 9.2 文本动效

- **逐行/逐词揭示。** 只用于展示型标题：不超过 2 行，不超过 6 段，进入一次，总时长 ≤ 1000ms。
  - 每段必须是按原顺序排列的真实文字节点，例如短语级的 `<span>`。这样不需要 `aria-hidden`，也不需要 `aria-label`。
  - 遮罩容器用 `overflow: clip`，不用 `hidden`，避免影响 view timeline（P15）。
- **逐字拆分。** 内容文字一律不做（A14）。中文逐字拆分的读屏表现未测，按 A14 同样禁止。
  - 只有纯装饰的字形可以拆，例如 `aria-hidden` 的背景大字；它的完整文字必须另有真实元素承载。
- **遮罩揭示。** 优先对整个元素做 `clip-path: inset()` 揭示，不拆分。若元素可聚焦，焦点框要画在不被裁切的父元素上（P6）。
- **可变字体。** 粗细动画只用于一个展示标题，要预留宽度（粗细变化会改变字宽、引起重排），时长 250ms。不用于正文（A15）；reduce 时静止。
- **数值滚动。** 见 §9.7。
- **打字机、乱码解码效果。** 不用于内容。它们延迟阅读，读屏会逐步读出中间状态。
- **正文滚动揭示。** 不做（N3）。

### 9.3 滚动驱动

**(a) 策略**

| 效果 | 类型 | 实现 | 回退 | reduce |
|---|---|---|---|---|
| 阅读进度条 | 连续 | `animation-timeline: scroll(root)`，scaleX，linear；装饰元素设 `aria-hidden` | 保留 rAF 合并更新，只在不支持时启用 | 保留：小面积，与读者滚动 1:1，不是自发运动〔建议〕 |
| 次要内容揭示 | 离散 | IO 触发一次 + CSS transition（`--duration-scene`、`--ease-enter`、`--travel-medium`） | IO 本身通用；JS 不运行时内容可见 | 不揭示 |
| 视差 | 连续 | `view()` 时间线，`translate` 不超过 `--parallax-distance` | 无（纯装饰，P5） | 关闭 |
| pin 叙事 | 离散为主 | 图形用 `position: sticky`；步骤由 IO 在视口中线切换（`rootMargin: -50% 0px -50% 0px`）；需要连续映射时用命名 `view-timeline` + `timeline-scope` | IO | 离散交叉淡化 |
| 横向时间线 / 画廊 | 读者驱动 | 原生横向滚动容器，`scroll-snap-type: x proximity`；容器可聚焦并有名称；配前后按钮 | — | 保留（用户控制） |
| 视频 scrub | — | 不做（N18 已删去） | — | — |
| 锚点跳转 | 离散 | `scroll-behavior: smooth` 只写在 no-preference 中；跳转后焦点按交互文档 §6 处理 | — | 直接跳转 |

**(b) CSS 骨架**

```css
/* 阅读进度：连续且由读者驱动，reduce 下仍保留 */
@supports ((animation-timeline: scroll()) and (animation-range: 0% 100%)) {
  .reading-progress {
    animation: progress-grow linear both;
    animation-timeline: scroll(root);              /* 必须写在 animation 简写之后 */
  }
}
/* 纯装饰的连续效果：只在 no-preference 且站内开关未要求减少时启用，不提供 JS 回退 */
@media (prefers-reduced-motion: no-preference) {
  @supports ((animation-timeline: view()) and (animation-range: entry)) {
    :root:not([data-motion="reduce"]) .parallax-layer {   /* 只放装饰层，不放含文字的元素 */
      animation: parallax-drift linear both;
      animation-timeline: view();
      animation-range: cover;
    }
  }
}
@keyframes progress-grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes parallax-drift {
  from { translate: 0 calc(var(--parallax-distance) * -1); }
  to   { translate: 0 var(--parallax-distance); }
}

/* 次要内容揭示：JS 确认可以运动后才在 <html> 上加 .reveal-ready，所以无 JS 时内容可见 */
[data-reveal] {
  transition: opacity var(--duration-scene) var(--ease-enter),
              translate var(--duration-scene) var(--ease-enter);
}
.reveal-ready [data-reveal]:not([data-revealed]) { opacity: 0; translate: 0 var(--travel-medium); }
@media print { .reveal-ready [data-reveal] { opacity: 1; translate: none; } }
```

**(c) JS 骨架**

```js
// 只有在允许运动且支持 IO 时，才把揭示对象设为初始隐藏
if ('IntersectionObserver' in window && !motionReduced()) {
  document.documentElement.classList.add('reveal-ready');
  const io = new IntersectionObserver(entries => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      e.target.setAttribute('data-revealed', '');
      io.unobserve(e.target);                        // 只触发一次
    }
  }, { threshold: 0, rootMargin: '0px 0px -10% 0px' });
  document.querySelectorAll('[data-reveal]').forEach(el => io.observe(el));
}
// 偏好变为 reduce 或站内开关切换时：移除 .reveal-ready，让全部内容立即显示
```

**(d) 坑**

- `animation-timeline` 和 `animation-range` 必须写在 `animation` 简写之后（P1、T2）。
- 检测条件必须包含 `animation-range`，以排除只部分实现的浏览器（P5）。
- 父元素的 `overflow: hidden` 会把它变成最近的滚动容器，装饰裁切改用 `clip`（P15）。
- `view()` 不能指定滚动容器；需要跨元素引用时，用命名时间线加 `timeline-scope`（P2）。
- 高于视口的 subject，`entry` 区间长度等于视口高度，不是元素高度（T2）。
- 页面末尾的元素可能永远到不了 `exit`/`contain` 的终点（本项目推断，未测）。揭示类效果只用 `entry` 区间，或改用触发式。
- sticky 区段本身需要 `overflow: visible`（P4）。
- 范围按未变换的盒子计算，动画中的位移不会反过来影响进度（P2）。

### 9.4 页面与视图转场

**同文档 VT 包装**（〔建议〕）

```js
const vtTypes = 'ViewTransition' in window && 'types' in ViewTransition.prototype;
function transition(update, { types = [], focusTarget } = {}) {
  const done = () => focusTarget && focusTarget.focus({ preventScroll: true });
  if (!document.startViewTransition || motionReduced() || document.activeViewTransition) {
    update(); done(); return null;               // 降级：直接更新，不阻塞
  }
  const vt = vtTypes ? document.startViewTransition({ update, types })
                     : document.startViewTransition(update);
  vt.finished.then(done, done);                  // VT 不管理焦点（T3、P8）
  return vt;                                     // 调用方只依赖 vt.updateCallbackDone
}
```

先探测 `types` 再使用对象参数：Firefox 147 之前不支持对象形式（P8、§3.2）。

**CSS 默认**（〔建议〕）

```css
::view-transition-group(*) { animation-duration: var(--duration-scene); animation-timing-function: var(--ease-in-out); }
::view-transition-old(*), ::view-transition-new(*) { animation-duration: var(--duration-state); }
/* 共享元素只在可以运动时命名；reduce 下只剩根级交叉淡化 */
@media (prefers-reduced-motion: no-preference) {
  :root:not([data-motion="reduce"]) .vt-media { view-transition-name: match-element; view-transition-class: media; }
}
@media (prefers-reduced-motion: reduce) {
  ::view-transition-old(root), ::view-transition-new(root) { animation-duration: var(--duration-fast); }
}
```

**使用规则**

- 命名元素少而精，只给主要内容命名（P8）；〔建议〕一般不超过 10 个。
- 列表重排用 `match-element` 加 `view-transition-class`；超过几百项不做转场（P8）。
- 参与转场的元素不应同时运行其他动画（P8）。
- 作用域内的列表转场设 `::view-transition{pointer-events:none}`，让点击能穿透（P8）。
- update 回调期间页面冻结。图片解码（`img.decode()`）、字体等准备工作要在调用前完成（P9）。

**跨文档 VT**（改造）

- 多页集合（例如 examples 首页 → 文章）可以写 `@media (prefers-reduced-motion: no-preference) { @view-transition { navigation: auto; } }`，只给页眉和标题命名，根级用默认的 250ms 交叉淡化，不写 JS。
- Chromium 159 中 `file://` 页面之间可用（T4）；Safari 18.2+ 支持但在 `file://` 下未测；Firefox 不支持。
- 不加 `pagereveal` 脚本：它要求 head 中的同步脚本，与 `defer` 架构冲突（P10）。

**元素级 VT**（`Element.startViewTransition`）：目前只有 Chrome 147+ 支持，暂不使用。

### 9.5 媒体与画廊

- **Lightbox。** 缩略图 → 对话框图像用共享元素 VT，400ms in-out；关闭 250ms。只在转场期间命名，避免重名。打开前先 `await img.decode()`。reduce 时 160ms 交叉淡化。
- **画廊。** 原生 scroll-snap 轮播，配前后按钮，不自动播放。如需自动播放，按交互文档中 APG carousel 的规则处理。
- **图片遮罩揭示。** `clip-path: inset()`，640ms，只用于 hero 或专题主图，播放一次；reduce 下不做。
- **悬停放大。** 在 `overflow: clip` 内不超过 1.03；reduce 下不做。
- **视频。** 不自动播放有运动的视频；装饰性的静音循环必须带暂停按钮。reduce 时显示 poster，或用 `<picture>` 显示静帧（A5）。
- **前后对比。** 用 range 输入（L0）。
- **图片加载。** 用宽高属性预留比例；加载完成后可选 250ms 淡入。

### 9.6 SVG：路径、流动与变形

- **路径描绘。** 写 `pathLength="1"`，配 `stroke-dasharray: 1` 与 `stroke-dashoffset: 1 → 0`。
  - 每条路径 640ms，总计不超过 1000ms；只播放一次，或由读者步进。
  - 终态是完整路径；节点在线条画出之前就已可见。
- **流动（虚线偏移循环）。** 属于 L5 环境动画：必须有暂停，离屏时停止；reduce 下改为静态虚线加箭头。更好的做法是由读者步进，逐段高亮。
- **变形。** 只在命令结构相同的两条路径之间进行。CSS `d` 属性动画的跨浏览器支持未核实，共享组件中改用交叉淡化或对分组做 transform。
- **线宽。** 被缩放的图形用 `vector-effect: non-scaling-stroke`，防止线宽缩到不可见。

### 9.7 数据与图表转场

1. **对象恒常。** 每个标记带稳定的 `data-key`，按 key 区分 enter / update / exit（N12）。
2. **staging 最多两段**（N11）。`--duration-narrative` 为 640ms，四段合计须控制在 1000ms 以内，因此 ① 与 ④ 用短时长，② 与 ③ 能合并就合并：
   - ① exit：淡出 160ms，exit 曲线；
   - ② 尺度与坐标轴：400–640ms，in-out 曲线；
   - ③ 标记移动：与 ② 同向时合并为一段；
   - ④ enter：淡入 250ms。
   - 更复杂的变化改为读者步进。
3. **无关数据集**之间切换：250ms 交叉淡化，或直接切换（N12）。
4. **排序重排**：FLIP 或 VT，400ms in-out。stagger 可选，每项不超过 10ms、总计不超过 200ms（N13、N14）。几百项以上不做动画（P8）。
5. **数值**：DOM 文本立即写入终值。数值滚动（如有）只是装饰层，从旧值滚到新值，时长 400ms，并使用 `font-variant-numeric: tabular-nums`；reduce 下直接显示终值（N15）。不要从 0 滚到终值来制造“变化”（N5 的 value change 原则）。
6. **标签**随标记一起移动，避免遮挡（N11）。坐标轴刻度在尺度插值时交叉淡化。
7. **中途更新**：从当前插值位置重新出发（N13）。
8. **reduce**：没有位移；立即更新，并给变化的标记加静态标识（描边），保留到下一次交互〔建议〕。数据相关时，可选 160ms 交叉淡化。
9. **首次加载**：默认不播放“从零生长”的入场。比较型图表应一打开就可读；动画只用于两个真实状态之间。
10. **可访问性**：配数据表等价物；变化摘要通过 status 播报，见交互文档 §11。

FLIP 骨架（〔建议〕；只测量 transform 前后的位置）：

```js
function flipReorder(container, update) {
  const items = [...container.querySelectorAll('[data-key]')];
  const first = new Map(items.map(el => [el.dataset.key, el.getBoundingClientRect()]));
  items.forEach(el => el.getAnimations().forEach(a => a.cancel()));   // 测量后取消旧动画，避免叠加
  update();                                                           // 同步改 DOM，例如 moveBefore 或 append
  if (motionReduced()) return;
  for (const el of container.querySelectorAll('[data-key]')) {
    const a = first.get(el.dataset.key); if (!a) continue;            // 新元素交给 enter 动画
    const b = el.getBoundingClientRect();
    const dx = a.left - b.left, dy = a.top - b.top;
    if (dx || dy) el.animate([{ translate: `${dx}px ${dy}px` }, { translate: '0 0' }],
      { duration: ms('--duration-scene'), easing: cssVar('--ease-in-out') });
  }
}
```

### 9.8 环境动效

- 默认由用户启动；或者整页最多一个低幅区域，周期 ≥ 8s，透明度变化 ±0.1，位移 ≤ 8px。
- 自动开始且超过 5 秒的必须受全局“暂停动态”控制（A2）。离屏（IO）或 `visibilitychange` 隐藏时暂停。
- 不放在正文栏旁边（A7）；不闪烁（A3）；reduce 下关闭。
- 用 CSS animation 驱动 transform 与 opacity。默认不用 canvas 粒子循环；确需 canvas 时限制 DPR 与帧率。

### 9.9 3D 与空间

- 只在需要解释空间关系时使用。旋转由用户通过滑杆或拖动控制。
- 不做自转（A7：旋转是触发源），不做悬停倾斜（维度切换）。CSS 3D 只表达示意性深度。
- reduce 下没有自主 3D 运动，直接操纵保留。
- 只有真实三维数据才用 WebGL（R7）。

## 10. Reduced-motion 矩阵

| 动效类型 | 默认 | reduce 时 | 处理 | 依据 |
|---|---|---|---|---|
| 悬停/按压的颜色、底色、下划线 | 100–160ms | 时长不变 | 保留 | A10、P6 |
| 按压位移与缩放（≤ 2px、0.97） | 100ms | 位移与缩放归零，只留颜色 | 形变瞬时 | 〔建议〕。A10 认为小位移风险低，但去掉成本最低 |
| 焦点框 | 立即出现 | 不变 | 保留 | — |
| 开关拇指、tab 指示条 | spring 225ms / 250ms | 直接到位，颜色 160ms | 瞬时 | A8（收紧 spring） |
| disclosure 高度 | 250ms | 高度瞬时，内容淡入 160ms | 淡化 | N8 |
| popover / dialog / toast 进出 | 250 / 160ms，含 8px 位移或 0.96 缩放 | 只保留 opacity，时长不变 | 淡化 | N8、A8 |
| 次要内容滚动揭示 | IO 一次，400ms | 不揭示，内容静态可见 | 关闭 | N3、P5 |
| 阅读进度条 | 跟随滚动 | 保留 | 保留 | A1（滚动由用户控制）；〔建议〕 |
| 视差 | ≤ 24px | 无 | 关闭 | A1、A7、N8 |
| pin 叙事中的连续形变 | 滚动驱动 | 按步骤交叉淡化 | 离散淡化 | N8、A12 |
| 锚点平滑滚动 | smooth | 直接跳转 | 瞬时 | N8、A11 |
| 同文档 VT | group 400ms 位移+缩放 | 取消命名，只留根级 160ms 交叉淡化 | 淡化 | P9 |
| 跨文档 VT | 根级 250ms | 不启用 | 关闭 | P8 |
| 共享元素放大（lightbox） | 400ms | 交叉淡化 160ms | 淡化 | A8、N8 |
| 标题逐行/逐词揭示 | ≤ 1000ms，一次 | 静止显示 | 关闭 | N18 |
| 数值滚动 | 400ms | 直接显示终值 | 瞬时 | N15 |
| 可变字体粗细 | 250ms | 静止 | 关闭 | A15 |
| SVG 装饰描绘 | 640ms | 完整显示 | 瞬时 | 〔建议〕 |
| SVG 解释性步进 | 读者步进 | 保留步进，每步瞬时 | 保留 | A1（必要/用户控制） |
| 流动虚线 | 循环 | 静态虚线加箭头 | 关闭 | A2、A7 |
| 相关数据转场 | staging 400–640ms | 立即更新 + 静态变化标识；可选 160ms 交叉淡化 | 瞬时/淡化 | N12；〔建议〕 |
| 无关数据切换 | 250ms 淡化或直接切 | 直接切 | 瞬时 | N12 |
| 不定进度指示 | 每圈 1s 旋转 | 显著减速，或改为静态文字 | 改参数 | P6 |
| 骨架屏微光 | 循环 | 静态底色 | 关闭 | A7 |
| 环境循环 | 用户启动或低幅循环 | 不运行 | 关闭 | A2、A7 |
| 自动播放的视频/GIF | — | poster 或静帧，加播放按钮 | 关闭 | A5、N8 |
| 3D 自转、平面切换 | 不默认 | 无 | 关闭 | A7、A8 |
| 拖动、缩放、滑杆、scrub | 跟随输入 | 继续跟随；释放后直接到位，无回弹 | 保留 | A7（可保留双指缩放）、A8（跟随手势） |
| 模糊的进出 | 不建议 | 无 | 关闭 | A1 勘误、A8 |
| 闪烁 | 禁止 | 禁止 | — | A3 |

**实现规则**

1. 运动样式默认静态。
   - 需要“完全移除”的效果写在 `@media (prefers-reduced-motion: no-preference)` 内。
   - 只改参数的效果在 `reduce` 中覆写（P6、A4、A6）。
2. 不用全局 `*{animation-duration:.01ms!important}` 或 `transition-duration:0ms!important`（P6）。
   - 原因：`0ms` transition 不触发 `transitionend`（T6）。
   - 等待结束事件的代码，改为检查 `el.getAnimations().length === 0`（P6）。
3. Token 层做法：reduce 时位移、缩放、错开归零，spring 换成 standard，时长保留（§5.5）。
4. WAAPI 不受 CSS 媒体查询影响（A5）。
   - 每次 `el.animate()` 之前检查偏好。
   - 用 `matchMedia(...).addEventListener('change', …)` 监听变化（T9），偏好变为 reduce 时 `finish()` 正在运行的动画。
5. 两个开关分开设置：
   - **“减少动态”开关**：初值取系统偏好，写入 `<html data-motion>`（N8、A10）。
   - **“暂停自动运动”**（2.2.2）：对所有用户都必须存在（A2、P6）。
   - 两者用两个开关分开：html-style 中是 `data-motion` 与 `data-ambient`。
6. 任何偏好下都不做 1 秒内超过 3 次的闪烁（A3）。

## 11. 性能规则

1. 只动 transform 与 opacity。优先用独立的 `translate`/`scale`/`rotate`，便于与其他 transform 叠加（P6、P17）。
2. 尺寸与布局变化用 FLIP 或 VT（P16、P9）。
   - `interpolate-size` 只用于小型 disclosure，且只在 Chromium 中生效（P15）。
   - VT 的 group 动画宽高时每帧都要 layout（P9），所以命名元素要少。
3. 以下属性有绘制成本，只用于关键时刻和小面积（P17、P18）：
   - `filter`、`backdrop-filter`；
   - 大面积 `clip-path`；
   - 大模糊阴影。
   - 不要对 sticky 头部的模糊做动画；静态的头部模糊可以保留，但要在真机上测滚动性能。
4. `will-change` 只在实测出问题后使用：动画前加上，结束后移除（P17、P19）。
5. 连续滚动效果优先用 CSS SDA（P3）。
   - JS 回退只在效果有意义时提供。
   - 用 IO 限定为只在可见时监听 scroll（P5 中的 parallax 回退写法）。
6. 全页最多一个 rAF 循环；先读后写。`visibilitychange` 隐藏或离屏时停止。
7. 注册属性一律 `inherits: false`。自定义属性的动画运行在主线程（P14），只用于小面积的数值或角度。
8. 文字拆分和几何测量放在 `document.fonts.ready` 之后，宽度变化时重新测量（R2）。
9. 列表重排超过几百项时，不做逐项动画（P8），改为瞬时更新加状态播报。
10. 性能结论只能来自实测：注明设备与浏览器的帧时间和长任务记录；不宣称 60fps。

## 12. 反模式

| 反模式 | 问题 | 替代 | 依据 |
|---|---|---|---|
| 滚动劫持：改滚速、拦截 wheel、平滑滚动库、文档级 mandatory snap | 迷失；任务型用户反感；移动端更糟；触发前庭不适 | 原生滚动 + CSS SDA；snap 只用于画廊 | N4、A12、R5 |
| 用纵向滚动驱动横向移动的 pin 区段 | 改变了滚动方向 | 原生横向滚动容器 + 按钮 | N4 |
| 正文默认隐藏，等 JS/IO 触发才出现 | JS 失败或变慢时内容不可见；阅读被推迟 | 默认可见；JS 加 class 后才设初始态，且只用于次要内容 | P5、N3、N18 |
| 正文段落滚动揭示、逐段 stagger | 推迟阅读 | 只用于次要内容，且只播一次 | N3 |
| 内容文字逐字拆分 | 读屏逐字读出或漏读；aria-label 在 generic 元素上无效 | 整块遮罩揭示，不拆分 | A14 |
| 用滚动刷动 opacity 揭示高块 | 高于视口的元素会在一整屏的滚动距离内保持半透明 | 触发式一次性揭示 | T2 |
| 全局 `0.01ms`/`0ms` 的 reduce 写法 | 颜色过渡一起消失；`transitionend` 不触发；部分动画反而更突兀 | 逐效果处理，token 中位移归零 | P6、T6 |
| `transition: all` | 意外地动画到 layout 属性 | 显式列出属性 | P17、〔建议〕 |
| 对 opacity 或颜色用越界曲线 | 闪烁、色彩溢出 | 用不过冲的曲线 | P7、M9 |
| 对含文字的元素做视差 | 文字与滚动速度不一致，触发前庭不适 | 只用于装饰层，≤ 24px | A7、N8 |
| 无暂停的自动循环、自转、闪烁 | 违反 2.2.2 / 2.3.1；触发前庭不适 | 由用户启动；提供暂停；离屏即停 | A2、A3、A7 |
| 计数器从 0 滚到终值 | 伪造“变化”，推迟读数 | 从旧值滚到新值，终值文本立即可读 | N5、N15 |
| preloader、帘幕式页面转场 | 阻塞内容 | 内容先到；VT 只负责连续性 | N18 |
| 出错时抖动输入框 | 运动不能表达错误内容，还可能引起不适 | 图标 + 文字 + 位置 | 交互文档 F4 |
| 大面积缩放 > 5%、整屏擦除 | 触发前庭不适 | 交叉淡化 | A9、N9 |
| 动画裁掉焦点框（clip-path / mask / overflow） | 键盘用户看不到焦点 | 焦点框画在不被裁切的父元素上 | P6 |
| 把 `animation-timeline` 写在 `animation` 简写之前 | 时间线被重置，效果静默失效 | 先写简写，再写 timeline/range | P1、T2 |
| 业务逻辑依赖 VT 的 `ready`/`finished` | 重名或跳过时会 reject | 只等 `updateCallbackDone` | P9、T3 |
| cancel 之后再 await `animation.finished` | 得到的新 promise 永不 settle，代码挂起 | 先取得 promise，再 cancel | T7 |
| 高频交互使用超过 400ms 的动画 | 显得拖沓 | 用 L1/L2 时长 | N1 |

## 13. 采纳情况

本文 §5–§11 的提案已落地为 `design-system/tokens.css` 中的动效 token、`assets/css/motion/motion.css` 与 `assets/js/hs-motion.js`。实现与本文不同的地方、以及仍未实现的部分（例如共享的滚动叙事步进模块、能携带松手速度的 JS 弹簧），统一记录在 [动效系统](../../skills/html-style/references/motion.md) §14“已知缺口与实现差异”，这里不再重复。

## 14. 未覆盖与后续验证

- 未在 Safari 26/27 与 Firefox 159/160 中验证以下行为：
  - SDA 范围、`linear()` 采样；
  - `file://` 下的跨文档 VT；
  - transition 反向的缩短。
- 没有真机帧时间数据；没有读屏测试。
- Heer & Robertson 原文与 M3 网页规范没能直读。
- clip-path 是否已合成、CSS `d` 变形的支持情况未核实。
- 本提案未经视觉评审。token 写入仓库后，需要在 Motion Lab 与真实文章中做起始、进行中、终态、中断、reduce、窄屏六种状态的检查。

## 附录 A：spring `linear()` 的生成与验证

**方法**

1. 质量取 1，从静止出发：x(0) = 0，v(0) = 0，目标 1。
2. ζ < 1 时用解析解：`x(t) = 1 − e^(−ζω₀t)·(cos ωd t + (ζω₀/ωd)·sin ωd t)`，其中 ω₀ = √k，ωd = ω₀√(1−ζ²)。
3. 静止时刻 = 之后始终满足 |x − 1| < 0.001 的第一个时刻，按 0.25ms 步长求得。
4. 在 [0, 静止时刻] 上均匀取 2001 个点，用 Ramer–Douglas–Peucker 简化，按纵向误差、容差 0.005。
5. 首尾强制为精确的 0 和 1；纵坐标保留 3 位小数，百分比保留 1 位。

| 曲线 | ζ | k → 静止时刻 | 峰值过冲 | 达到 90% 进度 | stops / 最大误差 |
|---|---|---|---|---|---|
| `--ease-spring` | 0.9 | 1400 → 224ms；700 → 317ms；300 → 484ms | 0.15%（简化后不可见） | 41% 时长 | 17 / 0.0045 |
| `--ease-spring-expressive` | 0.8 | 380 → 435ms；200 → 599ms | 1.52%（在 61.8% 时长处） | 35% 时长 | 17 / 0.0050 |
| effects（参考，不建 token） | 1.0 | 1600 → 231ms | 0 | 42% 时长 | 16 / 0.0047 |

**验证**

- **独立复算。** 子任务 A 用不同的脚本独立计算，得到的 expressive 曲线与本附录一致（逐点差 ≤ 0.001）。
- **浏览器回采。** 在 Chromium 159 中以 1000ms 运行 `--ease-spring-expressive`，12 个采样点与解析解的最大偏差约 0.0012（T8）。

**可选曲线：M3 emphasized 两段路径**

由 M8 的路径计算，容差 0.005，21 个 stops，最大误差 0.0044。适合场景级的大幅进入，未纳入核心 token。子任务 A 独立推导的结果与此逐点一致。

```css
--ease-emphasized: linear(0, 0.008 3.2%, 0.033 6.2%, 0.073 9%, 0.127 11.4%, 0.193 13.3%, 0.271 15%, 0.348 16.1%, 0.478 17.5%, 0.545 18.3%, 0.607 19.4%, 0.661 20.6%, 0.717 22.4%, 0.765 24.6%, 0.808 27.3%, 0.845 30.4%, 0.883 35.1%, 0.916 40.6%, 0.963 55%, 0.991 74.4%, 1);
```

**说明**

- 同一 ζ 下，x(t) 只依赖 ζ 与 ω₀t，因此归一化曲线与 k 无关：一条 `linear()` 加多个时长 token 即可覆盖 fast/default/slow。
- 拖动释放这类需要初速度的运动，CSS 曲线无法表达，应由 JS 积分器使用同一组 ζ/k 来实现。
