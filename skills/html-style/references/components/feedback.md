# 控件与反馈组件 · feedback

实现位置：`assets/css/components/feedback.css`；通知与撤销、提示文字、表单校验、筛选芯片、数字步进器的行为在 `assets/js/hs-feedback.js`；对话框的打开 / 关闭属性在 `assets/js/hs-navigation.js`；可排序列表的行为在 `assets/js/hs-spatial.js`。本文件只写已经实现的类名、属性与行为。

## 什么时候读这份文件

- 需要输入控件：字段、输入框、下拉框、多行文本、复选、单选、开关、滑杆（带实时数值与刻度）、数字步进器、分段控件、筛选芯片、徽章。
- 需要浮层：提示文字（tooltip）、非模态浮层（popover，由触发按钮打开时自动贴近按钮）、模态对话框、抽屉。
- 需要反馈：通知（四种语气、带撤销）、页面横幅、行内警示、骨架屏、空 / 加载 / 错误 / 成功状态面板、多步向导的进度步骤、表单校验与错误汇总、可拖动排序的列表。
- 不在这里：按钮与图标按钮见 [navigation.md](navigation.md)；把控件接到模型上的 `HS.explorable` 见 [data.md](data.md)；回放控制条见 [spatial.md](spatial.md)；教程里的编号操作步骤（`.hs-steps`）见 [technical.md](technical.md)。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-navigation.js" defer></script> <!-- data-hs-open / data-hs-close -->
<script src="html-style:assets/js/hs-feedback.js" defer></script>   <!-- HS.toast、HS.undoable、tooltips、validate、filter、stepper -->
<script src="html-style:assets/js/hs-spatial.js" defer></script>    <!-- 仅可排序列表 reorder -->
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- 注册名：`tooltips`（写在祖先上作为作用域，例如 `<main data-hs="tooltips">`，也可以直接写在带 `data-hs-tooltip` 的元素自身上）、`validate`（写在 `form` 上）、`filter`（芯片组）、`stepper`（包住数字框的 `.hs-stepper`）、`reorder`（列表）。全局委托：`[data-hs-toast]`、`[data-hs-open]`、`[data-hs-close]`；提示文字的悬停与聚焦也是在 `document` 上委托的（见下文）。
- 控件优先用原生元素（`input`、`select`、`dialog`、`details`），样式类只负责外观；状态写在原生属性或 ARIA 上（`:checked`、`:disabled`、`aria-invalid`、`aria-pressed`、`aria-current`、`[open]`）。
- 没有 JS 时：原生控件照常工作（数字步进器就是原生数字框）；校验退回浏览器自带提示；对话框无法通过 `data-hs-open` 打开（关键内容不要只放在对话框里）；浮层的定位是纯 CSS，不需要脚本。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 字段 | `.hs-field` `__label` `__hint` `__error` `__success` | 校验可选 | 标签、提示、错误一组 |
| 输入框 / 下拉 / 多行 | `.hs-input` `.hs-select` `.hs-textarea` | 无 | 44px 高，系统焦点环 |
| 复选 / 单选 | `label.hs-check > input` | 无 | 原生控件 + 强调色 |
| 开关 | `input.hs-switch[role="switch"]` `.hs-switch-row` | 无 | 立即生效的开 / 关 |
| 滑杆 | `.hs-slider` `.hs-range`（`--hs-fill`）`output` `.hs-range__ticks` | `hs-data.js`（或回放用 `hs-motion.js`） | 数值实时显示 |
| 数字步进器 | `.hs-stepper[data-hs="stepper"] > input.hs-input[type="number"]` → `.hs-stepper__button[data-step]` | `hs-feedback.js`（按钮由脚本加） | 精确整数，− / + 各 44px |
| 分段控件 | `.hs-segmented > label > input[type=radio] + span` | 无 | 一条胶囊里的互斥选项 |
| 芯片 | `.hs-chip[aria-pressed]` `.hs-chip__count` | 筛选：`data-hs="filter"`（芯片内 `[data-hs-filter-count]` 显示分面计数） | 多选筛选 |
| 徽章 | `.hs-badge[data-tone]` | 无 | 版本、状态 |
| 提示文字 | `[data-hs-tooltip]`（自身或祖先 `data-hs="tooltips"`）→ `.hs-tooltip` | `hs-feedback.js` | 补充说明，悬停 / 聚焦显示 |
| 浮层 | `.hs-popover[popover]` `__title` `__close`；`data-hs-placement="manual"` | 不需要（锚点定位是 CSS） | 非模态面板，贴着触发按钮 |
| 模态对话框 | `dialog.hs-modal` `__head` `__body` `__foot` + `[data-hs-open]` `[data-hs-close]` | `hs-navigation.js` | 必须先处理的任务 |
| 抽屉 | `dialog.hs-drawer`（`data-side="start"`）`__head` `__body` | `hs-navigation.js` | 侧边面板，点外部关闭 |
| 通知 | `HS.toast()`、`[data-hs-toast]`（`data-tone`）→ `.hs-toaster` `.hs-toast` | `hs-feedback.js` | 礼貌播报，不抢焦点，最多 3 条 |
| 撤销 | `HS.undoable()` | `hs-feedback.js` | 先执行，再给撤销 |
| 横幅 | `.hs-banner[data-tone]` `.hs-banner__action` | 无 | 页面级状态 |
| 行内警示 | `.hs-alert[data-tone]` `.hs-alert__title` | 无 | 需要注意的问题 |
| 骨架屏 | `.hs-skeleton > span`（`[data-block]`） | 无 | 占位，减少动态时不闪 |
| 状态面板 | `.hs-state[data-state]` `.hs-state__title` | 无 | 空 / 加载 / 错误 / 成功 |
| 进度步骤 | `ol.hs-progress-steps > li[data-state="done"]` / `li[aria-current="step"]` `__label` `__state` | 无 | 向导走到第几步，宽横窄竖 |
| 可排序列表 | `ol.hs-reorder[data-hs="reorder"]` `.hs-reorder__handle` `.hs-reorder__moves` `[data-move]` | `hs-spatial.js` | 拖动、键盘抓取、上下按钮 |
| 表单校验 | `form[data-hs="validate"]` `.hs-form-summary` `.hs-form-success` `[data-hs-form-status]` / `.hs-form-status` `data-hs-demo` `data-error-*` | `hs-feedback.js` | 原生约束 + 可访问的错误 |

---

## 字段、输入框、下拉框与多行文本

- **用途**：带标签、说明与错误信息的输入。
- **何时用（何时不用）**：任何需要读者输入的地方。只是改变一个参数时，优先用滑杆、分段控件或数字框，并放进 `HS.explorable`。

```html
<div class="hs-field">
  <label class="hs-field__label" for="f-email">邮箱</label>
  <input class="hs-input" id="f-email" name="email" type="email" required autocomplete="email" aria-describedby="f-email-hint">
  <p class="hs-field__hint" id="f-email-hint">只用于发送更新通知。</p>
  <p class="hs-field__error" id="f-email-error"></p>
</div>
<div class="hs-field">
  <label class="hs-field__label" for="f-topic">主题</label>
  <select class="hs-select" id="f-topic" name="topic"><option>论文笔记</option><option>教程</option></select>
</div>
<div class="hs-field">
  <label class="hs-field__label" for="f-note">备注</label>
  <textarea class="hs-textarea" id="f-note" name="note" minlength="10"></textarea>
</div>
```

