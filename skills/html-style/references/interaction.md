# 交互系统

## 什么时候读这份文件

给页面加任何读者能操作的东西时读：按钮与切换、筛选与排序、浮层与对话框、拖动与缩放、键盘快捷键、播报与通知。它回答四个问题：状态写在哪个属性上、要支持哪些按键、关闭或移动之后焦点去哪里、手机上拖动怎么替代。

这里只写**已经实现**的行为，逐条核对过 `assets/js/*.js` 与 `assets/css/**`；标“实测”的在 Chromium 159（headless）里跑过。研究依据和未采纳的规格见 `docs/research/interaction-research.md`，组件结构与类名见 [组件索引](components/index.md)，时长、缓动与减少动态见 [动效系统](motion.md)。各节末尾的“演示”指向 Interaction Lab（`examples/interaction-lab/index.html`） 的对应区段。

---

## 1. 原则

1. **状态只有一个真相：DOM 属性。** 原生属性优先（`open`、`checked`、`disabled`、`:popover-open`），其次 ARIA（`aria-pressed`、`aria-selected`、`aria-expanded`、`aria-current`、`aria-invalid`、`aria-busy`、`aria-disabled`），ARIA 没有对应时才用 `data-state` 或 `data-*`。CSS 只读这些属性，不另设表示同一状态的类。
2. **原生优先。** `<button>`、`<a href>`、`<details>`、`<dialog>` + `showModal()`、`popover`、`<input type="range">`。脚本只补原生没有的部分：roving tabindex、combobox、scrollspy、通知、拖动的替代操作。
3. **静态完整。** 没有 JS 时内容可读，控件只是增强（[philosophy.md](design/philosophy.md) 原则 2）。
4. **焦点总有去处。** 关闭、删除、跳转、移动之后显式指定落点，不落到 `body`（§4）；焦点可见、不被页眉遮挡、与“选中”可区分。
5. **每个拖动、多指或悬停操作都有替代。** 单指针、不拖动的替代和键盘替代各一个（WCAG 2.5.7 / 2.5.1，§6）。
6. **反馈先在原位。** 按钮文字、条目状态、计数先变；读屏播报补充原位反馈，不替代它；通知只放别处也能找到的信息（§7）。
7. **交互引起的运动用够用的最低级别。** 一般是 L0–L3；减少动态时变为同时长淡化或瞬时（[动效系统](motion.md) §2、§11）。

## 2. 状态模型

### 2.1 状态表

| 状态 | DOM 载体 | 视觉与 token | 动效 | 共享层里的实例 |
|---|---|---|---|---|
| 悬停 hover | `:hover`（只有指针，没有属性） | 安静 / 幽灵按钮、图标按钮、表格行、排序表头加 `--color-accent-wash` 底；主按钮加深到 `--color-accent-strong`；芯片边框变 `--color-accent`；链接变 `--color-link-hover`，下划线改为实色 | L1：`--duration-fast` + `--ease-standard` | 全部控件。悬停不承载信息：提示文字同时响应聚焦，热点列表的悬停只是辅助 |
| 焦点 focus-visible | `:focus-visible`（`:focus` 去掉轮廓，只给键盘焦点画环） | `outline: var(--focus-width) solid var(--color-focus)`，`outline-offset: var(--focus-offset)`：2px 强调色实线、偏移 2px；例外见 §2.3 | 立即出现，不过渡 | `base.css` 全局规则 |
| 按下 active | `:active` | `.hs-button`、`.hs-press` 缩放到 `--scale-press`；开关拇指、滑杆把手放大到 `--scale-pop` | L1：`--duration-feedback`；减少动态时缩放 token 归 1 | 按钮、开关、滑杆 |
| 切换 pressed | `aria-pressed="true\|false"`；标签文字不随状态改变 | `.hs-button` 换成 `--color-accent-quiet` 底 + 强调色边框；`.hs-icon-button` 变强调色 + wash 底；`.hs-chip` 换 quiet 底并在文字前加 ✓ | L1 颜色过渡 | 页头动效 / 环境开关、筛选芯片、预测选项、三维“自动旋转”、关系图节点、排序把手（键盘抓起时） |
| 选中 selected | `aria-selected="true\|false"` | 标签页：强文字 + 移动指示条（JS 写 `--hs-ind-x`、`--hs-ind-w`）；命令菜单选项与 `.hs-table tr[aria-selected="true"]`：`--color-accent-quiet` 底。用填充表达，与焦点环不冲突 | 指示条 L2：`--duration-spring` + `--ease-spring` | `tabs`、命令菜单；表格行只有样式，由页面脚本设置 |
| 勾选 checked | 原生 `:checked`、`:indeterminate`；开关加 `role="switch"` | `.hs-switch` 轨道变强调色、拇指右移；`.hs-segmented` 选中项白底 + `--shadow-raised`；复选与单选用 `accent-color` | 拇指 L1–L2：`--duration-spring-fast` + spring | 开关、分段控件、复选、单选 |
| 展开 expanded | `details[open]`、`dialog[open]`、`:popover-open`；触发器上的 `aria-expanded`（阅读预览与热点由脚本写） | 手风琴箭头旋转 225°、正文高度过渡；热点放大到 `--scale-pop`；浮层与对话框出现 | L2：`--duration-state`（高度过渡只在支持 `interpolate-size` 的 Chromium 中）；对话框 L2–L3 | 手风琴、正文内目录、阅读预览、热点、对话框、抽屉 |
| 当前 current | `aria-current`：导航 `"page"`、目录 `"true"`（CSS 也认 `"location"`）、步骤 `"step"`、时间线任意值；每组只标一项 | `.hs-nav` 2px 下划线；`.hs-breadcrumb` 强文字；`.hs-pagination` 实心；`.hs-toc` 强调色左线 + ✦；`.hs-steps`、`.hs-timeline` 圆点加光环 | L1（✦ 淡入并弹出） | 导航、面包屑、分页、目录、步骤、时间线 |
| 禁用 disabled | `disabled`（移出 Tab 序列）或 `aria-disabled="true"`（仍可聚焦以便发现，但不执行） | `--opacity-disabled` + `cursor: not-allowed`；悬停与按压写成 `:not(:disabled, [aria-disabled="true"])`；分页的不可用项是 `span[aria-disabled]` 淡色文字 | 无 | 按钮、输入框、开关、分段控件、分页、轮播两端的按钮（脚本写 `aria-disabled`） |
| 忙碌 busy | 按钮 `aria-busy="true"` 并同时 `disabled`；区域用 `.hs-state[data-state="loading"]`，或 `.hs-skeleton` + 视觉隐藏的 `role="status"` | 按钮文字前的旋转圈（`--duration-spin`）+ `cursor: progress`；状态面板标题前 ◌ | 旋转圈循环，减少动态时转速降到四分之一；骨架微光只在 `data-motion-state="full"` 时运行 | 演示表单提交、页面脚本的长计算 |
| 空 empty | `.hs-state[data-state="empty"]`；表格筛选插入的 `tr.hs-table-empty`；芯片筛选的 `.hs-filter-empty`；命令菜单的 `.hs-command__empty` | 虚线框 + ○；文字写明为什么空、下一步做什么 | 无 | 表格筛选、芯片筛选、命令菜单 |
| 无效 invalid / 错误 error | 输入框 `aria-invalid="true"`；`.hs-state[data-state="error"]`；运行时插入的 `.hs-alert[role="alert"]`；`.hs-copy[data-state="error"]` | 输入框 `--color-danger` 边框 + `--color-danger-surface` 底，同一字段的 `.hs-field__error` 随之显示（前缀“✕ ”）；状态面板为危险色实线框 + ✕ | L1 边框过渡；不抖动 | `validate`、复制按钮 |
| 成功 success | `.hs-state[data-state="success"]`、`.hs-form-success`、`.hs-copy[data-state="done"]`、通知 `data-tone="success"`、预测结论 `[data-correct]` | 成功色实线框 + ✓；复制按钮文字改为“已复制”，1.8 秒后复原 | 无（通知本身 L2） | 表单、复制、预测 |
| 抓起 grabbed | `li[data-grabbed]`；键盘抓起时把手 `aria-pressed="true"` | 强调色边框、`--color-surface-raised`、`--shadow-overlay` | 拖动 L0；落位 FLIP（L3） | `reorder` |
| 激活 / 淡化 | `data-active`、`data-dim` | 关系图选中节点填强调色，非邻居 0.3 透明；`.dg-*` 讲解路径；句中图例联动图中标记 | L1 透明度过渡 | `graph`、`keys`、`.dg-*` |
| 被指向 target | `:target`；证据追踪写的 `[data-hs-traced]` | 公式块浅强调底；脚注、参考文献项转强文字；证据目标加 2px 强调色外框 | 无 | 公式、脚注、参考文献、证据追踪 |

