# Interaction 研究

研究日期：2026-11-23。

- **交互**决定读者能提出什么问题；**动效**解释交互结果如何变化。两者共享同一份状态，各自的时长与曲线见 [motion-research.md](motion-research.md)。
- 目标环境：当前 Chrome / Safari / Firefox，离线 `file://`，经典 `defer` 脚本，无框架。
- 本文是研究与提案；采纳后的规格见 [交互系统](../../skills/html-style/references/interaction.md)，实现在 `assets/js/`，两者与本文不同之处以它们为准。

## 0. 读法

访问状态与标签沿用 motion-research.md §0：

- 访问状态：`fetched text` / `read source` / `interacted` / `not reachable`。只见到搜索摘要的来源记为 `not reachable`，不作证据。
- 标签：〔源〕来源事实；〔测〕本地 Chromium 159 实测；〔建议〕本项目建议。

取证由主研究者与并行子任务在同一会话内完成。以下来源由主研究者再次直接读取核对：

- MWG 的 scrollspy 指南；
- Scott O'Hara 的 toast 文章；
- WCAG 与 APG 中的关键数值。

## 1. 结论摘要

1. **状态只有一个真相：DOM 属性。**
   - 原生属性优先：`open`、`checked`、`disabled`、`:user-invalid`、`:popover-open`。
   - 其次是 ARIA：`aria-expanded`、`aria-pressed`、`aria-selected`、`aria-checked`、`aria-current`、`aria-invalid`、`aria-busy`、`aria-disabled`。
   - CSS 只读取这些属性，不另设 class 表示同一状态。
2. **原生优先。** 以下能力已实测可用，脚本只补其余部分：
   - `<dialog>` 的 `showModal()`：打开时焦点进入，Esc 关闭，焦点返回触发器，背景不可达〔测〕。
   - Popover API：Esc 后焦点回到触发器，隐式 `aria-expanded`，焦点顺序紧接触发器〔测〕。
   - `<details>`、`inert`、`hidden="until-found"`。

   需要脚本补齐的：roving tabindex、combobox + listbox、TOC scrollspy、通知管理、拖拽的替代操作。
3. **焦点有三条不变式。**
   - 焦点任何时候都不落到 body。删除或关闭之后，显式指定落点。
   - 焦点可见，且不被 sticky 头遮挡：`scroll-padding-top` 必须不小于头部高度〔测〕。
   - 选中态与焦点态在视觉上可区分。
4. **命令菜单**是 modal dialog 内的 `role=combobox` 输入框加 `role=listbox` 列表。
   - DOM 焦点始终留在输入框，当前项用 `aria-activedescendant` 指出。
   - IME 组合输入期间不处理按键。
   - Esc 分两段：先清空查询，再关闭。原生 search 输入在 Chromium 中正是这样〔测〕。
   - 结果数通过防抖的 status 区域播报。
5. **TOC scrollspy** 用缓存偏移的几何算法，保证同一时刻唯一的 `aria-current="true"`。
   - `scroll-target-group` + `:target-current` 只作为 Chromium 的视觉增强，`aria-current` 仍由 JS 写入。
   - 原因：两份 Chrome 资料对“浏览器是否自动暴露 aria-current”说法相反，而这里的测试方法无法判定。
6. **筛选与搜索。**
   - 控件放在表格外；即时过滤，不移动焦点。
   - “N / 总数”通过 polite status 防抖播报；空状态给出清除路径。
   - URL 状态写在 hash 中。`file://` 下 `replaceState`/`pushState` 均可用〔测〕。
7. **拖拽与缩放必须有替代。** 需要非拖拽的单指替代（WCAG 2.5.7，键盘替代不能单独满足），也需要键盘替代。`touch-action: none` 只加在操作面上。
8. **反馈。**
   - 可撤销的操作用“撤销”，不用确认框。
   - 通知只承载在别处也能找到的信息：不抢焦点，悬停、聚焦或窗口失焦时暂停。
   - 带操作的通知不自动消失。
   - 错误不放进通知。
9. **触控目标。**
   - 所有可点目标不小于 24×24 CSS px（AA）。
   - 主要控件与触控控件不小于 44×44。
   - 不禁止页面缩放。

## 2. 来源记录