- **类名与属性**：`.hs-field`（grid，间距 `--space-2`）> `.hs-field__label`（`--text-sm` 中等字重）+ 控件 + `.hs-field__hint`（弱色小字）+ `.hs-field__error`（危险色，前缀“✕ ”）+ 可选 `.hs-field__success`（成功色，前缀“✓ ”）。控件：`.hs-input`、`.hs-select`（自绘箭头）、`.hs-textarea`（最小高 7rem，可纵向拉伸），都是 44px 最小高度、`--radius-md`、`--color-line-strong` 边框。
- **状态**：`:hover` 边框加深；`:focus-visible` 与全站相同的焦点环（`--focus-width` 实线 `--color-focus`，外偏 `--focus-offset`；对画布 5.77:1）+ 强调色边框（只用浅色外发光对画布只有 1.19:1，不足以作为焦点指示）；`[aria-invalid="true"]` 危险色边框与浅危险底，同时让同一字段里的 `.hs-field__error` 显示（其余时间隐藏）；`:disabled` 半透明；输入框和多行文本的 `:read-only` 为井色底虚线框。
- **响应式**：宽度 100%，放进 `.hs-grid` 或 `.hs-split` 排多列。
- **可访问性与键盘**：每个控件有 `label[for]`；提示与错误用 `aria-describedby` 关联（校验脚本会把错误的 id 追加进去）。占位文字不能代替标签。
- **动效级别**：L1（边框颜色过渡 `--duration-fast`）。
- **组合建议**：表单校验见文末一节。

## 复选与单选

- **用途**：多选（复选）与互斥选择（单选）。
- **何时用（何时不用）**：选项少于七个时直接列出；更多时用 `select`。立即生效的单个开关用 `.hs-switch`。

```html
<fieldset class="hs-stack" style="--hs-gap: var(--space-2)">
  <legend class="hs-field__label">显示哪些系列</legend>
  <label class="hs-check"><input type="checkbox" name="show-ts" checked> 温度缩放</label>
  <label class="hs-check"><input type="checkbox" name="show-raw"> 未校准</label>
</fieldset>
<fieldset class="hs-stack" style="--hs-gap: var(--space-2)">
  <legend class="hs-field__label">分箱方式</legend>
  <label class="hs-check"><input type="radio" name="bins" value="equal" checked> 等宽</label>
  <label class="hs-check"><input type="radio" name="bins" value="quantile"> 等频</label>
</fieldset>
```

- **类名与属性**：`label.hs-check`（inline-flex，`--text-sm`）> 原生 `input`（1.1rem，`accent-color` 为强调色）+ 文字。`.hs-check:has(input:disabled)` 半透明。
- **状态**：原生 `:checked`、`:indeterminate`、`:disabled`。
- **响应式**：每项至少 `--target-min`（24px）高。
- **可访问性与键盘**：一组选项用 `fieldset` + `legend`；单选用方向键切换（原生）。
- **动效级别**：无。
- **组合建议**：复选控制图中系列的显示时，同时更新图例与数据表，避免信息只在图里消失。

## 开关

- **用途**：只有开和关、改变后立即生效的设置。
- **何时用（何时不用）**：显示网格、显示标注这类视图设置。需要提交后才生效的选项用复选框。

```html
<label class="hs-switch-row"><input class="hs-switch" type="checkbox" role="switch" name="grid"> 显示网格</label>
```

- **类名与属性**：`input.hs-switch[type="checkbox"][role="switch"]`（2.75rem × 1.5rem 的轨道，内部圆点由 `::before` 绘制）；`label.hs-switch-row` 把开关与文字排成一行。
- **状态**：`:checked` 轨道变强调色、圆点移到右侧；`:active` 圆点放大到 `--scale-pop`（1.12，减少动态时为 1）；`:disabled` 半透明。
- **响应式**：固定尺寸。
- **可访问性与键盘**：Space 切换；标签文字不随状态改变。
- **动效级别**：L1–L2（圆点平移 `--duration-spring-fast` + spring）。减少动态（系统或页头）时圆点直接跳到新位置，只有颜色渐变。
- **组合建议**：在 `HS.explorable` 里，开关读成布尔值（`name` 即键）。

## 滑杆（实时数值与刻度）

- **用途**：连续数值参数，旁边实时显示当前值。
- **何时用（何时不用）**：读者需要连续探索的参数。需要精确输入时同时提供数字框（下一节的数字步进器）；只有两三个取值时用分段控件。

```html
<div class="hs-slider">
  <label for="s-k">候选数 k</label>
  <input class="hs-range" id="s-k" name="k" type="range" min="1" max="10" step="1" value="5" data-format="int" style="--hs-fill: 44.44%">
  <output for="s-k" data-hs-out="k" data-format="int">5</output>
  <div class="hs-range__ticks" aria-hidden="true"><span>1</span><span>10</span></div>
</div>
```

- **类名与属性**：`.hs-slider`（grid：标签占整行，下方“滑杆 | 数值”）> `label` 或 `.hs-slider__label` + `input.hs-range` + `output`（半粗等宽数字，至少 4.5ch）+ 可选 `.hs-range__ticks`（两端或若干刻度文字）。`.hs-range`：44px 高的可点击区域，0.375rem 轨道，1.25rem 圆形把手；已填充部分的长度由 `--hs-fill`（百分比）决定。
- **状态**：拖动时把手放大到 `--scale-pop`（1.12，减少动态时为 1；只有 Chromium / Safari 的把手有这一效果）；`:focus-visible` 把手加焦点环。加载 `hs-data.js` 后，页面上**每一个** `.hs-range` 的 `--hs-fill`（以及带 `data-format` / `data-unit` 时的 `aria-valuetext`）都会在加载和每次 `input` 时自动同步（脚本直接改 `.value` 后可调用 `HS.rangeFill(input)`；回放控制器的时间轴由 `hs-motion.js` 自己维护）。只有未加载 `hs-data.js` 的页面，才需要在标记里写入初始 `--hs-fill` 并在页面脚本的 `input` 事件里手动更新。Firefox 使用原生进度条，不依赖此变量。
- **响应式**：宽度随容器；触控区域 44px。
- **可访问性与键盘**：←/↓ 减一步，→/↑ 加一步，Home/End 到端点，PageUp/PageDown 大步。在 `HS.explorable` 里，脚本按 `data-format` 与 `data-unit` 写入 `aria-valuetext`（例如“0.25 nat”）；`output[for]` 关联到滑杆。
- **动效级别**：L0（跟随输入）。
- **组合建议**：滑杆 + 预设按钮（`data-hs-preset`）+ 重置（`data-hs-reset`），见 [data.md](data.md)。

## 数字步进器

- **用途**：精确的整数或固定步长的数值（份数、次数、每页条数），旁边各有一个“减少”“增加”按钮。
- **何时用（何时不用）**：取值范围小、经常只差一两步时。连续探索用滑杆；取值很多又没有明确步长时，只用普通数字框。