动效状态（`data-revealed`、`data-drawn`、`data-playing`、`data-frame`、`data-tilting`）由 motion 层写，见 [动效系统](motion.md) §5、§7。

### 2.2 组合与优先级

1. 焦点环用 outline 画在最上层，选中、悬停、错误都不遮盖它。
2. 选中用填充，当前用线或圆点，焦点用环；三者可以同时出现并且彼此可辨。关系图节点也一样：选中是填充的圆点，键盘焦点是圆点外的一圈焦点环（§2.3）。
3. 禁用压过悬停与按压。
4. 错误压过成功：提交失败时，校验脚本把先前显示的 `.hs-form-success` 隐藏。
5. 不只靠颜色：芯片、复选、步骤有 ✓；错误有 ✕ 或 !；状态面板有 ○ ◌ ✕ ✓；排序有 ↑ ↓；主张强度与“必填”是文字。
6. 标签稳定：切换按钮的标签不变，状态只在 `aria-pressed` 上。需要换标签的（“播放 / 暂停”）就不用 `aria-pressed`，回放控制器即如此。

### 2.3 焦点样式的例外

| 元素 | 焦点样式 |
|---|---|
| `.hs-input`、`.hs-select`、`.hs-textarea` | 标准焦点环（2px `--color-focus`，偏移 2px）+ 1px 强调色边框 |
| `.hs-search` | `:focus-within` 时标准焦点环 + 1px 强调色边框 |
| `.hs-range` | 环画在把手上 |
| `.hs-segmented` | 环画在可见的 `span` 上（真实的 radio 透明） |
| 标签页 tab、代码块 `pre` | outline 内缩（偏移 −3px），不被滚动容器裁掉 |
| `.hs-compare-media` | 环画在分界线的圆形把手上 |
| `.gx-node` | 不画矩形 outline，改画 SVG 圆环：`--color-focus`、宽 `--focus-width`，与圆点边缘隔 `--focus-offset`（和全站焦点环同一套 token）；选中仍是填充，两者可同时出现；淡化的节点获得焦点时恢复不透明；强制颜色模式下改回 outline |

演示：状态陈列（`examples/interaction-lab/index.html#states`）（按钮（`examples/interaction-lab/index.html#st-buttons`）、选择类控件（`examples/interaction-lab/index.html#st-select`）、输入框（`examples/interaction-lab/index.html#st-inputs`）、滑杆（`examples/interaction-lab/index.html#st-slider`））。

## 3. 键盘映射

只列源码里实现了的按键；“原生”表示由浏览器提供。

### 3.1 整页

| 按键 | 条件 | 结果 |
|---|---|---|
| ⌘K / Ctrl+K | 页面加载了 `hs-navigation.js` | 打开命令菜单；已有对话框打开时按键被吞掉，不响应 |
| `/` | 页面上有 `[data-hs-command-open]`；焦点不在输入框、下拉框、多行文本或可编辑区；没有打开的对话框；没有按修饰键；读者没有关闭它 | 打开命令菜单。可关闭（WCAG 2.1.4）：命令菜单“关闭“/”快捷键”/“开启“/”快捷键”或 `HtmlStyle.slashShortcut(false \| true)`（无参数时返回当前状态），保存在 `localStorage` 键 `html-style:slash`（关闭时为 `off`）；触发器上声明过 `/` 的 `aria-keyshortcuts` 随之增删 |
| Tab / Shift+Tab | — | 第一站是“跳到正文”（`.hs-skip`） |
| Esc | 有打开的对话框、浮层或提示文字 | 关闭最上层（对话框与 `popover` 为原生行为，提示文字由 `hs-feedback.js` 处理） |