### 2.1 WAI-ARIA APG（21 个模式/实践页与 2 个示例页均为 HTTP 200）

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| I1 | [Dialog (Modal)](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)、[Alert Dialog](https://www.w3.org/WAI/ARIA/apg/patterns/alertdialog/) | fetched text | **键盘**：打开时焦点进入；Tab/Shift+Tab 在对话框内循环；Esc 关闭。<br>**初始焦点**：<br>• 一般为首个可聚焦元素；<br>• 结构化内容聚焦开头的静态元素（`tabindex=-1`）；<br>• 长内容聚焦标题或首段；<br>• 不可逆操作聚焦最不具破坏性的按钮。<br>**关闭**：回到触发器；触发器已不存在时回到逻辑位置。<br>**其他**：<br>• 强烈建议 Tab 序列中有可见的关闭按钮；<br>• alertdialog 必须用 `aria-describedby` 指向消息；<br>• 只有确实阻断外部交互并在视觉上遮挡时，才设 `aria-modal`。 | **采纳**，用原生 `<dialog>` 实现。Tab 循环由浏览器处理（IT1）。 |
| I2 | [Disclosure](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/) 及 [Disclosure Navigation 示例](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/examples/disclosure-navigation/) | fetched text | 模式：Enter/Space 切换；`button` + `aria-expanded`。<br>导航示例：<br>• Esc 关闭下拉并聚焦按钮，为满足 1.4.13；<br>• 焦点离开导航区域时关闭；<br>• 方向键只是补充，不替代 Tab；<br>• 示例中的“menu”是口语含义，不用 ARIA menu 角色。 | **采纳**：站点导航与目录分组用 disclosure。 |
| I3 | [Accordion](https://www.w3.org/WAI/ARIA/apg/patterns/accordion/) | fetched text | Enter/Space 切换。<br>结构：`heading > button`，带 `aria-expanded` 与 `aria-controls`。<br>不能收起的面板设 `aria-disabled`。<br>region 角色可选；同时打开超过 6 个时避免使用。 | **采纳**；优先用 `<details>`。 |
| I4 | [Tabs](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/) | fetched text | 进入 tablist 时落到当前 tab；←/→ 切换并循环；Home/End 可选。<br>面板无加载延迟时推荐自动激活。<br>面板内没有可聚焦内容时设 `tabindex=0`。<br>水平 tablist 不监听上下键，保留页面滚动。 | **采纳**，只用于同层、互斥、即时可得的面板。 |
| I5 | [Combobox](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/)、[Listbox](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/) | fetched text | **Combobox**：<br>• DOM 焦点留在 combobox，用 `aria-activedescendant` 指示当前项；<br>• ↓ 进入弹出层，Esc 关闭（可选清空），Enter 接受，Alt+↓ 可选；<br>• “确保 JS 不干扰浏览器提供的文本编辑功能”。<br>**Listbox**：<br>• 推荐 typeahead，超过 7 项时尤其需要；<br>• 超过 5 项时“强烈推荐”Home/End；<br>• 焦点不等于选中；<br>• 不能承载链接、按钮等交互元素（改用 grid）。 | **采纳**为命令菜单与搜索建议的结构。 |
| I6 | [Menubar/Menu](https://www.w3.org/WAI/ARIA/apg/patterns/menubar/)、[Menu Button](https://www.w3.org/WAI/ARIA/apg/patterns/menu-button/)、Navigation Menubar 示例 | fetched text | menu 是“动作或功能”的列表；打开时焦点落到首项。<br>Tab 不在菜单项之间移动，而是离开并关闭菜单；Esc 关闭并回到触发器；typeahead 可选。<br>示例页警告：普通站点导航不需要 menubar 的复杂行为，应使用 Disclosure。 | **改造**：只用于动作菜单。站点导航与目录不用 menu 角色。 |
| I7 | [Tooltip](https://www.w3.org/WAI/ARIA/apg/patterns/tooltip/) | fetched text | 该模式仍在制定，没有工作组共识。<br>tooltip 本身不获得焦点；Esc 关闭。<br>指针在触发器或 tooltip 上时保持显示。<br>含可聚焦内容的悬停层应改用非模态对话框。 | **改造**：短描述用 tooltip（`aria-describedby`），其余用 toggletip。 |
| I8 | [Carousel](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/) | fetched text | 必须有“上一张/下一张”。<br>自动轮播必须有停止/开始按钮，且放在轮播内容之前。<br>键盘焦点进入或指针悬停时停止，且不自动恢复。<br>旋转按钮的标签会变化，因此不用 `aria-pressed`。 | **采纳**；html-style 默认不自动轮播。 |
| I9 | [Feed](https://www.w3.org/WAI/ARIA/apg/patterns/feed/) | fetched text | 用 Page Down/Up 在文章间移动；用 `aria-busy` 标记加载。 | **不采纳**：静态文档不做无限加载。 |
| I10 | [Grid](https://www.w3.org/WAI/ARIA/apg/patterns/grid/) | fetched text | 区分 data grid 与 layout grid；整个网格只占一个 tab stop。<br>方向键逐格移动，data grid 不环绕；Home/End、Ctrl+Home/End。<br>Enter/F2 进入单元格编辑，Esc 退出。 | **改造**：可排序表格仍用原生 table。只有需要单元格级编辑或导航时才用 grid。 |
| I11 | [Slider](https://www.w3.org/WAI/ARIA/apg/patterns/slider/)、[Multi-thumb](https://www.w3.org/WAI/ARIA/apg/patterns/slider-multithumb/) | fetched text | 方向键调 ±1 步；Home/End 到端点；PageUp/PageDown 可选大步。<br>用 `aria-valuetext` 给出可读值。<br>多拇指时，每个拇指各是一个 tab stop，Tab 顺序不随数值变化。<br>警告：触屏辅助技术可能无法合成按键事件，需在触屏设备上实测。 | **采纳**，优先用原生 `<input type=range>`。 |
| I12 | [Switch](https://www.w3.org/WAI/ARIA/apg/patterns/switch/)、[Checkbox](https://www.w3.org/WAI/ARIA/apg/patterns/checkbox/)、[Radio](https://www.w3.org/WAI/ARIA/apg/patterns/radio/)、[Button](https://www.w3.org/WAI/ARIA/apg/patterns/button/) | fetched text | **switch**：标签不随状态改变。<br>**checkbox**：支持 `mixed`。<br>**radio**：方向键移动即选中，并循环。<br>**toggle button**：用 `aria-pressed`；标签若会变化，就去掉 `aria-pressed`。<br>**按钮激活后的焦点**：打开对话框 → 进入对话框；上下文不变 → 留在按钮；进入下一步 → 到新步骤开头。 | **采纳** |
| I13 | [Toolbar](https://www.w3.org/WAI/ARIA/apg/patterns/toolbar/)、[Tree View](https://www.w3.org/WAI/ARIA/apg/patterns/treeview/) | fetched text | **toolbar**：至少 3 个控件才使用；整体一个 tab stop，←/→ 移动。<br>**tree**：→ 展开或进入子项，← 收起或回到父项；根节点超过 7 个时推荐 typeahead。<br>选中项与焦点项“必须在视觉上区分”。 | **采纳** toolbar，用于图表工具栏。<br>tree 只用于真正的可展开层级。 |
| I14 | [Developing a Keyboard Interface](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/) | fetched text | Tab 在组件之间移动，方向键在组件内部移动。<br>焦点不能落到 body。<br>页面加载时不设初始焦点，除非页面只有单一主功能。<br>选中与焦点要在视觉上区分；“选择跟随焦点”遇到需要网络请求的内容时是灾难。<br>进入复合控件的落点约定；禁用控件仍可聚焦的场景。<br>快捷键是增强，不是替代；要避开操作系统、辅助技术和浏览器的快捷键。<br>指针点击也要同步 tabindex / `aria-activedescendant`。 | **采纳**为通用规则。 |
| I15 | [Read Me First](https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/) | fetched text | 没有 ARIA 好过错误的 ARIA；角色就是承诺。<br>示例代码不面向生产环境。<br>目前还没有跨移动浏览器的标准触控交互。 | **采纳** |
| I16 | [Sortable Table 示例](https://www.w3.org/WAI/ARIA/apg/patterns/table/examples/sortable-table/) | fetched text | 排序按钮填满表头；排序提示是附在 caption 上的离屏文字；未排序列用形状符号提示。 | **采纳** |

### 2.2 HTML / CSS 平台

基线：Firefox 160、Safari 27.2（BCD 浏览器数据，2026-11-23）。

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| P1 | [MDN `<dialog>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/dialog)，及 `showModal()`、`close()` | fetched text | `closedby` 默认值：modal 为 `closerequest`，非 modal 为 `none`；`any` 增加点击外部关闭。<br>同时打开多个 modal 时，Esc 只关闭最后一个。<br>不要给 dialog 加 tabindex。<br>动态内容下，dialog 本身可能是最好的初始焦点。<br>支持：`closedby` 为 Chrome 134 / Firefox 141 / Safari 27.3（尚未进入稳定版）；`requestClose()` 为 134 / 139 / 18.4。 | **采纳**。`closedby="any"` 需要脚本回退：点击 `e.target === dialog` 时关闭。 |
| P2 | [WHATWG HTML: dialog](https://html.spec.whatwg.org/multipage/interactive-elements.html)；[whatwg/html#13118](https://github.com/whatwg/html/issues/13118)、[PR #13119](https://github.com/whatwg/html/pull/13119/files) | 规范页：fetched text（抓取在算法段之前截断，焦点算法的措辞来自搜索摘要）<br>issue 与 PR：fetched text | modal 关闭时恢复先前的焦点；非 modal 仅当焦点仍在对话框内时才恢复。<br>边界情况：没有“先前焦点”时，三引擎都会让焦点暂留在已关闭的元素上，稍后才移到 body；PR 仍未合并。 | **采纳**，并在 `close` 事件中显式恢复焦点作保护（IT1 复现了类似情况）。 |
| P3 | [MDN `inert`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/inert)（mdn/content 原始 Markdown） | read source | inert 子树不可点击、不可聚焦、不可选择，并移出无障碍树。<br>没有视觉提示，需作者自己标示。<br>Safari 的页内查找仍能找到 inert 内容。<br>支持：Chrome 102 / Firefox 112 / Safari 15.5。 | **采纳**，用于画布外面板和非模态遮罩之下的区域。 |
| P4 | MDN Popover API：[Using](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using)、[`popover` 属性](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/popover) | fetched text | `auto`：点击外部和 Esc 可关闭。<br>`manual`：不会被轻触关闭。<br>`hint`：在 Safari 稳定版中退化为 manual。<br>用 `popovertarget` 打开时：焦点顺序紧接触发器；键盘 Esc 关闭后焦点回到触发器；隐式提供 `aria-expanded` 与 `aria-details`。<br>支持：核心能力 Chrome 114 / Firefox 125 / Safari 17。 | **采纳** auto/manual。<br>**改造** hint：在 Safari 中接受 manual 行为，由 JS 处理显示与隐藏。 |
| P5 | [MDN Invoker Commands API](https://developer.mozilla.org/en-US/docs/Web/API/Invoker_Commands_API) | fetched text | 用 `commandfor` + `command="show-modal"`、`close`、`toggle-popover` 等声明式地打开和关闭。<br>支持：Chrome 135 / Firefox 144 / Safari 26.2。 | **采纳**：不依赖 JS 的打开/关闭接线。 |
| P6 | [MDN: Using interest invokers](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using_interest_invokers) | fetched text | `interestfor`：通过悬停、聚焦或长按触发；只有 Chrome 142 支持，且不在标准轨道上。 | **不采纳**（现阶段）。 |
| P7 | CSS anchor positioning（BCD 与 MDN） | read source | `anchor-name` / `position-area` / `position-try-fallbacks`：Chrome 125/129/128，Firefox 147，Safari 26。<br>Firefox 不支持锚定到经过 transform 的元素。 | **采纳**，回退为默认的居中 popover。 |
| P8 | [MDN `:focus-visible`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Selectors/:focus-visible)；[Selectors-4](https://www.w3.org/TR/selectors-4/) 中的启发式规则 | MDN：fetched text<br>Selectors-4 启发式：not reachable（仅搜索摘要） | 键盘导航，或由脚本管理焦点时，必须有焦点样式。<br>`focus({focusVisible:true})`：Chrome 145 / Firefox 104 / Safari 18.4。 | **采纳**；启发式规则由 IT3 实测补足。 |
| P9 | `:has()`（BCD） | read source | Chrome 105 / Firefox 121 / Safari 15.4。 | **采纳**，用于父容器状态（例如含 `[aria-invalid=true]` 的字段组）。 |
| P10 | [MDN `hidden="until-found"`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/hidden) | read source | 页内查找或片段导航会先触发 `beforematch`，再移除 hidden 并滚动到目标。<br>若元素被设成 `display:none`，就不会展开。<br>Safari 26.2 部分支持：不能正确滚动到匹配处。 | **采纳**。全局的 `[hidden]{display:none!important}` 必须排除 until-found（html-style 的 reset 已这样写）。 |
| P11 | [HTML: `<details name>`](https://html.spec.whatwg.org/multipage/interactive-elements.html#the-details-element) | fetched text | 规范警告：互斥手风琴会让需要同时查看多项的用户受挫；不要用 details 做 tabs 或菜单。<br>支持：Chrome 120 / Firefox 130 / Safari 17.2。 | **采纳**：默认不互斥，只有真正互斥时才加 `name`。 |
| P12 | `scroll-margin` / `scroll-padding`（BCD） | read source | 对片段导航与 `scrollIntoView` 生效：Chrome 69 / Firefox 68 / Safari 14.1。 | **采纳**（IT4）。 |
| P13 | [MDN `scroll-target-group`](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/scroll-target-group)，以及 `:target-current`（BCD） | fetched text | 让目录中的片段链接成为 scroll marker，`:target-current` 匹配“目标在视口中”的那条链接。<br>只有 Chrome 140 / 135 支持（实验性）。 | **改造**为视觉增强层。 |
| P14 | MWG [scrollspy](https://github.com/GoogleChrome/modern-web-guidance-src/blob/main/guides/ui-components/scrollspy/guide.md) | read source（主研究者直接读取） | `:target-current` 只负责视觉，“不会暴露给读屏”，必须在 `scrollend` 时用脚本同步 `aria-current="true"`。<br>目标 section 加 `tabindex="-1"`。<br>回退：IntersectionObserver，`rootMargin: -50% 0px -50% 0px`。<br>写 `:is(:target-current, .target-current)`，避免不认识的伪类让整条规则失效。<br>不要只靠颜色。 | **采纳** |
| P15 | [Sara Soueidan: CSS-only scrollspy](https://www.sarasoueidan.com/blog/css-scrollspy/) | fetched text | 页内链接用 `aria-current="true"` 就足够。<br>2025-08 时，Chrome 为 `:target-current` 自动设置 aria-current 的补丁仍在进行中。 | 背景 |
| P16 | [Chrome: What's new in web UI（I/O 2026）](https://developer.chrome.com/blog/new-in-web-ui-io26) | fetched text | 称在 `scroll-target-group: auto` 下，浏览器会自动设置 `aria-current="true"`。 | 与 P14 冲突，IT7 无法判定。**一律由 JS 写入** aria-current。 |
| P17 | [MDN `aria-current`](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-current) | read source | 一组中只标一项。<br>`true` 表示集合中的当前项，`location` 用于流程图等中的当前位置。<br>不要用它代替 `aria-selected`。 | **采纳**：目录用 `true`，导航用 `page`，步骤用 `step`。 |

### 2.3 WCAG 2.2

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| W1 | [2.5.8 Target Size (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)（AA） | fetched text | 至少 24×24 CSS px。<br>间距例外：以目标为中心的 24px 圆不与其他目标相交即可。<br>其他例外：句中链接（inline）、等价替代、浏览器控件、必要情况；密集的交互可视化可按“必要”例外处理，但强烈鼓励提供等价功能。<br>不能靠页面缩放来达标。 | **采纳**：所有目标 ≥ 24px。密集图表另配表格或列表等价物。 |
| W2 | [2.5.5 Target Size (Enhanced)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html)（AAA） | read source | 44×44，没有间距例外。 | **改造**：主要控件与触控控件 ≥ 44px。 |
| W3 | [2.4.11 Focus Not Obscured (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)（AA）；2.4.12（AAA） | fetched text / read source | 获得焦点的组件不能被作者内容完全遮住；典型来源是 sticky 头部、sticky 底部、非模态对话框。<br>WCAG 失败技术 F110：sticky 头部完全遮住焦点元素。<br>2.4.12 要求连部分遮挡都不能有。 | **采纳**（IT4）。 |
| W4 | [2.4.13 Focus Appearance](https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html)（AAA）；2.4.7 Focus Visible（AA） | fetched text / read source | 焦点指示的面积不小于 2px 粗的周长，即 4h + 4w。<br>同一像素在聚焦与未聚焦状态之间的对比度至少 3:1；内嵌式指示需要 3px。<br>在复杂背景上用双色指示（技术 C40）。 | **采纳**：2px 实线 outline 加 2px offset；图像上用双色。 |
| W5 | [2.5.7 Dragging Movements](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html)（AA） | fetched text | 拖动操作必须能用单指、不拖动完成；键盘替代与本条分开评估，不能单独满足。<br>替代不能是滑动手势。<br>示例：点击滑轨、地图上的方向按钮、卡片上的移动菜单。 | **采纳** |
| W6 | 2.5.1 Pointer Gestures、2.5.2 Pointer Cancellation（A） | read source | 多点与路径手势要有单指、非路径的替代。<br>在抬起时完成操作，或可以中止/撤销。 | **采纳**：双指缩放配 +/− 按钮；激活放在 click（抬起）上。 |
| W7 | 2.1.1、2.1.2（A）；[2.1.4 Character Key Shortcuts](https://www.w3.org/WAI/WCAG22/Understanding/character-key-shortcuts.html)（A） | read source / fetched text | 单字符快捷键（含需按 Shift 才能打出的“?”）必须能关闭、重映射，或只在聚焦时有效。<br>读屏浏览模式与语音输入容易误触。 | **改造**：命令菜单用 Ctrl/⌘K。“/”和“?”必须提供关闭开关。组件内部的 typeahead 不受此限。 |
| W8 | [1.4.13 Content on Hover or Focus](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html)（AA） | fetched text | 悬停或聚焦出现的内容须满足三点：<br>• 可关闭：不移动指针或焦点即可关闭，例如 Esc；<br>• 可悬停：指针能移到内容上；<br>• 持续：保持到触发移除、用户关闭或信息失效。 | **采纳** |
| W9 | [4.1.3 Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html)（AA） | fetched text | “正在搜索”“返回 18 条结果”“无结果”都属于状态消息，结果列表本身不是。<br>对不重要、不紧急的内容使用 alert/assertive，是计划中的失败示例。<br>“3 items”这类文本用 `aria-atomic`。 | **采纳** |
| W10 | 3.3.1、3.3.3、3.3.4、3.2.2 On Input、2.2.1 Timing Adjustable | read source | 错误要标出具体字段，并用文字描述。<br>防错：可撤销、可检查或可确认。<br>输入本身不自动改变上下文。<br>时间限制可关闭，或可调整到至少 10 倍；到期前给出至少 20 秒的延长机会；20 小时例外。 | **采纳** |
| W11 | [Technique C43](https://www.w3.org/WAI/WCAG22/Techniques/css/C43) | fetched text | 用 `scroll-padding` 避免 sticky 元素遮挡焦点，用 ResizeObserver 让数值保持同步。 | **采纳** |
| W12 | [ACT 规则 b4f0c3](https://www.w3.org/WAI/standards-guidelines/act/rules/b4f0c3/) | fetched text | viewport 中 `user-scalable=no`，或 `maximum-scale` 小于 2，即为失败。 | **采纳**：任何页面都不禁止缩放。 |

### 2.4 Headless 库与命令菜单

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| H1 | React Aria：[Building a Button Part 1](https://react-aria.adobe.com/blog/building-a-button-part-1) / [Part 2](https://react-aria.adobe.com/blog/building-a-button-part-2) / [Part 3](https://react-aria.adobe.com/blog/building-a-button-part-3) | fetched text | 原生 `:active` 在指针拖出元素后仍然匹配，会误导用户。<br>按压在滚动、移出、被遮罩打断时应取消。<br>忽略按住不放时重复触发的 keydown。<br>链接只响应 Enter，不响应 Space。<br>触屏上的 `:hover` 可能粘滞；混合设备上的 `hover` 媒体查询不可靠。<br>程序化 `focus()` 不应改变当前输入方式。<br>Safari 点击按钮时不会让按钮获得焦点，导致遮罩关闭后无法回到触发器。 | **采纳**为行为规则，用原生 JS 重写。 |
| H2 | React Aria：[FocusScope](https://react-aria.adobe.com/FocusScope)、[useLongPress](https://react-aria.adobe.com/useLongPress)、[useDrag](https://react-aria.adobe.com/useDrag)；`useTypeSelect` | fetched text；`useTypeSelect` 源码路径 404，1000ms 的值仅见搜索摘要 → not reachable | FocusScope：`contain`、`restoreFocus`、`autoFocus`。<br>长按默认 500ms，须提供键盘友好的替代。<br>键盘拖放：Enter 进入拖放模式 → Tab 选择目标 → Enter 放下，Esc 取消。 | **采纳**行为规则。<br>typeahead 缓冲时长以 H3 的源码为准。 |
| H3 | Radix Primitives：[Tooltip](https://www.radix-ui.com/primitives/docs/components/tooltip)、[Toast](https://www.radix-ui.com/primitives/docs/components/toast.md)、[Dialog](https://www.radix-ui.com/primitives/docs/components/dialog.md)、[DropdownMenu](https://www.radix-ui.com/primitives/docs/components/dropdown-menu.md)、[Accessibility](https://www.radix-ui.com/primitives/docs/overview/accessibility.md)；`menu.tsx` 源码 | fetched text + read source | **Tooltip**：delayDuration 700ms，skipDelayDuration 300ms；Tab 聚焦时立即显示。<br>**Toast**：<br>• 默认 5000ms；悬停、聚焦或窗口失焦时暂停；<br>• 不应为了等待用户回应而保持打开；<br>• 操作按钮需要 `altText`，带操作的示例用 10000ms；<br>• F8 跳到通知视口。<br>**Menu**：<br>• 最后一次输入 1s 后清空 typeahead 缓冲；<br>• 悬停 100ms 打开子菜单，指针宽限区在 300ms 后清除。 | **采纳**时长作为参考值。<br>**不采纳** F8 热键：用户无从发现。 |
| H4 | Headless UI v1：[Combobox](https://headlessui.com/v1/react/combobox)、[Dialog](https://headlessui.com/v1/react/dialog)、[Menu](https://headlessui.com/v1/react/menu) | fetched text（v2 页面抓取被截断） | Combobox 打开时焦点留在输入框；Esc 关闭并恢复原值；Tab 选中当前项并关闭。<br>需要放任意内容时，用 Popover 而不是 Menu。 | **改造**：搜索建议采用“Esc 恢复原值”；命令菜单中 Tab 不提交。 |
| H5 | [cmdk](https://github.com/pacocoursey/cmdk)：README、`index.tsx`、`command-score.ts` | read source | **ARIA**：输入框为 `role=combobox`，带 `aria-expanded`、`aria-autocomplete=list`、`aria-controls`、`aria-activedescendant`；列表为 `role=listbox`；选项为 `role=option` 加 `aria-selected`。<br>**按键**：<br>• IME 保护：`isComposing` 或 keyCode 229 时跳过；<br>• ⌘/Ctrl+↑↓ 到首尾，Alt+↑↓ 在分组间跳转；<br>• `loop` 默认关闭。<br>**结果**：每次查询变化自动选中第一项，并 `scrollIntoView({block:'nearest'})`。<br>**评分权重**：连续 1、空格后 0.9、其他分隔符后 0.8、字符跳跃 0.17、换位 0.1。<br>README：约 2000–3000 项以内性能良好。 | **采纳** ARIA 结构、按键与 IME 保护，并移植评分思路。<br>〔建议〕开启循环。 |
| H6 | Raycast 手册：[Search bar](https://manual.raycast.com/search-bar)、[Action panel](https://manual.raycast.com/action-panel) | fetched text | 排序：别名精确 → 别名前缀 → 标题模糊 → 副标题与关键词 → 使用频率。<br>Esc 先清空文本，已空时关闭；在空查询上按 Backspace 返回上一层。<br>结果右侧显示快捷键，便于学习。 | **采纳**两段 Esc、分级排序、快捷键提示。 |
| H7 | Linear：[Creating issues](https://linear.app/docs/creating-issues)；“?” 快捷键帮助 | fetched text；“?” 仅见搜索摘要 → not reachable | Cmd/Ctrl K 打开命令栏，作用于当前选择；Cmd/Ctrl Z 撤销移动。 | **改造**：命令作用于当前上下文。 |
| H8 | [Maggie Appleton: Command K Bars](https://maggieappleton.com/command-bar) | fetched text | 命令栏用可见示能换取规模；模糊搜索让用户凭相关词也能找到。 | **采纳**为依据：命令菜单只是第二条路径，不能是唯一路径。 |

### 2.5 Inclusive Components（Heydon Pickering）

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| IC1 | [Menus & Menu Buttons](https://inclusive-components.design/menus-menu-buttons/) | fetched text | ARIA menu 用于应用行为，不用于导航；推荐用目录代替下拉导航。<br>`aria-expanded` 只在点击时改变，不在聚焦时改变。<br>选择后焦点回到触发器。 | **采纳** |
| IC2 | [Tabbed Interfaces](https://inclusive-components.design/tabbed-interfaces/) | fetched text | “雏形的 tabs 只是带页内链接的目录”；tabs 不用于站点导航。<br>tab 很多时改用手风琴。<br>小屏上不要把 tabs 变成手风琴。 | **采纳** |
| IC3 | [A Todo List](https://inclusive-components.design/a-todo-list/) | fetched text | 删除了获得焦点的元素后，把焦点放到附近合适的元素；列表空了就放到标题（`tabindex=-1`）。<br>反馈放在 `role=status` 中，不用 assertive。<br>空状态可用 `ul:empty + .empty-state` 呈现。 | **采纳** |
| IC4 | [Notifications](https://inclusive-components.design/notifications/) | fetched text | 不要把焦点移到通知上。<br>同时写 `role=status` 与 `aria-live=polite`；live region 必须在内容变化之前就已存在。<br>页面隐藏时静默；消息前加类型前缀（“错误：”）。<br>示例默认 10000ms；通知只能提及在别处也能找到的信息。 | **采纳** |
| IC5 | [Tooltips & Toggletips](https://inclusive-components.design/tooltips-toggletips/) | fetched text | 不用 `title` 属性。<br>tooltip 是名称或描述，悬停和聚焦都要显示。<br>toggletip 通过点击打开，内容写进 `role=status`（约 100ms 后重新写入）；点击外部或 Esc 关闭。<br>不要把交互内容放进 tooltip。 | **采纳** |
| IC6 | Toggle Buttons / Collapsible Sections / Data Tables / Cards / A Content Slider | not reachable（只得到搜索摘要） | — | 不作证据；所述方向与 I2、I12、S6 一致。 |

### 2.6 反馈、撤销与通知

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| F1 | [NN/g: Confirmation Dialogs](https://www.nngroup.com/articles/confirmation-dialog/) | fetched text | 常规操作不要用确认框。<br>按钮写明具体动作（“删除文件 / 保留文件”），不要默认“是”。<br>“输入 DELETE”只用于最罕见、最危险的操作；应尽力提供撤销。 | **采纳** |
| F2 | [NN/g: User Control and Freedom](https://www.nngroup.com/articles/user-control-and-freedom/) | fetched text | 需要清晰的“紧急出口”；支持撤销与重做，快速连续操作需要多步撤销。<br>批评几秒后就消失的撤销 snackbar。 | **采纳** |
| F3 | [NN/g: Indicators, Validations, and Notifications](https://www.nngroup.com/articles/indicators-validations-notifications/) | fetched text | toast 只适合被动通知，用来显示错误很糟糕：一位用户因错误 5 秒后消失而白等了 5 分钟。 | **采纳**：错误不进通知。 |
| F4 | [NN/g: Error-Message Guidelines](https://www.nngroup.com/articles/error-message-guidelines/) | fetched text | 错误放在出错处附近。<br>不能只用颜色或动画表示。<br>不要过早报错：空字段失焦就报错显得敌意。<br>保留用户输入，并给出修正建议。 | **采纳** |
| F5 | [NN/g: Designing Empty States in Complex Applications](https://www.nngroup.com/articles/empty-state-interface-design/) | fetched text | 不要留下全空的区域，例如写“所选日期范围内没有可显示的记录”。<br>加载中不要先显示“无记录”。<br>提供直接的下一步。 | **采纳** |
| F6 | [NN/g: Applying Filters](https://www.nngroup.com/articles/applying-filters/) | fetched text | 两种模式：批量应用与交互式应用；交互式在停顿 1–2 秒后应用。<br>等待时让结果区整体变暗，不要逐项闪烁。<br>用户还在操作筛选时，不要让页面跳动。 | **改造**：本地数据即时更新；播报做防抖。 |
| F7 | [NN/g: Data Tables](https://www.nngroup.com/articles/data-tables/) | fetched text | 表格的四类任务：查找、比较、查看/编辑、操作。<br>筛选生效时要有明显指示；冻结表头；列重排不能只靠拖拽。 | **采纳** |
| F8 | [NN/g: Response Times — The 3 Important Limits](https://www.nngroup.com/articles/response-times-3-important-limits/) | fetched text | 0.1s 内感觉是即时的；超过 1s 需要忙碌指示；超过 10s 需要百分比进度并能中断。 | **采纳**：同步计算不伪造 loading。 |
| F9 | [Raskin: Never Use a Warning When you Mean Undo（ALA）](https://alistapart.com/article/neveruseawarning/) | fetched text | 习惯会让警告失效，输入确认词也一样。 | **采纳** |
| F10 | [MDN: ARIA live regions](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Guides/Live_regions) | fetched text | assertive 只用于紧急、关键的消息。<br>先建立 live region，再更新内容；写在初始标记中最可靠。<br>`role=status` 冗余加上 `aria-live=polite`；`role=alert` 不要再加 `aria-live`，否则 iOS VoiceOver 会重复朗读。 | **采纳** |
| F11 | [MDN `ariaNotify()`](https://developer.mozilla.org/en-US/docs/Web/API/Element/ariaNotify) | read source | 优先级 normal/high；常常只朗读最近一条消息。 | **改造**：先检测再用；回退到预置的 live region。 |
| F12 | [Scott O'Hara: A toast to an accessible toast…](https://www.scottohara.me/blog/2019/07/08/a-toast-to-a11y-toasts.html) | fetched text（主研究者直接读取） | toast 属于状态消息，放进 `role=status` 或 `role=log`。<br>一般不应包含交互控件；若含“撤销”，同一操作必须在页面主体中也能完成（例如删除项原位显示“撤销”），或者有通知历史。<br>popover 本身不是 live region，modal 打开时它是 inert 的。 | **采纳** |
| F13 | [Roselli: Defining 'Toast' Messages](https://adrianroselli.com/2020/01/defining-toast-messages.html) | fetched text | live region 必须在渲染时就存在，且不能 `aria-hidden` 或 `display:none`。<br>自动消失违反 2.2.1，除非可调整或可延长。<br>替代方案：消息收纳处（“toast warmer”）、静态消息、干脆不发消息。 | **采纳** |
| F14 | [Primer: Accessible notifications and messages](https://primer.style/accessibility/toasts/) | fetched text | “Toasts pose significant accessibility concerns and are not recommended for use.” | **采纳**：优先用不言自明的原位反馈。 |
| F15 | MWG [persistent-toast-notifications](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-components/persistent-toast-notifications) | read source（子任务） | 用 `popover=manual`，优先持久显示；若定时，焦点在内时暂停。<br>容器 `role=region aria-label`；有关闭按钮；不抢焦点；手动关闭后焦点移到下一条或回原位。<br>不在 modal 内部或背后显示通知；通知中的控件只能是别处已有操作的快捷方式。 | **采纳**为通知基线。 |
| F16 | [Lloydi: Celebrating with The Perfect Toast](https://vispero.com/resources/celebrating-with-the-perfect-toast/)（备份在 a11y-tools.com） | fetched text | 纯文本通知 = live region + 用户可调的时长。<br>带关闭按钮或控件的应当作对话框处理：移动焦点，不再放进 live region。<br>新建 live region 后等 250ms 再写内容；超过 3 条时提供“全部关闭”。 | **改造**：html-style 不做“对话框式通知”，带操作的通知按 F12 处理。 |
| F17 | [MDC-web snackbar `constants.ts`](https://github.com/material-components/material-components-web/blob/master/packages/mdc-snackbar/constants.ts) | read source | 自动关闭默认 5000ms，范围 4000–10000ms；打开动画 150ms，关闭 75ms。 | 时长校准 |
| F18 | [Carbon Notification](https://carbondesignsystem.com/components/notification/usage/) | fetched text | toast 默认持久，也可配置 5 秒后自动关闭；可操作的通知持久显示、最多一个操作、Esc 关闭。 | **采纳**“带操作即持久” |
| F19 | [Roselli: Where to Put Focus When Deleting a Thing](https://adrianroselli.com/2023/08/where-to-put-focus-when-deleting-a-thing.html) | fetched text | 删除后把焦点移到“前一个同类控件”或其分组容器；获得焦点的元素要有有用的名称。 | **采纳** |
| F20 | M3 snackbar（m3.material.io）、M2 snackbars（m2.material.io） | not reachable（只返回 JS 提示） | — | 改用 F17、F18 |

### 2.7 指针、触控与目标尺寸

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| T1 | [MDN Pointer events](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events)；[`setPointerCapture`](https://developer.mozilla.org/en-US/docs/Web/API/Element/setPointerCapture) | read source | 浏览器决定把交互当作平移或缩放时，会触发 `pointercancel`。<br>触摸自带隐式捕获，在 up/cancel 时释放；在 DOM 中移动元素后再调用 `setPointerCapture`。 | **采纳** |
| T2 | [MDN `touch-action`](https://developer.mozilla.org/en-US/docs/Web/CSS/touch-action) | read source | `manipulation` = pan-x + pan-y + pinch-zoom，并去掉双击缩放。<br>手势开始后再改动不生效。<br>`none` 可能妨碍浏览器缩放。 | **改造**：`none` 只用于画布与拖动把手；横向滑动面用 `pan-y pinch-zoom`。 |
| T3 | [MDN: Pinch zoom gestures](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events/Pinch_zoom_gestures) | fetched text | 按 pointerId 缓存事件，用 `Math.hypot` 计算距离。示例在 body 上写了 `touch-action:none`。 | **采纳**计算方法；**不采纳**页面级的 `none`。 |
| T4 | [Chrome: Making touch scrolling fast by default](https://developer.chrome.com/blog/scrolling-intervention) | fetched text | Chrome 56 起，window/document/body 上的 touchstart/touchmove 监听默认 passive。 | **采纳**：除需要 `preventDefault` 的地方外，一律 `{passive:true}`。 |
| T5 | [Apple HIG: Accessibility](https://developer.apple.com/design/human-interface-guidelines/accessibility) | fetched text | iOS 控件默认 44×44 pt，最小 28×28 pt。<br>为手势提供按钮替代；尽量不用限时界面元素。 | **采纳** |
| T6 | [Android: Touch target size](https://support.google.com/accessibility/android/answer/7101858) | fetched text | 至少 48×48dp（约 9mm），彼此间隔 8dp。 | **采纳** 8px 间隔 |

### 2.8 目录、筛选、排序、拖放

| # | 来源 | 访问 | 关键要点 | 决策与理由 |
|---|---|---|---|---|
| S1 | [Docusaurus `useTOCHighlight.ts`](https://github.com/facebook/docusaurus/blob/main/packages/docusaurus-theme-common/src/hooks/useTOCHighlight.ts) | read source | 监听 scroll 与 resize，不用 IO，不节流；偏移量为导航栏高度。<br>算法：找到第一个顶部位于偏移线以下的标题；它在视口上半部时就是当前项，否则当前项是它的前一个；所有标题都在偏移线以上时，取最后一个。 | **改造**：缓存偏移量，rAF 合并，加入“滚到底取最后一项”。 |
| S2 | [Bootstrap 5.3.3 `scrollspy.js`](https://github.com/twbs/bootstrap/blob/v5.3.3/js/src/scrollspy.js) | read source | IO：`rootMargin 0px 0px -25%`，thresholds `[0.1, 0.5, 1]`，按滚动方向取舍；只设置 class，不设 `aria-current`。 | **不采纳**：结果依赖滚动历史，区段之间可能没有当前项。 |
| S3 | CSS-Tricks: Table of Contents with IntersectionObserver | not reachable（机器人验证） | — | — |
| S4 | MDN（fred/yari）的目录实现 | not reachable（猜测的路径 404，GitHub API 403） | — | — |
| S5 | Stripe 文档的实际行为 | 未尝试 | — | — |
| S6 | [Roselli: Sortable Table Columns](https://adrianroselli.com/2021/04/sortable-table-columns.html) | fetched text | `aria-sort` 只放在当前排序列的 `<th>`；其他列直接移除，而不是设 none。<br>`<th>` 内放按钮；箭头靠形状而非颜色区分。<br>可选：用 live region 播报排序，1 秒后清空。<br>筛选控件放在表格外。<br>macOS VoiceOver 与 TalkBack 不播报排序变化。 | **采纳** |
| S7 | MWG [sortable-table](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/sortable-table)、[dynamic-sort](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/dynamic-sort) | read source（子任务） | 表头 `<th scope=col>` 内放 `<button type=button>`；`aria-sort` 只在当前列，不写 none，不放在按钮上；不要把按钮标签改成“升序排序”。<br>首次排序为升序；焦点留在按钮上；播报“按 X 排序，方向，N 行”。<br>比较用 `Intl.Collator({numeric:true, sensitivity:'base'})`，读取原始 `data-value`；用 `moveBefore` 移动现有行。<br>不要给表格加 `aria-live`。<br>超过几百项不做转场，约 1000 项以上要虚拟化。 | **采纳** |
| S8 | MOJ Design System：[Filter](https://design-patterns.service.justice.gov.uk/components/filter/)、[Filter a list](https://design-patterns.service.justice.gov.uk/patterns/filter-a-list/) | fetched text | 已选条件显示为可移除的标签，并提供“清除筛选”；选项标签带计数，如“Blue (18)”。<br>长选项列表用自动完成。<br>研究发现：有人会尝试从列标题筛选。<br>默认不跨会话保留筛选。 | **采纳** |
| S9 | [GOV.UK accessible-autocomplete `status.js`](https://github.com/alphagov/accessible-autocomplete/blob/main/src/status.js) | read source | `statusDebounceMillis = 1400`。<br>两个交替的 `role=status` 节点，使相同文本也能再次被播报。<br>输入框未聚焦时保持静默。 | **采纳**防抖与交替节点。 |
| S10 | [MDN `<mark>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/mark)、[CSS Custom Highlight API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API) | read source | `<mark>` 适合标出搜索匹配，但没有对应的角色；Highlight API 不改 DOM，也没有语义。 | **改造**：视觉高亮用 Highlight API 或 `<mark>`；匹配数通过 status 播报。 |
| S11 | MWG [search-hidden-content](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/search-hidden-content)、[accessible-error-announcement](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/accessibility/accessible-error-announcement) | read source（子任务） | 折叠内容用 `<details>` 或 `hidden="until-found"`，配合 `beforematch` 同步 `aria-expanded`。<br>`:user-invalid` 匹配之前，保持 `aria-invalid="false"`。<br>提交失败时，焦点移到第一个错误字段或错误摘要。 | **采纳** |
| S12 | [Salesforce UX: 4 Major Patterns for Accessible Drag and Drop](https://medium.com/salesforce-ux/4-major-patterns-for-accessible-drag-and-drop-1d43f64ebf09) | fetched text（子任务） | 列表排序：做成 listbox，提示“按空格键重新排序”；播报“已抓起 / 当前位置 1/4 / 已放下 / 已取消”。<br>画布移动按网格进行。<br>在列表之间移动用菜单按钮。<br>一维调整尺寸用隐藏的 range。<br>原文用 assertive 播报。 | **改造**：改用 polite。 |
| S13 | [dnd-kit Accessibility](https://docs.dndkit.com/guides/accessibility) | fetched text | Space/Enter 抓起与放下，方向键移动（默认 25px），Esc 取消。<br>用 `aria-roledescription` 加说明文字；在开始、经过、结束、取消时播报。<br>“用位置而不是索引描述”。 | **采纳** |
| S14 | Atlassian Pragmatic DnD：[Accessibility guidelines](https://atlassian.design/components/pragmatic-drag-and-drop/accessibility-guidelines)、[Design guidelines](https://atlassian.design/components/pragmatic-drag-and-drop/design-guidelines) | fetched text | **可访问性**：<br>• 总要有替代：按钮打开内联的结果菜单，复杂移动用对话框表单；<br>• 名称包含对象，如“将任务‘洗碗’移到待办顶部”；<br>• 避免方向键式的控制；完成后焦点回到触发器。<br>**视觉**：<br>• 只能拖动时，把手至少 24×24；<br>• 拖动源 opacity 0.4，预览不旋转，放置指示为 2px 线。 | **采纳** |
| S15 | MWG [drag-and-drop](https://github.com/GoogleChrome/modern-web-guidance-src/tree/main/guides/ui-behaviors/drag-and-drop) | read source（子任务） | **指针**：只在把手上设 `touch-action:none`；用 pointer capture；Esc 取消。<br>**放置**：显示放置标记，而不是实时推开其他项；松手时 `moveBefore`。<br>**键盘**：可见的移动控件或操作菜单是“最佳默认”。<br>**播报**：仅当位置真的改变时用 polite 播报。<br>**完成后**：先 `scrollIntoView({block:'nearest'})`，再 `focus({preventScroll:true})`。 | **采纳** |
| S16 | [WebAIM: Skip Navigation Links](https://webaim.org/techniques/skipnav/) | fetched text | 跳转链接是第一个可聚焦元素，文字为“跳到主要内容”。<br>聚焦前移出屏幕，但不能用 `display:none`。<br>目标为 `<main>`，一个通常就够。 | **采纳**。 |

### 2.9 早期调研沿用的来源

| # | 来源 | 访问 | 要点 | 决策 |
|---|---|---|---|---|
| V1 | [Bret Victor: Explorable Explanations](https://worrydream.com/ExplorableExplanations/) | fetched text（早期调研） | 读者可以修改作者的假设，观察论证随之变化。 | 保留“参数 → 模型 → 正文/图/表”的单向数据流。 |
| V2 | [Red Blob Games: A* introduction](https://www.redblobgames.com/pathfinding/a-star/introduction.html) | fetched text（早期调研） | 直接操纵与逐步执行并用。 | 保留 |
| V3 | [d3-zoom](https://d3js.org/d3-zoom) 与 [zoom.js](https://github.com/d3/d3-zoom/blob/main/src/zoom.js) | fetched text / read source（早期调研） | 视图变换与数据分离；过滤输入；约束边界。 | 保留（§10） |

## 3. 本地实测（Chromium 159，headless）

环境与限制同 motion-research.md §3：

- 浏览器：Playwright 驱动的 HeadlessChrome 159.0.8154.6。
- 夹具以 `file://` 打开。
- 输入用真实的键盘与鼠标事件模拟。
- 未覆盖：Safari、Firefox、触屏设备、读屏软件。

| # | 项目 | 结果 | 含义 |
|---|---|---|---|
| IT1 | `<dialog>` `showModal()` | **初始焦点**<br>• 无论鼠标还是键盘打开，都落到首个可聚焦元素。<br>• 有 `autofocus` 时遵从它。<br>• 没有可聚焦内容时落到 dialog 本身。<br>**关闭**<br>• Esc 关闭，焦点回到触发器；关闭按钮同样。<br>• 触发器在打开期间被删除时，Esc 关闭后焦点停在已关闭对话框内的按钮上（不可见）。<br>**Tab 循环**：输入框 → 离开文档（activeElement 为 body，即浏览器界面）→ 关闭按钮 → 输入框；背景页面始终不可达。<br>**`closedby="any"`**：点击背景关闭，焦点回到触发器。<br>**`show()`（非 modal）**：焦点移入对话框，关闭后回到触发器；Esc 不关闭。<br>**`requestClose()`**：先触发 `cancel`（本例中 `cancelable=true`）；`preventDefault()` 后对话框保持打开。<br>**search 输入**：modal 内有值的 search 输入，第一次 Esc 只清空值，不触发 cancel；第二次 Esc 才关闭。 | 不必自己写焦点陷阱。<br>触发器可能被删除时，必须显式指定落点。<br>两段 Esc 在 Chromium 中是原生行为；其他浏览器需要实测，因此脚本仍应显式实现。 |
| IT2 | Popover（popover 位于 DOM 末尾） | 点击触发器打开后，焦点仍在触发器；无障碍树中触发器暴露 `expanded: true` 与 details 关系。<br>从触发器按 Tab 直接进入 popover 内的第一个控件。<br>在 popover 内按 Esc 关闭，焦点回到触发器。<br>焦点在内部时点击外部：关闭，焦点落到 body。<br>Tab 离开 popover 时，它保持打开。 | 菜单类浮层需要自行处理 focusout 关闭（I2）。<br>点外部关闭后焦点落到 body 符合用户意图，可以接受。 |
| IT3 | `:focus-visible` | 鼠标点击按钮：false。<br>Tab：true。<br>鼠标点击文本框：true。<br>鼠标交互后程序化 `focus()`：false。<br>`focus({focusVisible:true})`：true。<br>键盘交互后程序化 `focus()`：true。 | 由键盘命令触发焦点移动时，显式传 `focusVisible: true`。 |
| IT4 | sticky 头部（80px） | 没有 `scroll-padding-top` 时：Tab 到被头部遮住的按钮不会滚动，按钮仍被遮住（顶边 40px，小于头部底边 80px），触发 2.4.11。<br>设 `scroll-padding-top: 100px` 后：Tab 与程序化 focus 都会滚动到可见处（顶边 439px）。<br>`scrollIntoView()` 后顶边为 100px。 | `scroll-padding-top` 必须不小于头部高度，是必需项。 |
| IT5 | `hidden="until-found"` | 片段导航触发 `beforematch`，移除 hidden，并滚动到目标。 | 可用于长文的折叠区段；前提是全局 `[hidden]` 规则排除 until-found。 |
| IT6 | `inert` | 对 inert 子树中的按钮调用 `focus()` 无效。 | 画布外面板用 inert。 |
| IT7 | `scroll-target-group` / `:target-current` | 滚动到第二节、页底、页顶时，分别匹配第 2、3、1 条链接。<br>CDP 无障碍树中，即使显式写了 `aria-current` 的对照链接也不显示 current 属性，因此无法判断浏览器是否自动暴露。 | 结论不确定 → 一律由 JS 写入 `aria-current`（P14）。 |
| IT8 | 点击目录片段链接 | activeElement 变为 body，但下一次 Tab 落到目标区段内的第一个可聚焦元素。 | Chromium 会移动顺序导航的起点，不必强行聚焦标题。<br>命令菜单跳转则需要聚焦目标（§7）。 |
| IT9 | `file://` 下的 history 与 storage | `replaceState('?q=…')`、`replaceState('#…')`、`pushState('#…')` 都可用。<br>localStorage 可用，而且所有 `file://` 页面共享同一份存储：另一页面能读到之前页面写入的值。 | 筛选状态可以写进 URL。<br>“最近使用”记录要按路径加命名空间，并说明本机所有离线页面都能读到。 |
| IT10 | `Intl.Segmenter`、`moveBefore`、`ariaNotify`、`CSS.highlights` | 均存在。 | Chromium 中可作为增强；其他浏览器以 BCD 为准。 |

## 4. 状态模型

### 4.1 状态表

| 状态 | 含义 | 视觉信号 | 语义 / 属性 | 键盘 | 触控 / 指针 | 动效 |
|---|---|---|---|---|---|---|
| default | 可以操作 | 边框、底色或下划线让控件本身可辨认，不靠 hover 才显形 | 原生元素或正确的 role | 处在 Tab 序列中 | ≥ 24px；主要控件 ≥ 44px | — |
| hover | 指针指向 | 局部色调变化或下划线加粗；光标 | 无（纯指针状态） | 无 | 触屏上可能不出现或粘滞（H1）；不承载信息 | L1，160ms，standard |
| focus-visible | 键盘焦点所在 | 2px 实线 outline 加 2px offset，与未聚焦状态对比 ≥ 3:1；图像上用双色环 | `:focus-visible`；脚本移动焦点时用 `focus({focusVisible})` | Tab 或方向键 | 点击文本框也显示（IT3） | 立即出现，不做过渡 |
| active（按下中） | 正在按下 | 下移 1px 或缩放 0.97，颜色加深 | `:active`（注意：拖出元素后仍可能匹配，H1） | Space/Enter 按下时 | pointerdown；滑出则取消 | L1，100ms |
| pressed（切换按钮） | 开或关 | 实底或图标变化；**文字不变** | `aria-pressed="true\|false"` | Space/Enter | 点按 | L2，160–250ms |
| selected | 集合中的当前选择 | 实底加粗体或指示条，不只靠颜色；与焦点环可区分 | `aria-selected`（tab、option、gridcell、treeitem） | 方向键移动；手动模式下 Space/Enter 选择 | 点按 | L2，250ms；指示条位移可用 spring |
| checked | 勾选；mixed 为部分 | 勾号；mixed 用横线 | 原生 `checked` / `indeterminate`；或 `aria-checked="true\|false\|mixed"`；开关用 `role=switch` | Space | 整行标签可点 | L1/L2，160ms |
| expanded | 已展开 / 已收起 | 指示箭头旋转，内容出现 | 原生 `details[open]`；按钮 `aria-expanded` + `aria-controls`；popover 隐式提供 | Enter/Space；Esc 关闭浮层 | 点按 | L2，250ms；reduce 下瞬时 |
| current | 导航中的当前位置 | 粗体加侧边指示条 | `aria-current="page\|step\|location\|true"`，每组只标一项 | — | — | L1，160ms（颜色） |
| disabled | 暂不可用 | 降低对比但文字仍可读；光标 not-allowed；说明原因 | `disabled`：移出 Tab 序列。<br>`aria-disabled="true"`：保留可聚焦以便发现，但不执行（I14 列出适用场景） | 前者不可聚焦；后者可聚焦但无动作 | 无反馈，或提示原因 | 不做 hover/active 反馈 |
| read-only | 可读可复制，不可编辑 | 没有编辑框外观 | `readonly`；grid 中用 `aria-readonly` | 可聚焦 | — | — |
| loading / busy | 等待结果 | 超过 1s 才显示指示（F8）；按钮文字说明进行中的动作 | 更新区域设 `aria-busy="true"`；有进度用 `<progress>`；完成后 status 播报 | 保留焦点；超过 10s 可取消 | — | 不定进度为 linear 旋转；reduce 下减速或改静态文字 |
| empty | 没有内容或没有匹配 | 说明为什么为空，并给出下一步（清除筛选、去某处） | 文字在 DOM 中；结果数通过 status 播报 | 清除按钮可达 | — | 无动效，或 L2 淡入 |
| error / invalid | 输入或操作有误 | 图标加文字加边框，不只靠红色；放在字段附近 | 在 `:user-invalid` 匹配后才设 `aria-invalid="true"`；`aria-describedby` 指向错误文字；提交失败时焦点到首个错误或错误摘要（S11） | 焦点移到错误处 | — | L2，250ms 出现；**不抖动** |
| success | 操作已完成 | 原位确认（按钮文字或条目状态），必要时提供撤销 | `role=status` 播报；状态在原位持久可见 | 焦点不动 | — | L2 |
| grabbed（拖拽中） | 已抓起，等待放下 | 源项 opacity 0.4，加阴影；目标位置显示 2px 线（S14） | 把手 `aria-pressed="true"`（键盘抓取模式）；polite 播报位置 | Space/Enter 抓起和放下；方向键移动；Esc 取消 | 把手 ≥ 24px；`touch-action:none` 只在把手上 | L0 跟随；落位用 spring |
| drop-target | 可放置的位置 | 背景变化加插入指示线 | — | 方向键选择目标 | — | L2，250ms |

### 4.2 组合与优先级

1. **焦点环永远在最上层。** 用 outline 绘制，选中、hover、错误状态都不能遮盖它。
2. **选中与焦点可区分**（I13、I14）。选中用填充或粗体，焦点用环。
3. **禁用压过 hover/active。** 交互样式写成 `:not(:disabled, [aria-disabled="true"])`。
4. **状态之间的优先级。**
   - 错误压过成功。
   - loading 期间不显示按压反馈，但保留焦点。
   - hover 不等于 selected，current 也不等于 selected。
5. **不能只用颜色表达状态**（F4、P14）。同时用形状、粗细、图标或文字。
6. **标签保持稳定**（I12）。switch 与 toggle button 的标签不随状态变化。标签需要变化时（“播放/暂停”），就不再用 `aria-pressed`（I8、motion P6）。

### 4.3 实现约定

- **CSS 只读属性。** 例如 `[aria-pressed="true"]`、`[aria-expanded="true"]`、`[aria-selected="true"]`、`[aria-current]`、`[aria-invalid="true"]`、`[aria-busy="true"]`、`[open]`、`:popover-open`、`:user-invalid`；父容器状态用 `:has()`。
- **ARIA 没有对应属性的状态**（例如区域加载中、拖拽中）统一写 `data-state="loading|dragging|…"`。
- **三类状态划分**：`model`（内容数据）、`view`（缩放、筛选、选择）、`playback`（步号、播放中）。
  - 渲染只从状态派生。
  - 每个状态只有一个拥有者。
- **指针激活放在 click（抬起）上**（W6）。按压的视觉反馈可以在 pointerdown 时出现。

## 5. 键盘映射

### 5.1 通用约定

- **Tab 与方向键。** Tab / Shift+Tab 在组件之间移动；方向键在复合组件内部移动（I14）。
- **方向与环绕。**
  - 水平组件用 ←/→，垂直组件用 ↑/↓。水平 tablist 不拦截 ↑/↓，以保留页面滚动。
  - 需要环绕的：tabs、radio。可选环绕的：menu、toolbar、layout grid。不环绕的：data grid。
- **Home/End** 移到首尾项。tree 与 slider 必须支持；listbox 超过 5 项时强烈推荐（I5）。
- **Esc 只关闭最上层的浮层**，并把焦点交回触发器。
- **typeahead。** 1 秒内连续输入的字符拼成一个查询（H3 源码）；重复输入同一个字符时在同首字母的项之间循环（H3）。
- **按键重复。** 按住不放产生的重复 keydown 不触发激活（H1）。
- **组件进入的落点**（I14）：
  - 当前或已选中的项：radio、tabs、listbox、tree；
  - 首项：menubar、toolbar；
  - 上次聚焦的项：grid。

### 5.2 组件表

| 组件 | 使用场景（不使用场景） | 原生优先 | 键盘 | 焦点 |
|---|---|---|---|---|
| 按钮 / 切换按钮 | 执行动作；切换状态用 `aria-pressed`，标签不变 | `<button>` | Enter、Space 激活；忽略按键重复 | 打开对话框 → 进入对话框；上下文不变 → 留在按钮（I12） |
| 链接 | 导航，包括页内锚点 | `<a href>` | 只有 Enter | 页内跳转后，Tab 从目标处继续（IT8） |
| Disclosure | 显示或隐藏一块内容：目录分组、注释、补充细节 | `<details>/<summary>`；或 `<button aria-expanded>` | Enter/Space | 焦点留在触发器；下拉式浮层按 Esc 关闭并回到按钮；焦点离开区域时关闭（I2） |
| Accordion | 多个可折叠区段，默认不互斥（P11） | `<details>`；真正互斥时才加 `name` | Enter/Space；Tab 按顺序进入 | 焦点留在标题按钮 |
| Tabs | 同层、互斥、即时可得的面板（不用于站点导航或顺序内容，IC2） | `role=tablist/tab/tabpanel` | ←/→（循环）、Home/End；面板即时可得时自动激活，否则 Enter/Space | 单个 tab stop（roving）；Tab 离开后进入面板；面板内无可聚焦内容时设 `tabindex=0` |
| 模态对话框 | 必须先完成的任务：lightbox、命令菜单、确认 | `<dialog>` + `showModal()`；声明式打开用 `commandfor` | Esc 关闭；Tab 由浏览器在对话框与浏览器界面之间循环（IT1） | 打开时：首个可聚焦元素，或 `autofocus`，或静态标题；关闭时：回到触发器，触发器已删除时显式指定 |
| Alert dialog | 罕见、不可逆的破坏性确认 | `<dialog role=alertdialog aria-describedby>` | 同上 | 初始焦点放在最不具破坏性的按钮上（I1） |
| 非模态浮层 / toggletip | 补充说明、脚注预览、工具栏弹层 | `popover`（auto）+ `popovertarget` 或 `commandfor` | Enter/Space 打开；Esc 关闭；Tab 从触发器直接进入浮层（IT2） | Esc 后回到触发器（IT2）；点击外部关闭后焦点在 body，可以接受 |
| Tooltip | 一句话以内、没有交互内容的描述 | `popover="hint"`（Safari 稳定版暂无）+ JS | 聚焦即显示；Esc 关闭；悬停 700ms 后显示，在相邻触发器之间移动时 300ms（H3） | 焦点留在触发器；触发器用 `aria-describedby` 关联 |
| 动作菜单（menu button） | “更多操作”类的动作列表；**不用于站点导航或目录**（I6、IC1） | `button[aria-haspopup=menu][aria-expanded]` + `role=menu` | Enter/Space/↓ 打开并落到首项，↑ 打开并落到末项；菜单内 ↑/↓、Home/End；字符 typeahead；Esc 关闭；Tab 离开并关闭 | 打开时落到首项；关闭时回到按钮 |
| Listbox（单选） | 从一组选项中选一个，选项内没有交互元素 | 优先 `<select>`；自定义用 `role=listbox/option` | ↑/↓、Home/End、typeahead；单选时选择可以跟随焦点 | 进入时落到已选项，否则首项 |
| Combobox | 搜索建议、命令菜单 | `<input>` + `role=combobox` + listbox | ↓ 进入或移动；↑；Enter 接受；Esc 先清空再关闭；不拦截文本编辑键 | DOM 焦点始终在输入框；用 `aria-activedescendant` 指示当前项 |
| Radio group / 分段控件 | 互斥选项 | `<input type=radio>` + `<fieldset>` | Tab 进入时落到已选项；方向键移动即选中并循环；Space 选中 | 单个 tab stop（原生行为） |
| Checkbox（含 mixed） | 多选；父项三态 | `<input type=checkbox>` + `indeterminate` | Space | — |
| Switch | 只有开和关，立即生效 | `<input type=checkbox role=switch>` | Space（Enter 可选） | 标签不变 |
| Slider | 连续数值、时间轴 scrub、前后对比 | `<input type=range>` | ←/↓ −1 步，→/↑ +1 步；Home/End；PageUp/PageDown 大步 | `aria-valuetext` 带单位；多拇指各占一个 tab stop |
| Toolbar | 3 个以上相关控件，例如图表工具栏 | `role=toolbar` | ←/→（可循环）、Home/End | 单个 tab stop（roving）；进入时落到首个或上次聚焦的控件 |
| Tree | 真正的可展开层级；普通嵌套目录不用 | `role=tree/treeitem/group` | → 展开或进入子项，← 收起或回到父项；↑/↓、Home/End、typeahead；`*` 展开同级 | 选中与焦点在视觉上可区分 |
| 可排序表格 | 比较数据 | `<table>` + `<th scope=col><button>` | Tab 到排序按钮，Enter/Space 排序 | 焦点留在按钮；`aria-sort` 只放在当前列（S6、S7） |
| Data grid | 需要单元格级编辑或导航的表 | `role=grid` | 方向键逐格移动（不环绕）、Home/End、Ctrl+Home/End；Enter/F2 编辑；Esc 退出编辑 | 单个 tab stop；单元格或其中唯一的控件获得焦点 |
| 轮播 / 画廊 | 同类媒体的浏览 | scroll-snap 容器 + 上/下一张按钮 | 按钮激活后焦点不移动；容器可聚焦后可用方向键滚动 | 自动轮播：焦点进入或悬停即停止，且不自动恢复（I8） |
| Lightbox | 放大查看媒体 | `<dialog>` | Esc 关闭；画廊中可用 ←/→ 切换（可选）；Tab 到关闭按钮 | 关闭后回到缩略图 |
| 时间轴回放 | 演示一个过程 | range + 播放/暂停 + 步进按钮 | 遵循 range 的键位；在播放按钮上用 Space 切换 | 标签在“播放/暂停”之间切换时不用 `aria-pressed` |
| 平移缩放画布 | 关系图、地图 | 可聚焦容器（`role=group` + 名称 + 说明）加按钮 | 方向键平移；+/− 缩放；0 或 Home 复位；Shift 加大步长 | 状态输出在操作结束后更新，不逐帧播报（§10） |
| 拖拽排序 | 调整列表顺序 | 每项一个“移动”菜单按钮；可选键盘抓取模式 | 抓取模式：Space/Enter 抓起，↑/↓ 移动，Space/Enter 放下，Esc 取消 | 放下后焦点在被移动的项上 |
| 全局快捷键 | — | — | Ctrl/⌘K 打开命令菜单；“/”聚焦搜索；“?”打开快捷键帮助。单字符快捷键必须能关闭（W7），且焦点在可编辑区域时不生效 | — |

## 6. 焦点管理规则

1. **焦点不落到 body**（I14）。指定落点的顺序：
   - 关闭对话框或浮层 → 回到触发器；
   - 触发器已被删除 → 回到逻辑上的下一个位置（IT1 显示 Chromium 会把焦点留在不可见元素上）；
   - 删除条目 → 前一个同类控件，否则后一个，否则所在分组的标题（`tabindex=-1`）（F19、IC3）；
   - 筛选结果中焦点所在的项消失 → 回到搜索框，或结果区标题。
2. **对话框。**
   - 用 `showModal()`，并保留可见的关闭按钮（I1）。不要给 dialog 加 tabindex（P1）。
   - 初始焦点：
     - 默认为首个可聚焦元素（IT1）；
     - 命令菜单用 `autofocus` 放在输入框上；
     - 长内容放在静态标题上（`tabindex=-1`）；
     - alertdialog 放在最不具破坏性的按钮上。
   - 不自写焦点陷阱：原生行为允许 Tab 到浏览器界面，但页面背景始终不可达（IT1）。
   - 在 `close` 事件中显式恢复焦点，作为 P2 边界情况的保护。
3. **记录触发器。** 打开浮层时，用 `event.currentTarget` 记录触发器，不要读 `document.activeElement`。原因：Safari 点击按钮时不让按钮获得焦点（H1）。
4. **复合组件的焦点技术**（I14、I5）：

   | 技术 | 适用 | 不适用 |
   |---|---|---|
   | roving tabindex：当前项 `tabindex=0`，其余 `-1`，用 `focus()` 移动；浏览器会自动把聚焦项滚入视图 | tabs、toolbar、radio、tree、menu、grid；条目是真实可聚焦控件的场景 | 输入框必须保留 DOM 焦点的场景 |
   | `aria-activedescendant`：DOM 焦点留在容器或输入框；需要自己绘制焦点样式，并自己滚动到视图内 | combobox + listbox，即命令菜单与搜索建议 | dialog 类型的弹出层（APG：dialog 不支持 activedescendant） |

5. **跳转链接。** 页面第一个可聚焦元素是“跳到正文”，聚焦时可见，目标为 `<main>`（S16）。
6. **sticky 头部。** 写 `html { scroll-padding-top: calc(var(--header-height) + 1rem); }`，用 ResizeObserver 同步 `--header-height`（W11）。IT4 证明这是必需的，不是锦上添花。
7. **片段导航与目录。** 被目录或命令菜单指向的 section 加 `tabindex="-1"`（P14）。
   - 点击目录链接：不强制移动焦点，Chromium 会移动顺序导航起点（IT8）。
   - 命令菜单跳转：要把焦点移到目标（§7.10）。
8. **程序化焦点。** 由键盘命令引起的焦点移动，用 `focus({ focusVisible: true })`（IT3）。滚动由别处负责时，加 `preventScroll: true`。
9. **View transition 不管焦点。** VT 完成（`finished`）或被跳过后再移动焦点（motion-research §9.4 与其实测 T3）。
10. **顺序。** 不用正数 tabindex（I1、I14）；DOM 顺序就是阅读和视觉顺序。
11. **不被遮挡。** 通知和 sticky 底栏不能盖住焦点元素（W3）。
12. **不被裁切。** 可聚焦元素上不用 `overflow:hidden`、clip-path 或 mask 裁掉焦点环；需要裁切时，把焦点环画到父元素上（motion P6）。
13. **页面加载时不设初始焦点**（I14）。例外：页面只有单一主功能。
14. **隐藏面板用 `inert`**（IT6），不再用 `aria-hidden` 加 tabindex 的组合。

## 7. 命令菜单规格

**7.1 用途。** 快速跳转到章节、图表、表格、术语、页面，并执行少量动作（切换减少动态、复制本节链接等）。它是第二条路径：所有目标都必须也能通过可见的导航到达（H8）。

**7.2 触发。**

- 一个可见按钮：“搜索与跳转（Ctrl K）”，带 `aria-keyshortcuts="Control+K Meta+K"`。
- 全局 Ctrl/⌘+K。它与浏览器的搜索快捷键冲突，属于 APG 允许的“有意冲突”：功能常用、浏览器功能罕用、存在替代路径（I14）。
- “/” 可选：只在焦点不处于可编辑区域时生效，并提供关闭开关（W7）。

**7.3 结构**

```html
<dialog class="command" aria-labelledby="cmd-title" data-command>
  <h2 id="cmd-title" class="visually-hidden">搜索与跳转</h2>
  <input type="search" role="combobox" aria-expanded="true" aria-controls="cmd-list"
         aria-autocomplete="list" autocomplete="off" enterkeyhint="go"
         autofocus placeholder="章节、图表、术语或命令">
  <p class="visually-hidden" role="status" aria-live="polite" aria-atomic="true" data-command-status></p>
  <div id="cmd-list" role="listbox" aria-label="结果">
    <div role="presentation">
      <div id="g-sec" role="presentation" aria-hidden="true">章节</div>
      <div role="group" aria-labelledby="g-sec">
        <div role="option" id="opt-1" aria-selected="true">…</div>
      </div>
    </div>
  </div>
  <button type="button" data-command-close>关闭</button>
</dialog>
```

- `aria-activedescendant` 不写空值：有结果时由脚本设为当前选项的 id，无结果时移除该属性。
- 分组结构采用 cmdk 的做法（H5）。
- 选项是 `role=option`，不是链接（I5：listbox 不能承载交互元素）。导航由 Enter 或点击执行。

**7.4 索引。** 打开时（或首次打开时）从 DOM 构建：

- 带 id 的 h2–h4：分组“章节”，上下文为所在上级标题；
- 带 id 和 caption 的 figure 与 table；
- `<dfn>` 术语；
- 导航链接，按 href 去重；
- 注册的命令。

每条记录为 `{id, label, keywords, group, href | action, context}`。跨页索引必须内联为 `<script type="application/json">`：`file://` 下浏览器不允许用 fetch 读取本地文件（已知限制，未单独实测）。

**7.5 匹配与排序**（〔建议〕，综合 H5 与 H6）

1. **规范化**：`s.normalize('NFKC').toLocaleLowerCase()`；标点与空白统一为空格；“&”视为“and”（S8）。
2. **分级打分**：

   | 匹配方式 | 分数 |
   |---|---|
   | 标签或别名精确匹配 | 1.0 |
   | 前缀匹配 | 0.9 |
   | 词首匹配。拉丁文按空格分词；中文用 `Intl.Segmenter('zh', {granularity:'word'})` 切分（IT10，三引擎均支持） | 0.8 |
   | 连续子串 | 0.7 |
   | 模糊子序列：移植 cmdk 的权重（连续 1、空格后 0.9、其他分隔符后 0.8、跳字 0.17、换位 0.1），缩放到 (0, 0.6] | ≤ 0.6 |

   关键词低一级，上下文（所属章节名）最低。
3. **同分**按文档顺序。如启用“最近使用”，最近项乘以 1.1，上限不超过下一级。
4. **限制**：不支持拼音（离线环境没有词典）；中文按字符的子序列可以匹配。
5. **规模**：每组最多显示 8 条，总计 50 条。文档规模远低于 cmdk 的 2000–3000 项，所以每次输入同步计算，不做防抖。

**7.6 键盘**（DOM 焦点始终在输入框）

| 键 | 行为 |
|---|---|
| ↓ / ↑ | 移动当前项（〔建议〕循环）；更新 `aria-activedescendant` 与 `aria-selected`；当前项 `scrollIntoView({block:'nearest'})` |
| Ctrl/⌘+↓ / ↑ | 第一项 / 最后一项（H5） |
| Alt+↓ / ↑ | 跳到下一个 / 上一个分组（H5） |
| Home / End | 留给文本编辑，移动光标（I5：不干扰原生文本编辑） |
| Enter | 执行当前项。查询变化时自动选中第一项，因此 Enter 执行最佳匹配（H5） |
| Esc | 查询非空：清空并重新显示默认列表（显式实现，`preventDefault()`）。查询为空：关闭对话框（H6、IT1） |
| Tab | 在输入框与关闭按钮之间移动，不提交 |
| Backspace（空查询） | 若有嵌套页，返回上一层（H5、H6） |
| IME 组合中 | 所有快捷处理都跳过：`event.isComposing \|\| event.keyCode === 229`（H5）。中文输入必需 |

**7.7 指针与触控。**

- 只在真实发生 `pointermove` 时把悬停项设为当前项，避免列表滚动时跟随指针跳动（H5）。
- 点击或轻触执行。
- 列表可滚动；移动端软键盘的回车键显示为“前往”（`enterkeyhint="go"`）。

**7.8 状态**

| 状态 | 呈现 |
|---|---|
| 初始（空查询） | 最近使用（如有）加本页大纲 |
| 输入中 | 分级结果 |
| 无结果 | 显示“没有匹配“{q}”的条目。可尝试章节名、图表编号或英文术语。”；焦点留在输入框；status 播报“无结果” |
| loading / error | 不存在：索引是本地的，因此不伪造这些状态（F8） |

**7.9 播报。**

- 预置一个 `role=status`。用户最后一次按键 1000ms 后，写入“{n} 个结果，第一项：{label}”（〔建议〕；GOV.UK 用 1400ms，S9）。
- 当前项变化时，读屏会通过 `aria-activedescendant` 自动朗读，不再额外播报。
- 相同文本要再次播报时，交替使用两个节点（S9）。

**7.10 执行与焦点。**

- **导航项**：
  1. 关闭对话框；
  2. 改 `location.hash`，或调用 `scrollIntoView`；
  3. 把焦点移到目标 section 或标题（`tabindex=-1`，`focus({focusVisible:true})`）。sticky 头部由 `scroll-padding` 处理。
- **动作项**：执行后关闭对话框，用 status 播报结果。
- 只有在没有执行任何项（Esc 或关闭按钮）时，才把焦点还给触发器。

**7.11 最近使用（可选）。**

- 存在 `localStorage`，键名按文档路径加命名空间：`html-style:recent:<pathname>`，最多 5 条。
- 提供“清除最近记录”。
- 注意：`file://` 下所有本地页面共享同一份存储（IT9），不要存敏感信息。

**7.12 动效。**

- 对话框进入：L2，250ms，opacity 加 `--scale-enter`。退出：160ms。
- 结果列表的变化不做动画，打字必须感觉即时（F8 的 0.1s 界限）。
- reduce 下只保留淡化。

**7.13 验收**

- 打开时焦点在输入框。
- Esc 两段式。
- 关闭后焦点回到触发器；跳转后焦点落在目标上。
- 中文输入法组合期间按 Enter 不执行。
- 无结果时有文字和播报。
- 窄屏下全屏或接近全屏，结果可滚动。
- 键盘与鼠标交替操作时，当前项不乱跳。

## 8. TOC scrollspy 规格

**8.1 结构。**

```html
<nav aria-label="本页目录"><ol><li><a href="#s1">…</a><ol>…</ol></li></ol></nav>
```

- 当前链接写 `aria-current="true"`（P17）。
- 视觉上用粗体加侧边指示条，不只用颜色（P14）。
- 被指向的 section 加 `tabindex="-1"`。

**8.2 算法**（〔建议〕，改造自 S1）

```js
let tops = [];                                       // 每个标题的文档坐标（缓存）
const measure = () => { tops = headings.map(h => h.getBoundingClientRect().top + scrollY); };
function currentIndex() {
  const root = document.documentElement;
  if (scrollY + innerHeight >= root.scrollHeight - 2) return tops.length - 1;  // 滚到底：取最后一节，解决末节过短
  const line = scrollY + headerHeight() + innerHeight * 0.1;                 // 阈值线：头部下方 10% 视口处
  let lo = 0, hi = tops.length - 1, ans = -1;                                // 二分：最后一个 top ≤ 阈值线
  while (lo <= hi) { const m = (lo + hi) >> 1; if (tops[m] <= line) { ans = m; lo = m + 1; } else hi = m - 1; }
  return ans;                                                                // -1：位于第一个标题之前，没有当前项
}
```

- scroll 回调用 rAF 合并，只在当前项变化时改写 DOM。
- 以下时机重新测量：`resize`、ResizeObserver 回调（观察 `main`）、`document.fonts.ready`、`<details>` 展开后。
- 与中线 IO 方案（P14 的回退方案）相比：几何算法不需要 section 包裹，结果不依赖滚动历史，并能处理过短的末节。代价是每帧一次二分查找。

**8.3 原生增强。**

- 当 `CSS.supports('scroll-target-group: auto')` 成立时：
  - 目录加 `scroll-target-group: auto`；
  - 样式写成 `a:is(:target-current, [aria-current="true"])`（P14 的 `:is()` 技巧）；
  - **不再运行自己的算法**，改为在 `scrollend` 时读取 `:target-current`，同步 `aria-current`（P14）。
- 否则运行 §8.2。
- 两套算法不同时运行，避免同时高亮两条链接。

**8.4 点击。**

1. 立即把被点击的链接设为当前项。
2. 暂停 scrollspy，直到 `scrollend`；1000ms 超时兜底。这样避免平滑滚动途中当前项来回闪烁（motion-research 实测 T10）。
3. 导航仍走原生片段跳转，保留历史记录与 `:target`。
4. reduce 下没有平滑滚动。

**8.5 目录自身滚动。** 目录可滚动时，用直接设置 `toc.scrollTop` 的方式让当前项保持可见。不要对链接调用 `scrollIntoView`：它会同时滚动页面。

**8.6 窄屏。**

- 目录收进顶部的 `<details>`，或一个“本页目录”按钮打开的 popover / dialog。
- 当前章节名可以显示在折叠按钮上。

**8.7 嵌套。** 当前 h3 与其父级 h2 同时高亮：父级用 `data-ancestor` 样式，不写 `aria-current`，保证每组只有一项是当前（P17）。

**8.8 验收。** 逐项检查：

- 页顶、页中、末节过短、页底时的当前项；
- 点击时不闪烁；
- 带 hash 加载页面；
- resize 与字体替换；
- 点击后按 Tab 的落点；
- reduce 下的行为。

## 9. 筛选、搜索与排序（表格与列表）

1. **布局**
   - 控件放在结果上方、表格之外（S6）。
   - 搜索框为带 `<label>` 的 `type=search`。
   - 分面用 checkbox 组或 select，选项带计数，如“类型（18）”（S8）。
   - 已生效的条件显示为可移除的标签，并提供“清除全部”（S8、F7）。
   - 结果附近显示“显示 18 / 240 条”，分母始终是完整的数据集。
2. **行为**
   - 本地数据交互式即时过滤（F6 的交互模式；不需要 1–2 秒延迟）。
   - 保持滚动位置与控件焦点；不把焦点移到结果（W10，3.2.2）。
   - 不要做成会刷新页面的提交表单。
3. **播报**
   - 预置一个 `role=status aria-live=polite aria-atomic=true`。
   - 最后一次变化 1000ms 后，写入“显示 18 条，共 240 条”或“没有匹配结果”（〔建议〕；S9 用 1400ms）。
   - 表格本身不加 `aria-live`（S7）。
4. **空状态**
   - 写明当前条件，并给出清除路径：“没有符合‘…’的记录。[清除筛选]”（F5）。
   - 计算尚未完成时，不显示“无结果”（F5）。
5. **匹配高亮**
   - 用 `<mark>` 或 Highlight API（S10），不改变可访问名称。
   - 匹配数在 status 中给出。
6. **排序**（S6、S7、I16）
   - 结构：`<th scope=col><button type=button>`；`aria-sort` 只放在当前列，其余列移除。
   - 操作：首次排序为升序，再次点击切换方向；焦点留在按钮上。
   - 播报：“按年份降序，24 行”。
   - 比较：`Intl.Collator(undefined, {numeric:true, sensitivity:'base'})`，读取原始 `data-value`。
   - 移动行：支持时用 `moveBefore`（Chrome 133 / Firefox 144，Safari 暂无），否则 `append`。
   - 转场：几百行以内用 VT `match-element` 或 FLIP，400ms；reduce 下不做（motion §9.7）。
7. **键盘**
   - 搜索框内 Esc 清空（显式实现）。
   - “/”聚焦搜索框（可选，可关闭，W7）。
   - 其余用 Tab 顺序到达。
8. **URL 状态**
   - 输入时用 `history.replaceState` 写入 `#q=…&type=…`，不写 `pushState`，避免产生大量历史记录。
   - 加载时解析 hash。`file://` 可用（IT9）。
   - 默认不写 localStorage，不跨会话保留（S8）。
9. **规模**
   - 约 1000 条以内，切换 `hidden` 即可。
   - 更多时考虑虚拟化（S7）。
10. **可被页内查找**
    - 折叠内容用 `<details>` 或 `hidden="until-found"`，Ctrl+F 仍能找到（S11、IT5）。
    - 不用 `display:none`。

## 10. 拖拽与缩放：键盘与单指替代

### 10.1 平移缩放画布

- **指针**
  - 在背景上拖动平移：使用 pointer capture，`touch-action: none` 只加在 viewport 上。
  - 双指缩放：按 pointerId 缓存事件，用 `Math.hypot` 计算距离（T3）。
  - 滚轮缩放只在按住 Ctrl/⌘ 时，或进入明确的“探索模式”后生效，避免劫持页面滚动。
- **单指替代**（W5、W6）：+/− 按钮、复位按钮、四个方向的平移按钮，以及“点击节点即居中”。
- **键盘**
  - viewport 可聚焦：`tabindex=0`，`role=group`，带名称与操作说明（`aria-describedby`）。
  - 方向键平移，+/− 缩放，0 或 Home 复位，Shift 加大步长。步长为〔建议〕：平移 40px，缩放 1.25 倍。
- **状态**
  - 输出“缩放 150%”；拖动或滚轮结束 500ms 后再更新文本，不逐帧播报（S15）。
  - 缩放范围限制在 0.5–4 倍，平移有边界；复位按钮始终可见（V3）。
- **reduce**：按钮触发的缩放立即生效，不做动画；双指缩放仍然直接跟随（A7：可保留 pinch-to-zoom）。

### 10.2 拖拽排序

- **始终可见的替代**：每项一个“移动”菜单按钮，提供“上移 / 下移 / 移到顶部 / 移到底部”（S14、S15）。名称包含对象本身，例如“移动‘步骤 3’”（S14）。
- **键盘抓取模式**（可选，S13、S12）
  - 聚焦把手 → Space/Enter 抓起（把手 `aria-pressed="true"`）→ ↑/↓ 移动 → Space/Enter 放下；Esc 取消并恢复原位。
  - polite 播报：“已抓起‘步骤 3’，位置 3/5” → “位置 2/5” → “已放下，位置 2/5” / “已取消”。用位置而不是索引描述（S13）。
- **指针**
  - 把手 ≥ 24×24（S14）；`touch-action:none` 只加在把手上；使用 pointer capture；处理 `pointercancel`（T1）。
  - 用插入指示线表示落点，不实时推开其他项（S15）。拖动源 opacity 0.4（S14）。
  - 指针拖动中按 Esc 也能取消（S15）。
- **完成**
  - 用 `moveBefore` 落位（不支持时用 `insertBefore`）。
  - 先 `scrollIntoView({block:'nearest'})`，再 `focus({preventScroll:true})`（S15）。
  - FLIP 250ms；reduce 下瞬时。
  - 同时在原位或通知中提供“撤销”（§11）。

### 10.3 滑杆与 scrub

- 一律用原生 `<input type=range>`：点击滑轨直接跳转，满足 W5。
- `aria-valuetext` 带单位，例如“第 12 步，共 40 步”或“1.5 秒”。
- 时间轴回放 = range + 播放/暂停 + 上一步/下一步。

### 10.4 长按与滑动

- **长按**：尽量不用。确需使用时，阈值 500ms（H2），并提供可见的替代和说明。
- **滑动**：只作为原生 scroll-snap 的增强，配按钮；滑动面使用 `touch-action: pan-y pinch-zoom`（T2）。

### 10.5 指针卫生

- 处理 `pointercancel`（浏览器接管平移或缩放时触发，T1）。
- 按 `pointerId` 跟踪单个指针，结束时释放 capture。
- 按压的视觉反馈可以在 pointerdown 出现，执行放在 click 上（W6）。
- 指针移出或页面滚动时取消按压（H1）。
- 除需要 `preventDefault` 的场合外，监听一律 passive（T4）。

## 11. 撤销、通知与 aria-live

### 11.1 选择反馈形式

1. **先给原位、持久的反馈**（F14）。例如按钮文字变为“已复制”，条目状态改变。
2. **可撤销的操作**（移除条目、清除筛选、排序、标记）：立即执行，并提供“撤销”，不弹确认框（F1、F9、F2）。撤销首先放在原位：被删除的项原地替换为“已移除 · 撤销”（F12）。
3. **罕见且不可逆的破坏性操作**：用 alertdialog 确认。按钮写明动作（“删除文件 / 保留”），初始焦点放在最不具破坏性的按钮上（F1、I1）。
4. **错误**：放在出错位置附近，持久显示；提交失败时有错误摘要。不进通知（F3、F4、F18）。
5. **系统或后台的提示**（静态文档中很少）：进入通知区。

### 11.2 通知（toast）规格

- **容器**：初始 HTML 中就有通知区：`<section aria-label="通知">`，内含 `<div role="status" aria-live="polite" aria-atomic="true">`。live region 必须事先存在（F10、F13）。
- **位置**：底部；不遮挡焦点元素和主要控件（W3）。modal 打开期间不显示，排队等它关闭（F12、F15）。
- **内容**：先写文字，最多一个操作（F18）。这个操作必须在别处也能完成（F12、F15）。
- **时长**
  - 带操作的通知：**不自动消失**，直到用户关闭或被下一条替换（F18、F13、W10 的 2.2.1）。
  - 纯确认类通知：只有当同一信息在原位也可见时，才可以自动消失。〔建议〕6000ms（介于 F17 的 4000–10000ms 与 F18 的 5s 之间），悬停、聚焦或窗口失焦时暂停（H3）。
- **焦点**：不移动焦点（IC4、F12）。关闭按钮写 `aria-label="关闭通知"`。焦点在通知区内时，Esc 关闭当前通知；手动关闭后，焦点移到下一条或回到原位置（F15）。
- **堆叠**：最多 3 条；达到 3 条时提供“全部关闭”（F16）。
- **动效**：进入 L2 250ms，8px 位移，enter 曲线；退出 160ms 淡出，exit 曲线；reduce 下只淡化。MDC 打开 150ms / 关闭 75ms 可作校准（F17）。

### 11.3 aria-live 使用

| 区域 | 用途 | 规则 |
|---|---|---|
| `role=status`（隐式 polite、atomic） | 结果数、已复制、已保存、排序变化、命令执行结果 | 冗余加上 `aria-live=polite`（F10）；用户停顿后再写入（1000ms 防抖） |
| `role=alert`（assertive） | 只用于紧急且关键的消息；静态文档中几乎不需要 | 不再另加 `aria-live`，否则 iOS VoiceOver 会读两遍（F10）；滥用属于 4.1.3 的计划失败示例（W9） |
| `role=log` | 有顺序、需要回看的消息，例如时间轴的步骤日志 | 只追加（F13） |
| `aria-busy` | 分多步更新的区域 | 完成后必须设回 `false`（I9） |

**通用规则**

1. live region 在初始 HTML 中预置，只改其文本内容（F10）。
2. 相同消息需要再次播报时，交替使用两个节点（S9），或先清空、约 100ms 后再写（IC5）。
3. 不逐帧播报拖动坐标或滚动位置；在操作结束、位置真正改变后再播报（S15）。
4. `document.hidden` 时静默（IC4）。
5. 错误消息带类型前缀，例如“错误：”（IC4）。
6. `ariaNotify()` 只作渐进增强（F11）：`if (el.ariaNotify) el.ariaNotify(msg); else region.textContent = msg;`。Chromium 159 支持（IT10）。

### 11.4 撤销的实现

- **状态快照**：每个组件维护内存中的历史栈，存 `model` 状态的快照，并支持连续多步撤销（F2）。
- **快捷键**：在组件内部可选支持 Ctrl/⌘+Z（I14 列出的通用快捷键）。
- **恢复**：撤销后恢复状态，焦点回到被恢复的条目或“前一个同类控件”（F19）。
- **有效期**：撤销一直可用，直到离开页面，不随通知消失。

## 12. 触控目标与手势

| 规则 | 值 | 依据 |
|---|---|---|
| 所有可点目标 | ≥ 24×24 CSS px；句中的链接例外，但目录、标签、图标按钮不属于句中链接 | W1 |
| 主要控件与触控控件 | ≥ 44×44 | W2、T5 |
| 相邻目标间距 | ≥ 8px | T6 |
| 密集的交互图表 | 可按“必要”例外处理，但须提供表格或列表等价物 | W1 |
| hover | 不用 hover 独占信息或控件；tooltip 同时支持聚焦，触屏上改用 toggletip | W8、IC5、H1 |
| 多点、路径手势 | 提供单指、非路径的替代 | W6 |
| 拖动 | 提供单指、非拖动的替代，并另有键盘替代 | W5 |
| 激活时机 | 抬起时执行；移出或滚动则取消 | W6、H1 |
| 页面缩放 | 不写 `user-scalable=no`，`maximum-scale` 不小于 2 | W12 |
| `touch-action` | 控件用 `manipulation`；`none` 只给画布与拖动把手；横向滑动面用 `pan-y pinch-zoom` | T2 |
| 监听 | touch 与 wheel 监听默认 passive | T4 |
| 文本选择 | 不在全局设 `user-select:none` | H1 |
| 遮罩的触发器 | 用 `event.currentTarget` 记录，以应对 Safari 不聚焦被点击的按钮 | H1 |

## 13. 反模式

| 反模式 | 问题 | 替代 | 依据 |
|---|---|---|---|
| 用 ARIA menu/menubar 做站点导航或目录 | 承诺了复杂键盘行为，读屏会进入应用模式 | disclosure 加链接列表 | I6、IC1 |
| 用 tabs 做站点导航或承载顺序阅读的内容 | 隐藏内容，打断阅读顺序 | 目录加章节 | IC2、I4 |
| 用 `div`/`span` 充当按钮或链接 | 缺少键盘、语义与焦点 | `<button>`、`<a>` | I15 |
| 正数 tabindex；去掉 outline | 焦点顺序混乱，焦点不可见 | DOM 顺序与 `:focus-visible` 样式 | I14、W4 |
| 焦点环被 overflow / clip-path 裁切 | 焦点不可见 | 焦点环画在父元素上 | motion P6 |
| 只靠悬停显示内容；tooltip 里放交互内容；用 `title` 当 tooltip | 触屏与键盘用户无法使用 | toggletip、popover | IC5、W8 |
| 用通知显示错误；通知是执行某操作的唯一路径；含关键信息的通知自动消失 | 信息丢失，违反 2.2.1 | 原位反馈加持久错误；撤销放在原位 | F3、F12、F13 |
| 对可撤销操作弹确认框 | 习惯化导致确认无效 | 撤销 | F1、F9 |
| live region 每次按键或每帧播报；非紧急消息用 assertive | 噪音，打断朗读 | 防抖的 polite status | W9、F10 |
| 输入时自动改变上下文：筛选后跳到结果，选完就提交 | 违反 3.2.2 | 原地更新 | W10 |
| 没有关闭开关的单字符全局快捷键 | 读屏与语音输入误触 | 用修饰键，或提供开关 | W7 |
| 禁止页面缩放；在 body 上写 `touch-action:none`；劫持滚轮 | 低视力用户无法放大 | 只在操作面上限制 | W12、T2、T3 |
| 只能拖拽排序；只能双指缩放 | 违反 2.5.7 / 2.5.1 | 移动菜单、+/− 按钮 | W5、W6 |
| 切换按钮的标签随状态改变，同时又用 `aria-pressed` | 读屏读出“已按下的‘播放’” | 二选一 | I12、motion P6 |
| 在 generic 元素上写 `aria-label`（拆字场景）；在可聚焦元素上写 `aria-hidden` | 名称失效，焦点落入隐藏内容 | 不拆分；隐藏内容用 inert | motion A14、P3 |
| 默认使用互斥手风琴 | 无法对照多项内容 | 默认不互斥 | P11 |
| 同步计算也显示伪 loading | 平白增加等待 | 1s 内不显示指示 | F8 |
| 用 placeholder 代替 label；能用原生 `<select>` 时自造 listbox | 标签消失；行为缺失 | `<label>`、原生控件 | I15 |

## 14. 采纳情况

本文的状态模型、键盘映射、焦点规则、命令菜单、目录联动、筛选、拖拽与缩放的替代操作、撤销与播报规格已落地为 [交互系统](../../skills/html-style/references/interaction.md) 与 `assets/js/` 中的模块。实现与本文不同的地方、以及仍未实现的部分，统一记录在交互系统的“已知缺口”一节与各组件文档的“实现现状与注意事项”，这里不再重复。

## 15. 未覆盖与后续验证

- 以下行为未在 Safari 与 Firefox 中验证：
  - dialog 内的 Tab 循环；
  - popover 的焦点顺序与 Esc 后的焦点归还；
  - search 输入中 Esc 的清空行为；
  - `scroll-padding` 对焦点滚动的影响；
  - `file://` 下的 history 与 storage。
- 没有做读屏验证，未确认以下内容的实际朗读：
  - `aria-activedescendant`；
  - live region 的防抖效果；
  - 浏览器是否自动暴露 `:target-current` 的 aria-current。
- 没有触屏设备测试：双指缩放、`pointercancel`、44px 目标。
- 没有检查 Windows 高对比模式下的焦点环。
- “移动”菜单、键盘抓取模式、命令菜单排序，都需要先在 Interaction Lab 做可运行实验，再写入共享组件（见 [演进机制](../../skills/html-style/references/design/evolution.md)）。