```html
<div class="hs-field">
  <label class="hs-field__label" for="f-copies">每周最多收几封</label>
  <div class="hs-stepper" data-hs="stepper">
    <input class="hs-input" id="f-copies" name="copies" type="number" min="1" max="7" step="1" value="2" inputmode="numeric" data-unit=" 封" aria-describedby="f-copies-hint">
  </div>
  <p class="hs-field__hint" id="f-copies-hint">1 到 7 封。</p>
</div>
```

- **类名与属性**：`div.hs-stepper[data-hs="stepper"]` 包住一个 `input.hs-input[type="number"]`（`min` / `max` / `step` 照常写）。脚本在数字框两侧加 `button.hs-stepper__button[data-step="down"]` 与 `[data-step="up"]`（各 `--target-comfort` 见方，内含 − / + 图标），名称为“减少：标签文字”“增加：标签文字”（标签取 `label[for]`，其次 `aria-label` / `aria-labelledby`），带 `aria-controls` 指向数字框；挂载后（`[data-hs-ready]`）隐藏浏览器自带的上下箭头，三者连成一组圆角框。数字框宽度按位数：`--hs-stepper-digits`（默认 5）。可选 `data-unit`（播报时接在数值后，例如“3 封”）。
- **状态**：按钮调用原生 `stepDown()` / `stepUp()`，所以对齐步长、夹在 `min` / `max` 之内都与直接输入一致（`step="any"` 时按 1 加减并夹在范围内）；值变了就在数字框上派发冒泡的 `input` 与 `change`，表单校验、`HS.explorable` 与页面脚本都会收到。到下限时“减少” `disabled`，到上限时“增加” `disabled`；数字框 `disabled` 或 `readonly` 时两个都禁用，`disabled` 时整组一起变淡一次。读者输入、方向键、表单 `reset`、`min` / `max` / `disabled` 属性变化后都会重新判断；脚本直接改 `value` 后请派发一次 `input` 事件。
- **响应式**：行内块，最宽不超过容器。
- **可访问性与键盘**：Tab 只停在数字框上，↑ / ↓ 是浏览器原生的加减；两个按钮 `tabindex="-1"`，是给指针与触屏的快捷方式（读屏软件的浏览模式仍能找到并点按它们）。按下按钮不移动焦点（`mousedown` 不取得焦点），所以正在数字框里输入时焦点留在原处；按钮变为禁用时若正好拿着焦点，焦点交给数字框。焦点不在数字框里时，新值经 `HS.announce` 礼貌播报，到两端时加“（最小值）”/“（最大值）”；焦点在数字框里时不播报（读屏软件自己读出数值）。
- **动效级别**：L1（按钮底色过渡；按下时图标放大到 `--scale-pop`，减少动态时为 1）。
- **组合建议**：没有脚本时就是原生数字框，带浏览器自己的上下箭头，功能完整；需要显示单位时写在标签或提示里，`data-unit` 只影响播报。

## 分段控件

- **用途**：两到五个互斥选项，例如“图 / 表”“线性 / 对数”。
- **何时用（何时不用）**：选项很少、需要一眼看到全部时。选项多于五个用 `select`。

```html
<div class="hs-segmented" role="radiogroup" aria-label="视图">
  <label><input type="radio" name="view" value="chart" checked><span>图</span></label>
  <label><input type="radio" name="view" value="table"><span>表</span></label>
  <label><input type="radio" name="view" value="both"><span>两者</span></label>
</div>
```

- **类名与属性**：`.hs-segmented`（井色胶囊）> `label` > `input[type="radio"]`（透明、1px，仍可聚焦）+ `span`（选项外观）。
- **状态**：`input:checked + span` 白底、浮起阴影；`input:focus-visible + span` 焦点环；`input:disabled + span` 半透明。
- **响应式**：自动换行。
- **可访问性与键盘**：原生单选：Tab 进入当前项，方向键切换并选中。外层 `role="radiogroup"` + `aria-label`（或改用 `fieldset` + 视觉隐藏的 `legend`）。
- **动效级别**：L1（背景与颜色过渡）。
- **组合建议**：在 `HS.explorable` 里，单选值为数字字符串时会被转成数字。

## 芯片与筛选

- **用途**：可切换的标签；一组芯片筛选一个列表（选中的标签之间是“或”）。
- **何时用（何时不用）**：按类别筛选条目、切换显示的系列。互斥选择用分段控件。

```html
<div class="hs-cluster" data-hs="filter" data-target="#paper-list">
  <button class="hs-chip" type="button" data-filter="theory">理论<span class="hs-chip__count" data-hs-filter-count></span></button>
  <button class="hs-chip" type="button" data-filter="empirical">实验<span class="hs-chip__count" data-hs-filter-count></span></button>
  <button class="hs-button hs-button--ghost hs-button--small" type="button" data-hs-filter-clear hidden>清除筛选</button>
  <span class="hs-table-count" data-hs-filter-count></span>
</div>
<ul class="hs-list-plain" id="paper-list">
  <li data-tags="theory">条目一</li>
  <li data-tags="empirical theory">条目二</li>
</ul>
<div class="hs-state hs-filter-empty" data-state="empty" hidden><p class="hs-state__title">没有符合筛选的条目</p></div>
```

- **类名与属性**：`.hs-chip`（2.25rem 高的描边胶囊）+ 可选 `.hs-chip__count`（弱色等宽计数）。筛选：容器 `data-hs="filter"` + `data-target="目标选择器"`；芯片 `[data-filter="标签"]`；目标的**直接子元素**用 `data-tags="空格分隔的标签"`；可选的计数有两种：芯片**之外**的 `[data-hs-filter-count]` 显示“可见 / 总数”，芯片**之内**的 `[data-hs-filter-count]` 显示带这个标签的条目数（分面计数；把属性直接写在芯片上时，脚本在芯片里补一个 `.hs-chip__count`）；`[data-hs-filter-clear]` 没有选中项时自动隐藏；空状态元素默认是目标父元素里的 `.hs-filter-empty`；用 `data-empty="选择器"` 指定时先在目标父元素里找，找不到再在整页找。
- **状态**：`aria-pressed="true"` 时浅强调底、强调色边框，并在文字前显示 ✓。没有选中项时显示全部条目。条目与芯片在每次计算时重新读取：目标上的 `MutationObserver` 在条目增删或 `data-tags` 改变时重新计数（并立即按当前筛选隐藏新条目），容器上的观察者接住后来加入的芯片；芯片的点按也是在容器上委托的，所以后加的芯片同样能用。
- **响应式**：芯片放在 `.hs-cluster` 里换行。
- **可访问性与键盘**：芯片是原生按钮（Enter / Space 切换）；读者每次切换芯片或清除筛选后播报“n 项符合筛选”（加载了 `hs-motion.js` 时在过渡更新完成后播报，数字与页面一致）；初始化与脚本增删条目只更新计数，不播报，也不做过渡；清除后焦点回到第一个芯片。分面计数是芯片名称的一部分（读作“理论 12”），需要时在旁边的说明里写明数字的含义。
- **动效级别**：L3（加载了 `hs-motion.js` 时，条目的显示 / 隐藏通过 View Transition 过渡）。
- **组合建议**：筛选结果数量写在页面上（计数元素），不要只靠播报。