没有“上一节 / 下一节”快捷键，也没有快捷键帮助面板；不要新增单字符全局快捷键（`/` 是唯一例外，且读者可以关闭）。

### 3.2 组件

| 组件 | 按键 | 结果 | 实现 |
|---|---|---|---|
| 标签页 `data-hs="tabs"` | ← → | 循环移动并立即激活 | `hs-navigation.js` |
| | Home / End | 第一个 / 最后一个 | |
| | Tab | 离开 tablist，进入当前面板（整组只有一个 tab stop） | |
| | ↑ ↓ | 不拦截，留给页面滚动 | |
| 手风琴、正文内目录、文档导航树 `nav.hs-doctree`（`details`） | Enter / Space | 展开、收起 | 原生 |
| 窄屏站点菜单（`.hs-nav-toggle` → `dialog.hs-nav-drawer`） | Esc / Tab | 关闭并返回菜单按钮；Tab 在抽屉内循环 | 原生 + `hs-navigation.js` |
| 命令菜单 | ↑ ↓ | 移动当前项，首尾循环（`aria-activedescendant`） | `hs-navigation.js` |
| | Enter | 执行当前项；查询变化后第一项自动成为当前项 | |
| | Esc | 有查询时清空；查询为空时关闭（实测两段） | |
| | 输入法组字中 | 不处理任何按键（`isComposing` 或 keyCode 229） | |
| | Home、End、← → | 留给文本编辑 | |
| 模态对话框、抽屉（`data-hs-open`） | Esc | 关闭，焦点回到打开它的元素 | 原生 + `hs-navigation.js` |
| | Tab | 在对话框内循环，背景不可达 | 原生 |
| 阅读预览（脚注、引用、`data-hs-def`） | Enter（在链接上） | 打开预览，焦点移到预览标题 | `hs-reading.js` |
| | Esc | 关闭，焦点回到链接 | 原生 popover + 脚本 |
| | ⌘ / Ctrl / Shift + 点击 | 不拦截，按普通链接处理 | |
| 提示文字 `[data-hs-tooltip]` | 键盘聚焦 | 立即显示；聚焦期间一直显示（指针移开也不隐藏），失焦后隐藏 | `hs-feedback.js` |
| | Esc | 只隐藏提示文字；这一下 Esc 不会同时关闭下面的对话框或浮层 | |
| 可排序表格 `data-hs="table"` | Enter / Space（列头按钮） | 升序与降序切换 | `hs-data.js` |
| 表格筛选框 `[data-hs-table-filter]` | Esc | 有内容时清空 | `hs-data.js` |
| 图表 `HS.chart` | ← →（先 Tab 到图表） | 逐个 x 显示读数线并播报 | `hs-data.js` |
| | Home / End；Esc | 第一个 / 最后一个；隐藏读数 | |
| 滑杆、前后对比、回放时间轴（`input[type="range"]`） | 方向键、Home / End、PageUp / PageDown | 步进 | 原生 |
| 数字步进器 `data-hs="stepper"` | ↑ ↓（在数字输入框上）；− / + 按钮（`tabindex="-1"`） | 按 `step` 增减并播报新值与极值 | 原生 + `hs-feedback.js` |
| 海报视频 `data-hs="media"` | Enter / Space（在播放按钮上） | 原地替换为原生 `<video controls>` 并播报状态 | `hs-media.js` |
| 句中可拖数字 `.hs-var[data-hs-scrub]` | → ↑ / ← ↓；PageUp / PageDown；Home / End | 按对应输入的 `step` 增减；十步；到端点（`role="slider"`，`aria-valuetext` 取输入的值文本） | `hs-data.js` |
| 回放控制器 `data-hs="playback"` | 原生按钮、滑杆、下拉框 | 没有额外快捷键；播放按钮上 Space / Enter 切换 | `hs-motion.js` |
| 灯箱 | ← → | 上一张 / 下一张，首尾循环 | `hs-media.js` |
| | `+` 或 `=`、`-`、`0` | 放大（×1.5）、缩小、复位 | |
| | Esc | 关闭，焦点回到缩略图 | 原生 + 脚本 |
| | Enter / Space（触发器不是按钮或链接时） | 打开 | |
| 轮播 `data-hs="carousel"` | ← →（先聚焦滑道） | 横向滚动 | 原生 |
| 热点 `data-hs="hotspots"` | Enter / Space | 切换对应说明 | 原生按钮 |
| 无限画布 `data-hs="panzoom"` | 方向键（加 Shift） | 平移 40px（160px） | `hs-spatial.js` |
| | `+` 或 `=`、`-` 或 `_` | 以舞台中心缩放 ×1.25 / ×0.8 | |
| | `0` 或 Home | 适应窗口 | |
| 三维查看器 `data-hs="viewer3d"` | ← → / ↑ ↓（加 Shift） | 偏航 / 俯仰约 5°（约 15°） | `hs-spatial.js` |
| | `+` 或 `=`、`-`；`0` 或 Home | 缩放 ×1.2；复位视角 | |
| 关系图 `data-hs="graph"` | Tab | 依次进入每个节点（每个节点一个 tab stop） | `hs-spatial.js` |
| | Enter / Space；Esc | 选中或取消选中；取消选中 | |
| | 方向键 | 移到该方向上最近的相邻节点并选中 | |
| 可排序列表 `data-hs="reorder"` | Space / Enter（在把手上） | 抓起 / 放下 | `hs-spatial.js` |
| | ↑ ↓（抓起后） | 移动一位，抓取保持（实测） | |
| | Esc（抓起后） | 回到抓起时的位置（实测） | |
| 阅读深度、分段控件、单选组 | 方向键 | 移动即选中 | 原生 |

写新的按键时：方向键只在复合组件内部移动，Tab 在组件之间移动；水平组件不拦截 ↑ ↓；输入法组字期间不处理按键（`ev.isComposing || ev.keyCode === 229`）；按键说明写在可见文字里（`.hs-viewport__hint`、图注、`aria-label`），不藏在提示文字里。

演示：键盘映射总表（`examples/interaction-lab/index.html#keymap`）、标签页（`examples/interaction-lab/index.html#tabs`）、手风琴（`examples/interaction-lab/index.html#accordion`）。

## 4. 焦点管理

### 4.1 落点（已实现）