## 徽章

- **用途**：短小的状态或元数据：版本、模块名、“已弃用”。
- **何时用（何时不用）**：一两个字到一个短词。句子用提示框。

```html
<span class="hs-badge">hs-data.js</span>
<span class="hs-badge" data-tone="info">新增</span>
<span class="hs-badge" data-tone="success">已验证</span>
<span class="hs-badge" data-tone="warning">实验性</span>
<span class="hs-badge" data-tone="danger">已弃用</span>
<span class="hs-badge" data-tone="neutral">草稿</span>
```

- **类名与属性**：`.hs-badge`（默认浅强调底）；`data-tone="info|success|warning|danger|neutral"`。
- **状态 / 动效**：无。
- **响应式**：短徽章不断开（原子行内盒）；比所在栏还长的徽章在内部折行，不越出栏（`max-inline-size: 100%`）。
- **可访问性与键盘**：颜色只是辅助，文字必须自明。
- **组合建议**：API 条目的 `.hs-api__badges`（[technical.md](technical.md)）。

## 提示文字（tooltip）

- **用途**：一句话以内的补充描述，例如图标按钮的名称、缩写的全称。
- **何时用（何时不用）**：只放补充信息。必要信息、结论、精确数值不能只放在提示里：触屏读者看不到它。

```html
<main id="main" data-hs="tooltips">
  <button class="hs-icon-button" type="button" aria-label="复制本节链接" data-hs-tooltip="复制本节链接">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>
  </button>
  <p>指标 <abbr data-hs-tooltip="期望校准误差（Expected Calibration Error）" tabindex="0">ECE</abbr> 越低越好。</p>
</main>
```

- **类名与属性**：触发器 `[data-hs-tooltip="文字"]`。`data-hs="tooltips"` 写在触发器自身，或写在任一祖先（`main`、`body` 都可以）作为作用域。悬停与聚焦的监听委托在 `document` 上，所以作用域里**之后才插入的触发器**同样有效；已注册的作用域还由 `MutationObserver` 看着，新触发器一插入就得到名称或描述（见下），`data-hs-tooltip` 的文字改了，脚本给的名称或描述跟着改；不在已注册作用域里的触发器在第一次悬停或聚焦时补上。脚本只创建一个浮层 `div.hs-tooltip#hs-tooltip[role="tooltip"][popover="manual"]`（反色小字，最宽 18rem），显示在触发器上方（空间不足时在下方）；触发器被移出页面时提示随之隐藏。
- **状态**：指针悬停 500ms 后显示（从一个触发器移到相邻触发器时 120ms）。符合 WCAG 1.4.13：**可悬停**——指针离开触发器后再等 `--duration-fast`（160ms）才隐藏，这段时间里移到提示上（提示打开时 `pointer-events: auto`）就一直保持，离开提示同样延迟隐藏；**常驻**——键盘 `:focus-visible` 时立即显示，聚焦期间指针移开也不隐藏，失焦后延迟隐藏；**可关闭**——Esc 隐藏，且这一下 Esc 被消耗掉，不会同时关闭下面的对话框或浮层（Chromium 实测）。页面滚动时隐藏；触摸不触发。
- **响应式**：位置夹在视口内 8px。
- **可访问性与键盘**：没有文字也没有 `aria-label` 的触发器，脚本把提示文字设为它的 `aria-label`；否则（且它还没有 `aria-describedby` 时）在页尾共享的隐藏容器 `#hs-tip-descs` 里添加 `span` 并用 `aria-describedby` 关联（不改动触发器的兄弟 DOM 结构）；已有 `aria-describedby` 的触发器不追加。触发器必须可聚焦（按钮、链接，或加 `tabindex="0"`）。
- **动效级别**：L1。进入：淡入 + 上移 `--travel-nudge`（`--duration-fast` + `--ease-enter`）；退出：关闭态本身透明，以 `--duration-fast` + `--ease-exit` 淡出。减少动态（系统设置或读者在页头选择）时位移为 0，只剩淡入淡出。
- **组合建议**：图标按钮的可见名称最好仍写在 `aria-label` 里，提示作为额外的视觉说明。

## 浮层（popover）

- **用途**：非模态的说明面板：脚注、引用与定义的预览（由 `hs-reading.js` 自动创建并定位），或作者自建的小面板。
- **何时用（何时不用）**：补充说明、不需要先处理的内容。必须完成的任务用模态对话框。

```html
<button class="hs-button hs-button--quiet" type="button" popovertarget="pop-method">方法说明</button>
<div class="hs-popover" id="pop-method" popover>
  <p class="hs-popover__title">方法说明</p>
  <p>在独立的校准集上拟合温度，测试集只用于评估。</p>
  <button class="hs-icon-button hs-popover__close" type="button" popovertarget="pop-method" popovertargetaction="hide" aria-label="关闭说明">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
  </button>
</div>
```

- **类名与属性**：`.hs-popover`（`position: fixed`，宽 `min(24rem, 100vw - 2rem)`，最高 `min(60vh, 28rem)` 可滚动，抬升表面、细框、浮层阴影）> `.hs-popover__title`（半粗强文字）+ 内容 + 可选 `.hs-popover__close`（右上角）。打开与关闭用原生 `popover` / `popovertarget`。
- **位置**：由 `popovertarget` 按钮打开的浮层，以这个按钮为隐式锚点，用 CSS 锚点定位放置（共享层的默认规则，适用于所有 `[popover]`，不只 `.hs-popover`）：先放在按钮下方、起始边对齐（`position-area: block-end span-inline-end`，间隔 `--space-2`）；放不下时依次尝试翻到上方（`flip-block`）、下方终止边对齐（`flip-inline`）、上方终止边对齐（`flip-block flip-inline`），最后在按钮下方或上方居中（`justify-self: anchor-center`，必要时挪进视口）。规则包在 `:where()` 里，作者自己的任何定位规则都优先。不参与的：提示文字 `.hs-tooltip` 与阅读预览 `#hs-preview`（两者由脚本写行内 `top` / `left` 定位），以及写了 `data-hs-placement="manual"` 的浮层（自己用脚本定位时加上它）。用 `showPopover()` 且没有触发按钮打开的浮层没有锚点，保持原来的位置。浏览器不支持锚点定位时，这类浮层在视口中央显示。
- **状态**：`:popover-open`；`popover`（auto）在点击外部或按 Esc 时自动关闭。
- **响应式**：宽度随视口收窄；在 390px 宽的视口里，靠左、居中、靠右、靠底的触发按钮打开的浮层都留在视口内（Chromium 实测）。
- **可访问性与键盘**：Esc 关闭；触发器与浮层的关联由原生 `popovertarget` 提供。阅读预览还会把焦点移进浮层，关闭后交回触发器。
- **动效级别**：L2。进入 `--duration-state` + `--ease-enter`（淡入 + 上移 `--travel-small`）；退出 `--duration-fast` + `--ease-exit` 淡出（关闭态本身透明）。减少动态时位移为 0，只剩淡入淡出。浮层把 `--hs-surface` 设为抬升表面，里面的表格表头随之取色。
- **组合建议**：浮层里的内容是补充；必须完成的任务用对话框，长的筛选面板用抽屉。

## 模态对话框

- **用途**：必须先处理、或需要完整注意力的内容：确认、长表单、完整方法说明。
- **何时用（何时不用）**：打断是必要的时候。补充阅读用 `details` 或浮层；不可逆操作优先“立即执行 + 撤销”（`HS.undoable`），而不是确认对话框。

```html
<button class="hs-button hs-button--quiet" type="button" data-hs-open="#dlg-method">查看完整方法</button>
<dialog class="hs-modal" id="dlg-method" aria-labelledby="dlg-method-title">
  <header class="hs-modal__head">
    <h2 id="dlg-method-title">完整方法</h2>
    <button class="hs-icon-button" type="button" data-hs-close aria-label="关闭"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
  </header>
  <div class="hs-modal__body"><p>……</p></div>
  <footer class="hs-modal__foot">
    <button class="hs-button hs-button--quiet" type="button" data-hs-close>取消</button>
    <button class="hs-button" type="button" data-hs-close="confirm">确认</button>
  </footer>
</dialog>
```

- **类名与属性**：`dialog.hs-modal`（宽 `min(36rem, 100vw - 2rem)`，最高 `min(85dvh, 48rem)`，`--radius-xl`，抬升表面与模态阴影；打开时为“头 | 可滚动正文 | 脚”三行网格）> `.hs-modal__head`（`h2` 缩为 `--text-lg`，其中的 `.hs-icon-button` 自动靠右）+ `.hs-modal__body` + `.hs-modal__foot`（右对齐按钮组）。打开：任意元素 `[data-hs-open="#对话框id"]`（调用 `showModal()`）。关闭：对话框内的 `[data-hs-close]`，值作为 `returnValue`；Esc（原生）；加 `data-light-dismiss` 后单击遮罩也会关闭（按下与松开都在对话框外、指针移动不超过 6px：在对话框里选中文字后拖到外面松开不会关闭）。
- **状态**：`[open]`；遮罩用 `--color-scrim`。
- **响应式**：窄屏宽度贴近视口，正文区滚动。
- **可访问性与键盘**：原生模态：焦点被限制在对话框内，打开时落到第一个可聚焦元素（或带 `autofocus` 的元素）；关闭后焦点回到打开它的元素。用 `aria-labelledby` 指向标题。放在 `data-numbered` 的文章之外，避免标题被编号。
- **动效级别**：L2–L3（淡入、上移 `--travel-small`、缩放 `--scale-enter`，`--duration-state`；减少动态（系统或读者设置，即 `data-motion-state="reduce"`）时改为只淡入）。
- **组合建议**：内容同时需要被打印或无 JS 读者看到时，不要只放在对话框里：打印时所有 `dialog` 与 `[popover]` 都不出现，即使正开着。

## 抽屉

- **用途**：从侧边滑出的面板：手机端站点导航、筛选面板、目录。
- **何时用（何时不用）**：辅助性的面板，点击外部即可关闭。必须完成的任务用模态对话框。

```html
<button class="hs-icon-button" type="button" data-hs-open="#site-menu" aria-label="站点导航">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
</button>
<dialog class="hs-drawer" id="site-menu" data-side="start" aria-labelledby="site-menu-title">
  <header class="hs-drawer__head">
    <h2 id="site-menu-title">导航</h2>
    <button class="hs-icon-button" type="button" data-hs-close aria-label="关闭"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
  </header>
  <div class="hs-drawer__body">
    <nav aria-label="站点"><ul class="hs-list-plain"><li><a href="../essay/index.html">随笔</a></li><li><a href="../tutorial/index.html">教程</a></li></ul></nav>
  </div>
</dialog>
```

- **类名与属性**：`dialog.hs-drawer`（宽 `min(26rem, 92vw)`、全高，默认靠右）；`data-side="start"` 靠左。`.hs-drawer__head` + `.hs-drawer__body`（可滚动）。打开、关闭属性与模态对话框相同；抽屉默认支持单击遮罩关闭（规则同上：拖到遮罩上松开不算）。
- **状态**：`[open]`。
- **响应式**：窄屏占 92% 宽。
- **可访问性与键盘**：同模态对话框（原生模态，焦点归还）。
- **动效级别**：L3（从侧边滑入，`--duration-spring` + spring；减少动态（系统或读者设置）时改为只淡入）。
- **组合建议**：手机端导航菜单（[navigation.md](navigation.md) 的组合方式）；Lab 的控件面板在窄屏收进抽屉。

## 通知与撤销

- **用途**：操作结果的短暂反馈（“已保存”）；可撤销的操作（“已移除一项 · 撤销”）。
- **何时用（何时不用）**：读者刚做的操作的结果。错误需要读者处理时用行内警示；页面级状态用横幅。

```html
<button class="hs-button hs-button--quiet" type="button" data-hs-toast="设置已保存在本机" data-tone="success">保存设置</button>

<ul class="hs-list-plain" id="snapshots"><li>快照 A</li><li>快照 B</li></ul>
<button class="hs-button hs-button--ghost" type="button" id="drop-first">移除第一个快照</button>
<script>
document.addEventListener('hs:ready', function () {
  var HS = window.HtmlStyle;
  document.getElementById('drop-first').addEventListener('click', function (ev) {
    var list = document.getElementById('snapshots'), item = list.firstElementChild;
    if (!item) return;
    var next = item.nextSibling;
    HS.undoable({
      message: '已移除“' + item.textContent + '”',
      apply: function () { item.remove(); },
      revert: function () { list.insertBefore(item, next); },
      returnFocus: ev.currentTarget
    });
  });
  // 语气：info / success / warning / danger
  // HS.toast({ message: '本机存储快满了', tone: 'warning' });
});
</script>
```

- **类名与属性**：
  - `HS.toast('文字')` 或 `HS.toast({ message, tone, toneLabel, action: { label, run }, timeout, returnFocus })`，返回 `{ element, dismiss }`。`tone` 为 `'info' | 'success' | 'warning' | 'danger'`；`toneLabel` 改写读屏听到的语气词（默认“提示：”“成功：”“注意：”“错误：”，`''` 表示不加）；`timeout` 毫秒，默认 5000，`0` 表示不自动消失。声明式：任意元素 `[data-hs-toast="文字"]`（可加 `data-tone`），点击即显示，关闭时焦点回到它。
  - `HS.toast.limit`：同时可见的上限，默认 3，页面可以改。`HS.toast.dismissAll()`：关闭全部。
  - `HS.undoable({ apply, revert, message, undoLabel = '撤销', revertedMessage = '已撤销', returnFocus })`：立即调用 `apply()`，显示带“撤销”按钮的通知；点击撤销调用 `revert()` 并播报。
  - 生成的结构：`section.hs-toaster[role="status"][aria-live="polite"][aria-atomic="false"][aria-label="通知"]`（右下角，fixed；脚本加载时就创建，早于任何通知）> `div.hs-toaster__bar[aria-live="off"]`（其中的“全部关闭” `.hs-toaster__clear`）+ 若干 `div.hs-toast` > 有语气时 `span.hs-toast__icon[aria-hidden]` + `p.hs-toast__message`（语气词在其中的 `.hs-visually-hidden` 里）+ `div.hs-toast__actions[aria-live="off"]`（动作按钮与“✕”关闭按钮，`.hs-button--ghost.hs-button--small`）。单条通知没有自己的 `role`。
  - 外观：没有语气的通知是反色表面；四种语气用各自的浅色表面与细框（`--color-info-surface` / `--color-info-line` 等，与 `.hs-alert` 相同），图标是语气色圆形里的 i、✓、!、✕——形状各不相同，加上语气词，语气不只靠颜色。其他 `data-tone` 值不加样式，也不加图标与语气词。