| 场景 | 焦点去向 | 实现 |
|---|---|---|
| 打开模态对话框、抽屉 | 第一个可聚焦元素，或带 `autofocus` 的元素 | 原生 `showModal()` |
| 关闭对话框（Esc、`[data-hs-close]`、单击遮罩） | 打开它的元素：脚本在 `close` 事件里归还；打开者已被删除时由浏览器决定，页面要自己指定 | `hs-navigation.js` |
| 打开命令菜单 | 输入框（实测） | `hs-navigation.js` |
| 不执行就关闭命令菜单 | 触发器（实测） | |
| 执行导航项（命令菜单） | 目标标题或元素：缺 `tabindex` 时补 `-1`，`focus({ preventScroll: true })`；地址写入 `#id`；目标在关闭的 `details` 里时先展开（实测） | |
| 执行操作项（主题、打印、复制链接……） | 打开前的焦点位置，由浏览器恢复（实测回到触发器）；“复制本页链接”在剪贴板与选区复制都被拒绝时打开一个小对话框，焦点在已选中的链接上，Esc 关闭后回到触发器 | 原生 |
| 点击目录链接 | 目标标题（同上），`pushState` 更新地址；目录在对话框（抽屉）里时先关闭对话框、清掉记下的返回目标，再聚焦标题，焦点不会回到打开抽屉的按钮（实测）；目标在关闭的 `details` 里时先展开 | `hs-navigation.js` |
| 回到顶部 | `main h1`，没有时 `main` | |
| 阅读预览打开 / 关闭 | 预览标题（`tabindex="-1"`）/ 触发链接（只在焦点位于预览内或落在 `body` 时归还） | `hs-reading.js` |
| 灯箱打开 / 关闭 | 关闭按钮 / 缩略图 | `hs-media.js` |
| 通知出现 / 消失 | 从不移动焦点 / 焦点原本在通知里时交回 `returnFocus` | `hs-feedback.js` |
| 清除芯片筛选 | 第一个芯片 | |
| 表单提交失败 | 错误汇总 `.hs-form-summary`（脚本补 `tabindex="-1"`）；没有汇总时第一个出错字段 | |
| 演示表单提交中 | 禁用按钮之前，焦点移到状态文字 `[data-hs-form-status]`（没有时脚本在按钮旁创建，`role="status"`），完成后回到按钮 | |
| 关系图方向键 | 相邻节点 | `hs-spatial.js` |
| 排序“上移 / 下移” | 被点击的按钮；项移到首位或末位、这个按钮被隐藏时，改为同一行的另一个移动按钮或把手（实测） | |

### 4.2 规则

1. 对话框只用原生 `<dialog>` + `showModal()`：不自写焦点陷阱，不给 dialog 加 `tabindex`，保留可见的关闭按钮，用 `aria-labelledby` 指向标题，放在 `data-numbered` 文章之外。
2. 记录触发器用事件目标（共享层用 `ev.target.closest(…)`），不读 `document.activeElement`：Safari 点击按钮时不让按钮获得焦点。命令菜单由快捷键打开时，记录的是当时的 `activeElement`。
3. 复合组件两种焦点技术：roving tabindex（标签页：当前 tab `tabindex="0"`，其余 `-1`）；`aria-activedescendant`（命令菜单：DOM 焦点始终在输入框）。关系图的节点各自可 Tab，不是 roving；节点多时 Tab 序列会很长，先聚类。
4. 跳过链接 `.hs-skip` 是 `<body>` 里第一个可聚焦元素，指向 `<main id="main">`，`:focus-visible` 时滑入。
5. Sticky 页眉不遮挡焦点：`html { scroll-padding-top: var(--scroll-offset) }`，`--scroll-offset` = `--header-height` 60px + `--space-5` 20px = 80px；锚点跳转与 Tab 滚动都会留出这段（实测跳转后标题顶边距视口 80px）。其他 sticky 偏移见 [layout.md](design/layout.md) §6。`--header-height` 是静态值，页眉变高时不会同步（layout.md 已知缺口 4）。
6. 可滚动区域：核心 `html-style.js` 的扫描（`HtmlStyle.scanOverflow(范围)`，不需要 `hs-code.js`）只在代码 / 终端 / 输出的 `pre`、`.hs-table-wrap`、`.hs-tree`、`.hs-chart__canvas--scroll`、块级公式真正溢出时加 `tabindex="0"`；`pre`、`div` 另加 `role="region"` 和名称（“代码：文件名”“终端：标题”“输出”“可横向滚动的表格”“文件树”“可横向滚动的图……”），`math` 保留数学语义不加 role；不再溢出（且没有焦点）时撤销自己加的部分；作者手写了 `tabindex` 的不动。宽过所在行的行内公式加 `.hs-math-scroll`（在自己的框里横滚）并同样可聚焦。窗口尺寸变化、被观察的框尺寸变化（展开 `details`、切换标签页）、字体加载后都会重新扫描；`hs-code.js` 高亮后也调用一次。
7. 脚本移动焦点时不传 `focusVisible: true`：焦点环是否出现由浏览器的启发式决定，键盘操作之后通常显示，鼠标操作之后通常不显示。
8. 页内查找与锚点：`beforematch` 时展开所在的 `details`；`hashchange` 和首次加载时展开包含目标的 `details`；打印前展开全部 `details`、移除 `hidden="until-found"`，打印后恢复。reset.css 不强制隐藏 `[hidden="until-found"]`。
9. 页面加载时不设初始焦点；不用正数 `tabindex`；可聚焦元素不放在会裁掉 outline 的 `overflow`、`clip-path` 边缘。

演示：浮层与焦点（`examples/interaction-lab/index.html#overlays`）、模态对话框（`examples/interaction-lab/index.html#modal`）、抽屉（`examples/interaction-lab/index.html#drawer`）、弹出层（`examples/interaction-lab/index.html#popover`）、工具提示（`examples/interaction-lab/index.html#tooltip`）。

## 5. 查找与定位：命令菜单、目录、筛选

### 5.1 命令菜单（`hs-navigation.js`）