- **状态**：
  - 计时：默认 5 秒后消失；**带动作的通知从不自动消失**。指针停在通知区上、焦点在通知区里、或窗口在后台时，所有通知一起暂停；结束后各自以剩余时间继续（至少再停留 1 秒）。
  - 上限：可见的通知达到上限时，新通知先让最早一条**没有动作**、焦点也不在其中的通知离开；带动作的通知不会被挤掉，所以几条撤销通知叠在一起时可以超过上限，由读者关闭。
  - 全部关闭：可见的通知有两条及以上时，通知区顶端出现“全部关闭”，点它关闭全部（包括带动作的）。它在拿着焦点时消失，焦点交给剩下的那条通知。
  - 消失：`data-state="leaving"` 播放退出动画后移除（减少动态时直接移除）。若焦点原本在被关闭的通知里，交回 `returnFocus`；没有时回到进入通知区之前的元素。
- **响应式**：宽 `min(24rem, 100vw - 2.5rem)`。
- **可访问性与键盘**：通知不抢焦点；动作按钮与“全部关闭”可用 Tab 到达。播报：通知先空着放进已经存在的通知区，下一帧（渲染之后）才写入文字，所以文字是对已有礼貌区域的一次更新；按钮在 `aria-live="off"` 的容器里，名称不混进播报。（Chromium 中实测通知区在可访问性树里是 `status`、`live: polite`、`atomic: false`；读屏软件的实际朗读未测。）
- **动效级别**：L2（进入：淡入 + 上移 `--travel-small`；退出：`--duration-fast`；减少动态时位移为 0，只剩淡入，关闭时不等退出动画）。
- **组合建议**：撤销优于确认对话框。需要读者处理的错误写在出错处（行内警示），`danger` 通知只作附带说明。表单提交成功见文末“表单校验”：有成功区时不再另发通知。

## 横幅

- **用途**：页面级的状态：草稿、过期、离线导出的版本说明。
- **何时用（何时不用）**：整页都受影响的信息。只影响某一节时用行内警示或提示框。

```html
<div class="hs-banner" data-tone="warning" role="region" aria-label="页面状态">
  <p>这是草稿，数字尚未复核。</p>
  <a class="hs-banner__action" href="#changelog">查看更新记录</a>
</div>
```

- **类名与属性**：`.hs-banner`（全宽，左右内边距 `--gutter`，默认浅强调底）；`data-tone="warning"`（浅警示底 + 底边线）；`.hs-banner__action` 靠右。
- **状态 / 动效**：无。
- **响应式**：自动换行。
- **可访问性与键盘**：静态横幅用 `role="region"` + `aria-label`；只有运行时插入的紧急信息才用 `role="alert"`。
- **组合建议**：放在页头之前或之后、`main` 之外。

## 行内警示

- **用途**：需要读者注意或处理的问题：数据文件读取失败、参数超出有效范围。
- **何时用（何时不用）**：出现问题时。一般性的提醒用提示框（[editorial.md](editorial.md)）。

```html
<div class="hs-alert" role="alert">
  <p class="hs-alert__title">无法读取数据文件</p>
  <p>请确认 data.json 与页面在同一目录，然后刷新。</p>
</div>
<div class="hs-alert" data-tone="info">
  <p class="hs-alert__title">本节使用模拟数据</p>
  <p>数值不是对真实模型的测量。</p>
</div>
```

- **类名与属性**：`.hs-alert`（“图标 | 内容”网格；默认危险色细框与浅危险底，图标“!”）；`data-tone="warning"`（警示色）、`data-tone="info"`（信息色，图标“i”）。`.hs-alert__title` 半粗；标题之后的元素都在第二列。
- **状态 / 动效**：无。
- **响应式**：内容自动换行。
- **可访问性与键盘**：运行时插入的错误用 `role="alert"`；页面加载时就存在的静态说明不要加 `role="alert"`。
- **组合建议**：表单错误汇总就是一个 `.hs-alert`（见表单校验）。

## 骨架屏

- **用途**：内容计算或加载完成前的占位，保持版面稳定。
- **何时用（何时不用）**：页面脚本需要明显时间（超过约半秒）才能画出图或表时。离线静态页面大多不需要。

```html
<div class="hs-skeleton" aria-hidden="true"><span data-block></span><span></span><span></span><span></span></div>
<p class="hs-visually-hidden" role="status">正在计算图表</p>
```

- **类名与属性**：`.hs-skeleton`（grid）> `span`（0.85rem 高的井色条；每第三条宽 62%）；`span[data-block]`（9rem 高的块）。
- **状态**：允许动效时有微光扫过（`hs-shimmer`）；系统或读者选择减少动态时静止，全局“暂停背景动态”时也静止（加载可能持续很久，循环超过 5 秒必须可停）。
- **响应式**：宽度随容器。
- **可访问性与键盘**：骨架本身 `aria-hidden`，另放一个视觉隐藏的状态文字。内容就绪后移除骨架，把状态文字改为结果或删除。
- **动效级别**：L5（循环的微光，减少动态时关闭）。
- **组合建议**：加载失败时换成 `.hs-state[data-state="error"]`。

## 状态面板

- **用途**：空状态、加载中、错误、成功的统一面板：说明发生了什么、下一步做什么。
- **何时用（何时不用）**：列表为空、计算失败、提交成功。不要用空白区域表示“没有数据”。

```html
<div class="hs-state" data-state="empty" role="status">
  <p class="hs-state__title">还没有快照</p>
  <p>调整参数后点击“保存快照”，这里会出现并排对比。</p>
  <button class="hs-button hs-button--quiet hs-button--small" type="button">保存当前快照</button>
</div>
```

- **类名与属性**：`.hs-state`（虚线框，弱色小字，左对齐网格）> `.hs-state__title`（`--text-base` 半粗，前面由 CSS 加状态符号）+ 说明 + 动作。`data-state="empty"`（○）、`"loading"`（◌，强调色）、`"error"`（✕，危险色实线框与浅底）、`"success"`（✓，成功色实线框与浅底）。
- **状态**：由页面脚本切换 `data-state` 与文字。
- **响应式**：随容器。
- **可访问性与键盘**：会变化的面板加 `role="status"`；符号是 CSS 生成的，标题文字要能单独说明状态。
- **动效级别**：无。
- **组合建议**：筛选的空状态（`.hs-filter-empty`）、表单提交成功（`.hs-form-success`）都可以直接用这个面板。

## 进度步骤

- **用途**：多步向导（多页表单、导入流程）里说明“现在第几步、还剩几步”。
- **何时用（何时不用）**：步骤固定、按顺序完成时。教程里的操作步骤（每步有正文）用 [technical.md](technical.md) 的 `.hs-steps`；页面内的章节进度用目录。

```html
<ol class="hs-progress-steps" aria-label="导入数据的进度">
  <li data-state="done"><span class="hs-progress-steps__label">选择文件</span><span class="hs-progress-steps__state">已完成</span></li>
  <li aria-current="step"><span class="hs-progress-steps__label">核对列</span><span class="hs-progress-steps__state">当前</span></li>
  <li><span class="hs-progress-steps__label">导入</span><span class="hs-progress-steps__state">未开始</span></li>
</ol>
```

- **类名与属性**：`ol.hs-progress-steps`（`aria-label` 说明是什么的进度）> `li`：已完成的一步 `data-state="done"`，当前一步 `aria-current="step"`，其余不加属性。每一步写 `.hs-progress-steps__label`（步骤名）与 `.hs-progress-steps__state`（状态文字：已完成 / 当前 / 未开始）。标记由 CSS 画：完成的一步是强调色实心圆里的 ✓，当前一步是带光环的描边圆与编号，未开始的是细描边圆与编号；相邻两步之间画连线，已完成段为强调色。
- **状态**：完成与当前由作者（或页面脚本）写在 HTML 里；`data-state` 只给样式用，读屏听到的是状态文字与 `aria-current`。
- **响应式**：列表本身是尺寸容器（`container: hs-progress-steps / inline-size`）：列表宽至少 36rem 时各步横排、等分宽度，标记在上、文字在下，连线横向；更窄时竖排，标记在左、连线竖向。看的是列表所在容器的宽度，不是视口——同一页上宽栏里的横排、侧栏里的竖排。列表需要从容器得到宽度（块级元素或拉伸的网格项）；放进收缩宽度的 flex 行里会被压成 0 宽。
- **可访问性与键盘**：列表不可聚焦；有序列表本身给出位置与总数。编号与 ✓ 是装饰（`content` 的替代文字为空），状态只写在文字里，不只靠颜色。需要让读者跳回已完成的步骤时，把那一步的标签写成链接。
- **动效级别**：无。
- **组合建议**：换步由页面脚本改 `data-state`、`aria-current` 与状态文字，并用 `HS.announce` 播报“第 n 步，共 m 步：步骤名”。

## 可排序列表

- **用途**：读者调整条目顺序（优先级、排名、自定义比较顺序）。
- **何时用（何时不用）**：顺序本身就是读者要表达的内容时。只是浏览时不要让列表可拖动。

```html
<ol class="hs-reorder" data-hs="reorder" aria-label="按优先级排列">
  <li data-key="data" data-label="收集数据"><button class="hs-reorder__handle" type="button" aria-label="拖动调整顺序：收集数据"></button><span>收集数据</span>
    <span class="hs-reorder__moves"><button type="button" data-move="up" aria-label="上移：收集数据">↑</button><button type="button" data-move="down" aria-label="下移：收集数据">↓</button></span></li>
  <li data-key="fit" data-label="拟合温度"><button class="hs-reorder__handle" type="button" aria-label="拖动调整顺序：拟合温度"></button><span>拟合温度</span>
    <span class="hs-reorder__moves"><button type="button" data-move="up" aria-label="上移：拟合温度">↑</button><button type="button" data-move="down" aria-label="下移：拟合温度">↓</button></span></li>
  <li data-key="eval" data-label="评估"><button class="hs-reorder__handle" type="button" aria-label="拖动调整顺序：评估"></button><span>评估</span>
    <span class="hs-reorder__moves"><button type="button" data-move="up" aria-label="上移：评估">↑</button><button type="button" data-move="down" aria-label="下移：评估">↓</button></span></li>
</ol>
```

- **类名与属性**：`ol.hs-reorder` + `data-hs="reorder"` > `li`（白底细框的行；`data-key` 作为顺序事件里的标识，`data-label` 作为播报用的短名）> `.hs-reorder__handle`（⠿ 拖动把手，`touch-action: none`）+ 内容 + `.hs-reorder__moves`（`[data-move="up|down"]` 按钮；首项的“上移”和末项的“下移”自动隐藏）。
- **状态**：拖动中或键盘抓起时 `li[data-grabbed]`（强调色边框、浮起阴影）；键盘抓起时把手 `aria-pressed="true"`。指针拖动时，被拖项的目标位置 = 中点在指针上方的其他条目数（按布局位置计算，不受 FLIP 动画中的位移影响），所以越过下一项的中点就移动一位，向上向下、有无动画都一样；抬起或 `pointercancel` 时放下。移动时脚本挪动的是相邻条目而不是被拖项本身，被拖项始终留在 DOM 里，键盘焦点与指针捕获都不会丢。每次移动后在列表上派发 `hs:reorder`，`detail.order` 为 `data-key` 数组。
- **响应式**：行内元素横向排列；窄屏同样可用上下按钮。
- **可访问性与键盘**：把手的 `aria-label` 由脚本写为“移动：名称。空格抓起，上下方向键移动，空格放下，Esc 取消”。抓起后 ↑/↓ 可以连续移动多步，Space / Enter 放下，Esc 回到原位，把手失焦（例如 Tab 离开）即放下；每一步都会播报位置。上下按钮是不需要拖动的单指针替代（满足 2.5.7）；按钮把条目移到首位或末位时，刚按的按钮会被 CSS 隐藏，焦点改放到同一行的另一个移动按钮上。
- **动效级别**：L3（加载 `hs-motion.js` 时用 FLIP 平移重排，`--duration-scene`；减少动态时直接换位）。
- **组合建议**：监听 `hs:reorder` 更新依赖顺序的图或文字；需要撤销时把旧顺序传给 `HS.undoable`。

## 表单校验与错误汇总

- **用途**：用原生约束（`required`、`type`、`pattern`、`minlength`、`min` / `max` / `step`）校验，在字段旁显示中文错误，提交时在表单顶部汇总并带跳转链接。
- **何时用（何时不用）**：任何需要读者填写的表单。离线页面的表单通常只是演示：用 `data-hs-demo` 明确说明不会发送任何数据。

```html
<form data-hs="validate" data-hs-demo="已提交（演示表单，没有发送任何数据）">
  <div class="hs-alert hs-form-summary" tabindex="-1" hidden></div>
  <div class="hs-field">
    <label class="hs-field__label" for="v-name">名称</label>
    <input class="hs-input" id="v-name" name="name" required minlength="2" data-error-required="请填写名称。">
    <p class="hs-field__error"></p>
  </div>
  <div class="hs-field">
    <label class="hs-field__label" for="v-temp">温度</label>
    <input class="hs-input" id="v-temp" name="temp" type="number" min="0.05" max="10" step="0.05" required>
    <p class="hs-field__hint">0.05 到 10 之间。</p>
    <p class="hs-field__error"></p>
  </div>
  <button class="hs-button" type="submit">提交</button>
  <div class="hs-state hs-form-success" data-state="success" role="status" hidden><p class="hs-state__title">已提交</p><p>演示表单不会发送任何数据。</p></div>
</form>
```