- **触发**：`[data-hs-command-open]`、⌘K / Ctrl+K、`/`（§3.1，读者可关闭）、`HS.openCommand(元素)`。首次打开时生成 `dialog.hs-command[aria-label="搜索本页与命令"]`，内含 `input.hs-command__input[role="combobox"][aria-expanded="true"][aria-autocomplete="list"]`、`div.hs-command__list[role="listbox"]`（按组分为 `ul.hs-command__section[role="group"][aria-labelledby]` > 组标题 + `li[role="option"]`）和页脚里视觉隐藏的 `role="status"`。
- **索引**（每次打开菜单时从 DOM 重建）：`main` 里带 id 的 `h2`、`h3`（组“本页章节”）；带 id 的 `figure`、`table`、`.hs-equation`、`.hs-block`（组“图表与公式”，标题取 `figcaption`、`caption` 或 `.hs-block__head`，截到 80 字）；所有 `script[type="application/json"][data-hs-command-index]` 里的数组及可选的 `window.HtmlStyleSiteIndex` 站内页面索引（缺省组“其他页面”，空查询时最多列 12 条；字段 `title`、`group`、`hint`、`href`、`keywords`，`href` 不以 `#` 开头时直接跳转）；固定的“操作”组：切换主题、减少或恢复动态、暂停或继续背景动态、打印或另存为 PDF、复制本页链接（先用剪贴板，被拒绝时改用临时选区复制，两者都失败时在对话框里显示并选中链接，结果都会播报），以及页面上有 `[data-hs-command-open]` 时的“关闭 / 开启“/”快捷键”。
- **匹配**：查询与条目均做 Unicode NFKC 规范化、转小写并忽略空白与标点，对中文标题另建拼音首字母（基于 `Intl.Collator('zh-Hans-CN-u-co-pinyin')`）；按标题前缀 / 完整匹配 / 标题子串 / 关键词与组名匹配 / 拼音首字母 / 逐字子序列分级排序，同分保持索引顺序；最多 50 条；匹配段包进 `mark`。不做全拼、简繁转换或分词。
- **播报**：停止输入 400ms 后写入“n 个结果”或“没有结果”；当前项变化由读屏通过 `aria-activedescendant` 自行读出。没有结果时列表里写“没有匹配“…”的章节或命令。试试更短的词，或按 Esc 清空。”
- **指针**：只有真实的 `pointermove` 才把悬停项设为当前项，滚动列表时当前项不跳；点击执行；单击遮罩关闭。

### 5.2 目录 scrollspy（`data-hs="toc"`）

- 只处理 `a[href^="#"]` 且目标 id 存在的链接；同一时刻最多一个 `aria-current="true"`（实测）。
- **判定线** = `scrollY` + 页眉实际高度 + 24px + 视口高度 × 18%。顶边在线以上的最后一个标题是当前项；滚到距页底 4px 以内时取最后一项（末节过短也能被点亮）；位于第一个标题之上超过半屏时没有当前项。
- 标题位置缓存，`resize` 和对 `body` 的 ResizeObserver 触发重测；滚动用 rAF 合并，只在当前项变化时写 DOM。
- 当前项变化时在 `document` 上派发 `hs:section`（`detail: { id, title }`），`data-hs="floatnav"` 用它更新底部胶囊里的章节名。`.hs-rail--sticky` 侧栏自身可滚动时，脚本改它的 `scrollTop` 让当前项留在可见区，不调用会连带滚动页面的 `scrollIntoView`。
- 点击目录链接（及命令菜单跳转、回到顶部）时会立即点亮目标并暂停 scrollspy，直到平滑滚动结束（`scrollend` 或超时回退）或读者主动滚动接管，途中不再闪过中间章节。焦点处理见 §4.1。
- 没有实现：父级标题的祖先高亮、`scroll-target-group` / `:target-current` 原生增强。

### 5.3 表格排序与筛选（`data-hs="table"`，`hs-data.js`）

- **排序**：`th[data-sort]` 的内容被包进原生 `button`；点击在升序与降序之间切换，`aria-sort` 只留在当前列；`data-sort="num"` 按数值比较，单元格可用 `data-value` 提供排序键；FLIP 重排（L3，减少动态时直接换位）；播报“已按“列名”升序排列”；焦点留在按钮上。列号按表格的真实网格计算（`colspan` / `rowspan`），所以多行表头第二行里的排序按钮也排对列；正文里有合并单元格的表仍不支持。
- **筛选**：作用域（最近的 `[data-hs-table-scope]`，否则表格容器的父元素）里的 `[data-hs-table-filter]` 按整行文字即时过滤，不移动焦点；浏览器支持 CSS Custom Highlight API 时用 `::highlight(hs-match)` 高亮单元格中的匹配片段；输入框加 `data-hs-table-url` 时通过 `history.replaceState` 把查询同步到 `#q=…` 并响应 `hashchange`；`[data-hs-table-count]` 写“可见 / 总数 行”；没有匹配时插入 `tr.hs-table-empty`（一个单元格，`colspan` = 真实列数），写明查询词和清空后的总行数；表格比滚动容器宽时，提示文字钉在容器的可见宽度内（`position: sticky`），横滚到哪里都看得到；停止输入 500ms 后播报“n 行符合“…””；Esc 清空。
- 没有实现：多列排序、正文合并单元格排序、排序状态写进 URL。

### 5.4 芯片筛选（`data-hs="filter"`，`hs-feedback.js`）

- 选中的标签之间是“或”，没有选中项时显示全部；被筛选的是目标的直接子元素（`data-tags="空格分隔的标签"`）。
- 芯片外的 `[data-hs-filter-count]` 写“可见 / 总数”；放在芯片内或芯片自身（如 `.hs-chip__count[data-hs-filter-count]`）时自动写入该标签命中的条目数（单组分面计数）；空状态元素按结果取消或恢复 `hidden`；`[data-hs-filter-clear]` 在没有选中项时隐藏，清除后焦点回到第一个芯片。
- 只有读者操作才播报“n 项符合筛选”，初始化不播报；加载了 `hs-motion.js` 且允许动效时，列表更新包在视图转场里，播报在更新完成之后。

演示：命令菜单（`examples/interaction-lab/index.html#command`）、目录、回到顶部与浮动导航（`examples/interaction-lab/index.html#furniture`）、设计令牌表（`examples/interaction-lab/index.html#tokens`）（排序与筛选）、运行时功能索引（`examples/interaction-lab/index.html#finder`）（芯片筛选）。