- **类名与属性**：
  - `form[data-hs="validate"]`：脚本加 `novalidate`，接管提示。
  - 字段结构同上文 `.hs-field`；错误信息写进同一字段里的 `.hs-field__error`（脚本给它补 id 并追加到输入的 `aria-describedby`）。
  - 自定义文字：`data-error-required`、`data-error-type`、`data-error-pattern`；长度、范围、步长有内置中文提示（例如“至少需要 2 个字符（当前 1）。”）。
  - `.hs-form-summary`：放在表单开头，`tabindex="-1"`（缺少时脚本补上）并 `hidden`；提交失败时脚本写入“有 n 项需要修改”的标题和指向各字段的链接列表（链接文字取字段的 `label`），取消 `hidden` 并聚焦它。它本身没有样式，加上 `.hs-alert` 即为危险色警示框。
  - `data-hs-demo="文字"`：校验通过后阻止真实提交，提交按钮 `aria-busy="true"` 并禁用约 0.9 秒，然后显示结果，**只播报一次**：表单里有 `.hs-form-success`（同样需要自己加 `.hs-state` 等样式类）时只显示它，不再弹通知；没有时弹出一条 `success` 通知（文字为 `data-hs-demo` 的值）。成功区是礼貌或紧急的 live region（`role="status"` / `"alert"` / `"log"` 或 `aria-live`）时，脚本先让它空着出现（`[data-hs-reveal]` 让它在这一帧透明），下一帧再把原来的内容放回去，所以内容是对一个已显示区域的更新；成功区不是 live region 时，它的文字改由 `HS.announce` 播报。
  - 提交中的状态文字：表单里带 `data-hs-form-status` 的元素；没有时脚本在提交按钮所在的按钮行末尾（按钮直接在表单里时紧跟按钮）创建 `span.hs-form-status`（弱色小字）。提交期间它显示 `data-busy-text` 的文字（默认“正在提交……”），并带 `role="status"`、`tabindex="-1"`（作者已写的不覆盖）。如果当时焦点在提交按钮上，脚本**先**把焦点移到这段文字、再禁用按钮，焦点不会掉到 `<body>`；完成后按钮恢复可用，焦点仍在状态文字上时交回按钮，状态文字恢复原来的内容与显隐。
- **状态**：字段在失焦时校验，前提是它已有内容（复选与单选为已勾选）或已经提交过一次；焦点从字段直接移到本表单的提交或重置按钮时不在失焦时校验（提交会校验全部字段、重置会清空，而失焦时插入的错误文字会把按钮推离指针，使这次点击落空）。出错后每次输入都重新校验；提交时校验全部字段。这些监听都在 `form` 上（`focusout` 与 `input` 会冒泡），所以之后才插入表单的字段在失焦、输入与提交时的校验与原有字段完全一样。`aria-invalid="true"` 驱动红色边框与错误文字的显示。提交失败时隐藏上一次的 `.hs-form-success`。表单 `reset` 时清掉所有字段的 `aria-invalid`、错误文字与“已提交过”标记，隐藏并清空错误汇总，隐藏成功状态，并取消尚未完成的演示提交。
- **响应式**：同字段。
- **可访问性与键盘**：错误汇总获得焦点后被读出；汇总里的链接指向各字段的 id，所以每个输入都要有 `id` 与 `label`（Chromium 中实测：点击或按 Enter 跟随链接后，焦点落在对应字段上）。提交中焦点停在状态文字上，读屏会读出“正在提交……”。
- **动效级别**：L1（边框过渡）；提交按钮的忙碌圈。
- **组合建议**：错误在字段旁与表单顶部各出现一次，不只依靠颜色。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 自定义组合框 / 自动完成 | 未实现 | 原生 `input` + `datalist`；复杂搜索用命令菜单（[navigation.md](navigation.md)） |
| 多选下拉 | 未实现 | 一组 `.hs-check` 复选框，或芯片 |
| 日期选择器 | 无专属样式 | 原生 `input.hs-input[type="date"]` |
| 文件上传 | 无专属样式 | 原生 `input[type="file"]`；离线页面只能在本地读取，不能上传 |
| 确认对话框（alertdialog） | 无专属类 | `dialog.hs-modal[role="alertdialog"][aria-describedby]`，初始焦点放在最不具破坏性的按钮上（`autofocus`）；优先考虑撤销 |
| 可点击跳转的向导步骤 | 进度步骤只有样式 | 在 `.hs-progress-steps__label` 里写链接，换步由页面脚本处理 |

## 实现现状与注意事项

- **播报**：通知只有一个 live region（`section.hs-toaster[role="status"]`，脚本加载时创建），单条通知不带 `role`；通知文字在通知元素插入后的下一帧写入。演示表单提交成功只播报一处：有 `.hs-form-success` 时是它（内容在它显示后的下一帧放回），没有时是一条成功通知。以上在 Chromium 的可访问性树里核对过结构（live 属性、文字所在的节点）；读屏软件实际是否朗读、朗读几次没有实测。
- **后插入的内容**：提示文字的悬停与聚焦委托在 `document` 上，已注册作用域里新插入的触发器由 `MutationObserver` 立即补上名称或描述；表单校验的失焦与输入监听在 `form` 上；筛选在条目增删、改标签或芯片增减时自动重新计数。没有自动初始化的是新插入的**组件根**：之后插入的 `form[data-hs="validate"]`、筛选容器、`.hs-stepper` 需要调用 `HtmlStyle.initAll(scope)`。
- **数字步进器**：按钮不在 Tab 序列里，键盘用数字框自带的 ↑ / ↓。脚本直接改 `value` 不会触发重新判断按钮的禁用状态，改完请派发 `input` 事件（指针移入或焦点进入步进器时也会重新判断）。
- **通知上限**：只挤掉没有动作的通知；全是带动作的通知时可以超过上限。计时暂停作用于整个通知区（不是单条），在通知区上悬停时所有通知都不会消失。
- **浮层定位**：默认锚点定位依赖浏览器把 `popovertarget` 按钮作为隐式锚点（Chromium 实测）；Safari、Firefox 上的表现未测，不支持锚点定位时浮层居中。自己用脚本写 `top` / `left` 定位的浮层要加 `data-hs-placement="manual"`，否则锚点定位会改变它的包含块。
- “焦点移到提交 / 重置按钮时不在失焦时校验”依赖按钮在点击时获得焦点：Chromium 与 Windows / Linux 上的 Firefox 如此；Safari 与 macOS 上的 Firefox 点击按钮不移动焦点，那里失焦校验照常进行，插入的错误文字仍可能让紧接着的点击落空（未实测，只依据这些浏览器的焦点规则）。
- 组件的进出动画（对话框、浮层、通知、提示）跟随解析后的 `html[data-motion-state]`：系统设置减少动态或读者在页头选择“减少动态”时都只剩淡入淡出；开关圆点不再平移。
- 分段控件只给选项面（`input + span`）上样式；选项里嵌套的 `span`（例如数值）不会被套上胶囊。