## 6. 直接操纵与替代操作

WCAG 2.5.7 要求每个拖动操作都能用单指针、不拖动的方式完成，键盘替代不能单独满足；2.5.1 要求多指与路径手势有单指替代。

| 操作 | 出现在 | 单指针、不拖动的替代 | 键盘 | 共享层现状 |
|---|---|---|---|---|
| 拖动平移 | 无限画布 | 四个平移按钮（与方向键同一段代码）、缩小、放大、适应窗口 | 方向键 | 已实现：`hs-spatial.js` 在视窗没有这些按钮时自动生成（`data-controls="none"` 关闭） |
| 双指缩放 | 无限画布、灯箱 | `[data-pz="in\|out"]`；灯箱的放大 / 缩小按钮 | `+` `-` | 已实现 |
| ⌘ / Ctrl + 滚轮缩放 | 无限画布、三维查看器 | 同上；三维 `[data-v3="in\|out"]` | `+` `-` | 普通滚轮照常滚动页面，不劫持 |
| 滚轮缩放 | 灯箱舞台 | 放大 / 缩小按钮 | `+` `-` | 灯箱是模态，不影响页面 |
| 拖动旋转 | 三维查看器 | 四个旋转按钮（与方向键同一段代码）、缩小、放大、复位；“自动旋转”可选，减少动态时不能开启 | 方向键 | 已实现：同上，`hs-spatial.js` 自动生成 |
| 拖动排序 | 可排序列表 | 每行的“上移 / 下移”按钮 | 把手上 Space，再 ↑ ↓ | 已实现 |
| 拖动节点 | 关系图 | 不需要：节点位置不承载信息；详情区有邻居按钮 | — | — |
| 横滑翻页 | 灯箱（横向超过 60px）、轮播（原生滚动吸附） | 上一张 / 下一张按钮 | ← → | 已实现 |
| 拖动分界线 | 前后对比 | 透明的原生滑杆覆盖整张图，点按任意位置即跳过去 | 方向键 | 已实现 |
| 拖动滑杆把手 | 滑杆、回放时间轴 | 点按滑轨 | 方向键 | 原生 |
| 拖动句中数字 | `.hs-var[data-hs-scrub]` | 同一模型里的 `input[type="range"]` 必须保持可见，它就是替代 | 方向键、PageUp / PageDown、Home / End | 横向拖动 240px 走完整个范围 |
| 双击放大 | 灯箱 | 放大按钮 | `+` | 已实现 |
| 悬停 | 提示文字、句中图例、热点列表、证据追踪 | 提示：键盘聚焦也显示，内容须在别处也有；图例：聚焦即联动；热点：点按编号；追踪：`focusin` 也触发 | 聚焦 | 已实现 |
| 长按 | 不使用 | — | — | — |

指针细节：

- `touch-action: none` 只加在操作面上：`.hs-viewport__stage`（`data-static` 时恢复）、`.hs-reorder__handle`、`.hs-var[data-hs-scrub]`；前后对比是 `pan-y`，在图上纵向滑动仍滚动页面。
- 拖动都用 pointer capture。`pointercancel` 已在无限画布、灯箱、关系图、可排序列表的指针拖动、三维查看器和句中可拖数字中处理。
- `.hs-tilt` 只在 `(pointer: fine)` 且允许动效时响应，触屏没有倾斜；提示文字、证据追踪（`[data-hs-trace]`）与句中图例（`.hs-key`）的指针悬停均对触摸不响应，且带开启 / 关闭意图延时（提示文字首次 500ms、切换 120ms、隐藏 `--duration-fast`；证据追踪与句中图例进入 90ms、离开 120ms），避免指针掠过正文时闪烁；键盘聚焦一律瞬时响应并在持有焦点期间保持可见。
- **按意图显示次要控件**：标题锚点（`.hs-anchor`）与代码 / 终端复制按钮（`.hs-copy`）在桌面精细指针（`@media (hover: hover) and (pointer: fine)` 且启用 JS）下常态隐藏以降低阅读干扰，在容器 `:hover`、`:focus-within`、按钮 `:focus-visible` 及状态反馈（`[data-state="done|error"]`）时立即显示；触屏（`hover: none`）与无 JS 时始终可见，绝不隐藏核心操作。

演示：手势与替代操作（`examples/interaction-lab/index.html#touchmap`）、无限画布（`examples/interaction-lab/index.html#canvas`）、三维视图（`examples/interaction-lab/index.html#viewer3d`）、关系图（`examples/interaction-lab/index.html#graph`）、可排序列表（`examples/interaction-lab/index.html#reorder`）、前后对比（`examples/interaction-lab/index.html#compare`）、灯箱画廊（`examples/interaction-lab/index.html#gallery`）、轮播（`examples/interaction-lab/index.html#carousel`）、图片热点（`examples/interaction-lab/index.html#hotspots`）。

## 7. 反馈：播报、通知与撤销

### 7.1 `HS.announce(message, politeness)`

- 第一次调用时在 `body` 末尾创建视觉隐藏的 polite 区（`role="status"`、`aria-live="polite"`、`aria-atomic="true"`）；传 `'assertive'` 时另建一个（`role="alert"` + `aria-live="assertive"`）。
- 120ms 后先清空再写入。两个区共用一个计时器：120ms 内的多次调用只留下最后一条。
- 用在焦点所在处没有可见变化的结果上，操作结束后播一次；拖动、滚动、`HS.roll` 滚动中的数字都不逐帧播报。
- 快速变化的读数不加 `aria-live`：explorable 读数区、浮动导航的章节名、滚动数字。

内置播报：

| 触发 | 播报内容 |
|---|---|
| 主题、动效、环境开关 | “主题：浅色 / 深色 / 跟随系统”；“已减少动态效果 / 已恢复动态效果”；“背景动态已暂停 / 已继续” |
| 复制按钮 | “已复制到剪贴板”；失败时 assertive“无法访问剪贴板，内容已选中，请手动复制” |
| 命令菜单“复制本页链接” | “已复制本页链接”；剪贴板与选区复制都被拒绝时“无法访问剪贴板，链接已选中，请手动复制”（同时打开显示链接的对话框） |
| 命令菜单“关闭 / 开启“/”快捷键” | “已关闭“/”快捷键；⌘K 或 Ctrl+K 仍可打开查找” / “已开启“/”快捷键” |
| 表格排序 / 筛选 | “已按“列名”升序（降序）排列” / “n 行符合“查询””（停止输入 500ms 后） |
| 芯片筛选 | “n 项符合筛选” |
| 参数预设 / 复位 | “已应用：按钮文字” / “已恢复默认值” |
| 图表键盘读数 | “x 轴标签 = 值：系列 值，……” |
| 撤销 | `revertedMessage`，默认“已撤销” |
| 热点 | “序号：说明” |
| 阅读深度 | “阅读深度：略读 / 通读 / 细读” |
| 预测 | 结论文字（`data-right` / `data-wrong`） |
| 无限画布 / 三维查看器 | “缩放 n%，偏移 x, y” / 偏航、俯仰、缩放读数（键盘操作停止 450 / 500ms 后；无限画布的按钮操作立即播报，三维查看器的按钮与键盘一样在停下 500ms 后播报） |
| 关系图选中 | “名称：相邻 A、B” |
| 可排序列表 | 抓起、“移到第 n 位，共 N 项”、放下、取消 |
| 数字步进器 `data-hs="stepper"` | 步进后的数值（到达最小/最大值时一并播报） |
| 海报视频 `data-hs="media"` | “开始播放：…” / “视频无法播放：…” |

### 7.2 通知 `HS.toast()` 与撤销 `HS.undoable()`

- 结构：模块加载时在 `body` 末尾预先挂载唯一的 `section.hs-toaster[role="status"][aria-live="polite"][aria-atomic="false"][aria-label="通知"]`；每条 `div.hs-toast` 不再自建 live region，文本晚一帧写入以确保读屏播报，动作与关闭按钮放在 `aria-live="off"` 容器里。
- 时长：默认 5 秒；`timeout: 0` 不自动消失；**带动作的通知从不自动消失**。倒计时只在指针不在通知上、焦点不在通知里、窗口有焦点时进行；恢复时继续剩余时间，至少 1 秒。
- 不抢焦点；消失时若焦点在通知里，交回 `returnFocus`（由 `[data-hs-toast]` 触发时就是那个按钮）。
- 语气：支持 `info`、`success`、`warning`、`danger` 四种 `data-tone`，分别配图标（`i` / `✓` / `!` / `✕`）与视觉隐藏前缀（“提示：”“成功：”“注意：”“错误：”，可用 `toneLabel` 覆盖）。表单错误仍应写在字段旁或 `.hs-alert`，不单靠通知。
- 堆叠上限：`HS.toast.limit` 默认 3 条，超出时先移走最早的非动作、无焦点通知；可见通知 ≥2 条时自动出现“全部关闭”按钮（`HS.toast.dismissAll()`）。
- `HS.undoable({ apply, revert, message, undoLabel, revertedMessage, returnFocus })`：先执行 `apply()`，再给一条带“撤销”按钮的通知；点撤销时调用 `revert()` 并播报。撤销只在通知存在期间可用。可撤销的操作用它代替确认对话框；罕见、不可逆的操作用 `dialog.hs-modal[role="alertdialog"]`，初始焦点放在最不具破坏性的按钮上（组合方式见 [feedback.md](components/feedback.md)「未实现 / 组合方式」）。

### 7.3 原位反馈

- 复制按钮：成功时 `data-state="done"`、文字改为“已复制”，1.8 秒后复原；失败时 `data-state="error"`、文字“请手动复制”，并选中源文本。终端块只复制 `$ ` 开头的命令行。
- 排序箭头、筛选计数、空状态、预测结论、状态面板都把结果留在页面上；播报只是补充。

演示：通知与撤销（`examples/interaction-lab/index.html#undo`）、横幅与行内提示（`examples/interaction-lab/index.html#alerts`）、骨架屏与状态面板（`examples/interaction-lab/index.html#panels`）。

## 8. 表单与校验（`form[data-hs="validate"]`）

- 脚本给表单加 `novalidate`，用原生约束（`required`、`type`、`pattern`、`minlength`、`min` / `max` / `step`）判断，把中文错误写进同一字段的 `.hs-field__error`（补 id 并追加到输入框的 `aria-describedby`）。
- **时机**：字段失焦且已填写（或已被触碰）时校验；已经报错的字段每次输入都重新校验；提交时校验全部字段。焦点正移向本表单的提交或重置按钮时，失焦不校验，以免插入的错误文字把按钮挤离指针。
- **失败**：阻止提交，`.hs-form-summary` 写入“有 n 项需要修改”和指向各字段 id 的链接，取消 `hidden` 并获得焦点；先前显示的成功状态被隐藏。
- **演示模式** `data-hs-demo="文字"`：校验通过后不真正提交；焦点先移到状态文字、再禁用按钮（`aria-busy="true"`），约 0.9 秒后恢复按钮，显示 `.hs-form-success`（若表单没有该区域，则改为弹出成功通知，保证只有一次播报）；进行中再次提交会被忽略。
- **重置**：清除全部错误、汇总、成功状态和“已触碰”标记。
- 自定义文字用 `data-error-required`、`data-error-type`、`data-error-pattern`；长度、范围、步长有内置中文提示。每个输入都要有 `id` 和 `label[for]`，汇总里的链接依赖它们。

演示：表单与校验（`examples/interaction-lab/index.html#forms`）。

## 9. 触控目标与指针

- `--target-min`（24px）是 WCAG 2.5.8 AA 的下限：base.css 让所有 `input`、`select`、`textarea`、`button` 的最小高度等于它。
- `--target-comfort`（44px）用于主要控件和触控控件。
- **窄屏不缩小目标**：组件 CSS 没有按断点减小控件尺寸的规则。页头查找按钮在 1023.98px 以下收起文字，变成 2.5rem 宽的图标，高度不变。

| 控件 | 共享样式里的尺寸 | ≥ 24px | ≥ 44px |
|---|---|---|---|
| `.hs-button`、`.hs-stepper__button` | 最小高 44px（`--target-comfort`；步进器按钮 44 × 44px） | ✓ | ✓ |
| tab、手风琴 `summary`、`.hs-search`、输入框 / 下拉框 / 多行文本 | 最小高 44px | ✓ | ✓ |
| `.hs-range` | 可点区高 44px | ✓ | ✓ |
| `.hs-back-to-top` | 44 × 44px | ✓ | ✓ |
| `.hs-switch` | 44 × 24px（2.75 × 1.5rem），整行标签可点 | ✓ | 宽度 |
| `.hs-icon-button`、分页页码 | 2.5rem（40px） | ✓ | — |
| `.hs-chip`、页头查找按钮、通知里的按钮 | 2.25rem（36px） | ✓ | — |
| 视窗控制按钮（`.hs-viewport__controls`） | 2.25rem（36px）；粗指针（`pointer: coarse`，即触屏）时 44px（`--target-comfort`） | ✓ | 触屏 ✓ |
| 关系图节点 | 圆点直径 14–30px（随相邻数），命中区是半径至少 12px 的透明圆，即至少 24px | ✓ | — |
| `.hs-button--small`、排序“上移 / 下移”、`.hs-evidence-links a` | 2rem（32px） | ✓ | — |
| `.hs-hotspot` | 1.9rem（约 30px） | ✓ | — |
| 表头排序按钮 | 最小高 1.75rem（28px） | ✓ | — |
| `.hs-reorder__handle` | 24 × 32px | ✓ | — |
| `.hs-check` 行 | 最小高 24px，整行可点 | ✓ | — |
| 目录链接、面包屑链接 | 没有设下限（目录链接上下各 0.3rem 内边距） | 未设 | — |

句中的链接（正文链接、脚注号、引用号）属于 2.5.8 的行内例外。Interaction Lab 的 目标尺寸（`examples/interaction-lab/index.html#targets`） 表在浏览器里实测每类控件。

其他指针规则：模板的 viewport 只写 `width=device-width, initial-scale=1`，不禁止缩放；不用悬停独占信息或控件；激活放在 `click` 上（按压反馈可以在 pointerdown 时出现）。

**轻触关闭只认单击**：灯箱、抽屉、命令菜单与带 `data-light-dismiss` 的对话框，只有按下与松开都在内容以外、指针移动不超过 6px 时才关闭（`HtmlStyle.lightDismiss(dialog, isOutside)`，自定义浮层也用它）。拖动平移、滑动、拖选文字后在遮罩上松开都不算：用了指针捕获的元素，松开后的 `click` 会落在对话框自身上，只看 `click` 的目标会把拖动误判为“点了外面”。Interaction Lab 与综合 Demo 上的 15 个拖动与单击用例在 Chromium 里实测通过。

## 10. 新增交互组件的检查清单

1. **先找现成的。** 原生元素、[组件索引](components/index.md)、[Pattern 索引](patterns.md)；写清读者动作和现有机制缺什么（[evolution.md](design/evolution.md) §3.1）。
2. **无 JS 时完整。** HTML 里写好默认状态；面板不预先写 `hidden`（由脚本隐藏）；关键信息不只放在对话框、提示文字或浮层里。
3. **状态写在属性上。** 原生属性或 ARIA，没有对应时用 `data-state`；CSS 只读属性；标签不随状态变化。
4. **注册方式。** `HtmlStyle.register('名称', init)`，页面写 `data-hs="名称"`；按元素幂等，多个实例不共享隐式的全局状态；页面脚本在 `document` 的 `hs:ready` 事件里调用 API。
5. **键盘。** Tab 进入，方向键在内部移动，Home / End 到首尾，Esc 关闭最上层；输入法组字时不处理；不新增单字符全局快捷键；按键写进可见提示。
6. **焦点。** 打开、关闭、删除、移动之后显式指定落点；持有焦点的元素要被移动、隐藏或禁用时，先把焦点交出去或让它留在 DOM 里（可排序列表的按钮把条目移到首位或末位时，焦点留在被移动的条目上）；不被页眉遮挡，不被裁切。
7. **指针与悬停意图。** 拖动、多指、悬停各给一个单指针、不拖动的替代（按钮或原生控件）；`touch-action` 只加在操作面；处理 `pointercancel`；普通滚轮不劫持。按意图显示的次要控件只限 `@media (hover: hover) and (pointer: fine)` 且须支持 `:focus-within` 与触屏常显；悬停联动设开启 / 关闭短延时（键盘聚焦瞬时响应）；若引入桌面端悬浮展开的子菜单或可交互预览面板，须同时实现开启延时、关闭延时与安全三角区（以当前指针坐标与子面板上下边缘端点构成三角形，指针在三角区内向子面板移动时暂缓切换途经项）。
8. **目标尺寸。** 不小于 `--target-min`，主要控件不小于 `--target-comfort`；窄屏不缩小。
9. **反馈。** 先在原位可见；需要时用 `HS.announce`，操作结束后播一次；错误放在出错处，不进通知；可撤销的操作用 `HS.undoable`。
10. **动效。** 过渡只用 token；JS 动画先查 `HtmlStyle.motion.allowed()`；持续运动由读者启动、可暂停、离屏停止（[动效系统](motion.md)）。
11. **打印。** `print.css` 隐藏除 `.hs-thumb` 外的所有 `button`、视窗控件和传输条；剩下的静态内容要能独立读懂。
12. **验证。** 只用键盘走完主路径（焦点可见、Esc、焦点返回）；390px 宽度下用触控替代完成每个操作；减少动态；axe（打开浮层后再扫一次）；把新按键和替代操作补进本文件 §3、§6 和 Interaction Lab 的总表。

## 11. 已知缺口与测试覆盖

| # | 边界 / 未覆盖项 | 位置 | 说明与应对 |
|---|---|---|---|
| 1 | 命令菜单支持 Unicode NFKC 规范化与拼音首字母，不做全拼、简繁转换与中文分词 | `hs-navigation.js` | 用 `keywords` 补写同义词或英文别名 |
| 2 | 表格排序状态不写进 URL，不做多列排序（跨组“且”分面筛选已由 `data-hs="filter"` 原生支持） | `hs-data.js` | 表格筛选可用 `data-hs-table-url` 写入 `#q=…` |
| 3 | 未在自动化测试中覆盖：Safari 与 Firefox、真实读屏软件（VoiceOver / NVDA）、移动真机触屏与 Windows 高对比模式 | — | 重要状态同时在页面可见，避免仅依赖读屏播报 |

