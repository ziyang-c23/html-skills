# 数据组件 · data

实现位置：`assets/css/components/data.css`；表格排序与筛选、图表 `HS.chart`、参数模型 `HS.explorable` 与数字格式 `HS.format` 在 `assets/js/hs-data.js`（更新图表时的补间来自 `assets/js/hs-motion.js`，可选）。本文件只写已经实现的类名、属性、选项与行为。

## 什么时候读这份文件

- 报告数字：KPI 带、指标卡、占比条、仪表 / 进度、带单位与分母的数据表（横滚、表头、数值列、排序、筛选、计数、空状态、紧凑、白底）、比较矩阵、时间线。
- 画图：图表容器、`HS.chart(el, spec)` 的全部选项、手写 SVG 时可用的 `.ch-*` 词汇、图例与色阶、热力图、散点、标注、洞见句、仪表盘面板。
- 把输入、模型与多处输出绑在一起：`HS.explorable` 与 `data-hs-out`。
- 不在这里：结果表与消融表的研究约定（最优、基线、区间、差值）见 [research.md](research.md)；关系网络的交互探索见 [spatial.md](spatial.md)；滑杆、分段控件、筛选芯片见 [feedback.md](feedback.md)。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-motion.js" defer></script>  <!-- 可选：图表 update() 与表格排序的补间 -->
<script src="html-style:assets/js/hs-data.js" defer></script>
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- 注册名：`table`。其余是 JS API：`HS.chart`、`HS.explorable`、`HS.format`、`HS.rangeFill`、`HS.alignDecimals`、`HS.fitKpis`。页面脚本在 `document` 的 `hs:ready` 事件里调用它们（此时所有模块都已加载）：

```html
<script>
document.addEventListener('hs:ready', function () {
  var HS = window.HtmlStyle;
  /* HS.chart(...)、HS.explorable(...) */
});
</script>
```

- 静态优先：图表的主结论要在无 JS 时也能看到。推荐做法是由构建脚本输出静态 SVG（类名用本文的 `.ch-*` 词汇），脚本只负责交互与更新（`examples/flagship/` 就是这样做的）；完全由 `HS.chart` 在浏览器里绘制的图，没有 JS 时只剩图注与静态数据表。
- 所有数字都要有来源：由随页脚本计算、由实际运行的代码产生，或引用可核对的出处；演示用的输入标为“假设值 / 示例”。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| KPI 带 | `.hs-kpis`（`--hs-kpi-count`）`.hs-kpi`（`[data-emphasis]`）`__label` `__value` `__unit` `__note` | 可选：`HS.fitKpis` | 有分隔线的一行指标，不是卡片阵列 |
| KPI 卡 | `.hs-kpi.hs-kpi--card` | 无 | 仪表盘里的带框指标 |
| 指标网格 | 组合：`.hs-grid` + `.hs-kpi--card` | 无 | — |
| 占比条 | `.hs-statbar` `__row` `__track` `__fill`（`--hs-value` `--hs-bar-color`）`__value` | 无 | 行内比例条 |
| 仪表 / 进度 | `meter.hs-meter`、`progress.hs-meter` | 无 | 原生元素换皮 |
| 数据表 | `.hs-table-wrap`（`[data-max]` `--hs-table-min` `--hs-table-max`）`table.hs-table`（`--dense` `--plate` `--freeze`）`.hs-num` `[data-align="decimal"]` | 排序筛选：`data-hs="table"`；小数点对齐：每个 `.hs-table` | 横滚、粘性表头、冻结首列、数值右对齐、小数点对齐 |
| 表格工具 | `.hs-table-tools` `[data-hs-table-filter]` `[data-hs-table-count]` `.hs-table-count` `tr.hs-table-empty` `[data-hs-table-scope]` `[data-hs-table-url]` `::highlight(hs-match)` | `hs-data.js` | 筛选、匹配高亮、计数、空状态、查询写进网址 |
| 比较矩阵 | `table.hs-matrix` + `.hs-yes` `.hs-no` `.hs-partial` | 无 | 是 / 否 / 部分 |
| 时间线 | `ol.hs-timeline`（`--dated`）`li[data-major]` `li[aria-current]` `.hs-timeline__title` `__body` `__date` | 无 | 纵向事件列 |
| 图表容器 | `.hs-chart` `__head` `__title` `__sub` `__canvas` `__readout` `details.hs-chart__data` | `HS.chart` | 标题、画布、读数、数据表 |
| SVG 图表词汇 | `.ch-grid` `.ch-axis` `.ch-tick` `.ch-line` `.ch-area` `.ch-band` `.ch-err` `.ch-bar` `.ch-dot` `.ch-s1…5` `.ch-context` `.ch-rule` `.ch-annot` …… | 生成或手写 | 颜色与字号全部来自 token |
| 图例与色阶 | `.hs-legend` `.hs-swatch`（`--line` `--dot`）`.hs-legend--seq` `.hs-legend__ramp`（`--div`）`.hs-legend__ends` | 无 | 分类、顺序、发散色阶 |
| 热力图 | `HS.chart({type:'heatmap'})`；手写 `.hm-cell` `.hm-1…7` `.hm-label--light\|--dark\|--halo` | 可选 | 7 级顺序色阶 |
| 散点 | `HS.chart({type:'scatter'})`；手写 `.ch-dot` | 可选 | — |
| 数据标注 | SVG：`.ch-annot` `.ch-annot-text` `.ch-marker` `.ch-rule`；HTML：`.hs-annot` | 可选 | 注释直接写在图上 |
| 洞见句 | `.hs-insight` `__figure` `__text` `__basis` | 无 | 一个数字锚定一句话 |
| 仪表盘面板 | `.hs-dash` `.hs-dash__panel[data-span]` | 无 | ≥1024px 为 12 列、不同跨度；更窄时单列 |
| 参数模型 | `HS.explorable(el, {compute, render})`、`[data-hs-out]` `[data-format]` `[data-hs-model]` `[data-hs-preset]` `[data-hs-reset]` `[data-hs-scrub]` `[data-hs-roll]` | `hs-data.js` | 一个模型驱动多处输出 |
| 滑杆填充 | `.hs-range` 的 `--hs-fill`；`HS.rangeFill(input)` | `hs-data.js` | 所有 `.hs-range` 自动同步 |
| 数字格式 | `HS.format(v, spec)` | `hs-data.js` | `'int'` `'pct'` `'pct1'` `'0.00'` `'sci'`；坐标轴的 `'auto'` 整轴同一位数 |

---

## KPI 带与 KPI 卡

- **用途**：首屏给出决定判断的少数几个量：值、单位、分母或比较基线。
- **何时用（何时不用）**：数据报告、复盘的结论之后。不要堆一排没有结论的指标卡；超过五个指标时挑出决定判断的那几个。

```html
<div class="hs-kpis" role="group" aria-label="测试集上的四个指标（示例值）" style="--hs-kpi-count: 4">
  <div class="hs-kpi" data-emphasis><span class="hs-kpi__label">ECE</span><span class="hs-kpi__value">3.1<span class="hs-kpi__unit">%</span></span><span class="hs-kpi__note">校准前 12.0%，n = 2000（本组均为示例值）</span></div>
  <div class="hs-kpi"><span class="hs-kpi__label">准确率</span><span class="hs-kpi__value">81.0<span class="hs-kpi__unit">%</span></span><span class="hs-kpi__note">校准前后相同</span></div>
  <div class="hs-kpi"><span class="hs-kpi__label">拟合温度</span><span class="hs-kpi__value">1.49</span><span class="hs-kpi__note">真实值 1.5</span></div>
  <div class="hs-kpi"><span class="hs-kpi__label">样本</span><span class="hs-kpi__value">2,000</span><span class="hs-kpi__note">校准集另计</span></div>
</div>
```

- **类名与属性**：`.hs-kpis`（上方 1.5px 强文字色线；767.98px 以下两列，≥768px 列数为 `--hs-kpi-count`，默认 4）> `.hs-kpi`（下细线；≥768px 时相邻项之间有竖线）> `.hs-kpi__label`（弱色）+ `.hs-kpi__value`（大号等宽数字）> 可选 `.hs-kpi__unit`（0.45em 弱色）+ `.hs-kpi__note`（分母、基线、条件）。`[data-emphasis]` 把该项数值改为强调色（一组里最多一个）。`.hs-kpi--card`：带框白底，用于仪表盘。
- **状态**：无。数值随模型变化时，在 `.hs-kpi__value` 里放 `data-hs-out`（见参数模型）。
- **响应式**：两列 → N 列。极端超长数值由 `hs-data.js` 的 `HS.fitKpis` 自动缩放 `--hs-kpi-size`（不低于 12px）并在必要时切换 `data-kpi-wide` 宽轨保持单行；无脚本时回退为单元格内折行，不越界。
- **可访问性与键盘**：外层 `role="group"` + `aria-label` 说明这组指标的口径；单位写成文字。
- **动效级别**：无；数值更新时可用 `data-hs-roll`（L2，从旧值滚动到新值，减少动态时直接替换）。
- **组合建议**：Answer-first briefing：结论句 → KPI 带 → 关键图（[patterns.md](../patterns.md)）。

## 指标网格（组合）

- **用途**：仪表盘里多于一行的指标卡。
- **写法**：没有专属类，用布局原语 `.hs-grid`（`--hs-min` 控制最小列宽）排 `.hs-kpi.hs-kpi--card`；或放进 `.hs-dash` 的面板。

```html
<div class="hs-grid" style="--hs-min: 12rem; --hs-gap: var(--space-4)">
  <div class="hs-kpi hs-kpi--card"><span class="hs-kpi__label">请求数</span><span class="hs-kpi__value">1,204</span><span class="hs-kpi__note">过去 24 小时（示例值）</span></div>
  <div class="hs-kpi hs-kpi--card"><span class="hs-kpi__label">错误率</span><span class="hs-kpi__value">0.4<span class="hs-kpi__unit">%</span></span><span class="hs-kpi__note">分母：全部请求</span></div>
</div>
```

- **注意**：等大卡片阵列容易变成“没有结论的指标墙”；先写结论，再给支持结论的卡片。

## 占比条

- **用途**：行内比较几个比例（份额、完成度），配文字数值。
- **何时用（何时不用）**：少量（≤8）类别的单一比例。需要坐标轴或多系列时用图表。

```html
<div class="hs-statbar" role="list" aria-label="各候选的概率（示例值）">
  <div class="hs-statbar__row" role="listitem"><span>好</span><span class="hs-statbar__track"><span class="hs-statbar__fill" style="--hs-value: 0.504"></span></span><span class="hs-statbar__value">50.4%</span></div>
  <div class="hs-statbar__row" role="listitem"><span>闷</span><span class="hs-statbar__track"><span class="hs-statbar__fill" style="--hs-value: 0.015; --hs-bar-color: var(--color-data-5)"></span></span><span class="hs-statbar__value">1.5%</span></div>
</div>
```

- **类名与属性**：`.hs-statbar` > `.hs-statbar__row`（“标签 | 轨道 | 数值”三列）> `.hs-statbar__track`（井色圆角轨道）> `.hs-statbar__fill`（`scale: var(--hs-value) 1`，0–1）+ `.hs-statbar__value`（右对齐等宽）。颜色用 `--hs-bar-color`（只能赋语义 token，默认强调色）。
- **状态**：改变 `--hs-value` 时，填充以 `--duration-narrative` 过渡；减少动态时直接到位。
- **响应式**：标签列最小 6rem，数值列 4.5rem。
- **可访问性与键盘**：条形是装饰，数值写在 `.hs-statbar__value` 里。
- **动效级别**：L2（填充过渡）。
- **组合建议**：配一句说明分母的话；比例之和应为 100% 时在说明里写明。

## 仪表与进度

- **用途**：`meter` 表示已知范围内的一个测量值（例如容量）；`progress` 表示任务进度。
- **何时用（何时不用）**：单个数值的直观提示。比较多个数值用占比条或图表。

```html
<p><label for="m-disk">磁盘用量</label> <meter class="hs-meter" id="m-disk" min="0" max="100" low="70" high="90" optimum="20" value="62">62%</meter></p>
<p><label for="p-build">构建进度</label> <progress class="hs-meter" id="p-build" max="100" value="40">40%</progress></p>
<p><label for="p-wait">等待中</label> <progress class="hs-meter" id="p-wait">加载中</progress></p>
```

- **类名与属性**：`meter.hs-meter`、`progress.hs-meter`：0.5rem 高的圆角条，井色底；`progress` 的值为强调色；`meter` 按 `low / high / optimum` 显示成功 / 警示 / 危险色（WebKit 系浏览器）。不写 `value` 的 `progress` 是不确定进度。
- **状态**：原生值。
- **响应式**：宽度 100%。
- **可访问性与键盘**：必须有 `label`；元素内的文字是回退内容。
- **动效级别**：无（不确定进度只是静态渐变，不做动画）。
- **组合建议**：异步状态的整体反馈见 [feedback.md](feedback.md) 的状态面板。

## 数据表

- **用途**：同维度事实的并置：数值右对齐、带单位与分母、可横滚、可排序筛选。
- **何时用（何时不用）**：读者要查找或比较具体数值时。读者只需要看趋势时用图，并把表放进图下的 `details`。

```html
<div class="hs-table-tools">
  <label class="hs-search">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
    <span class="hs-visually-hidden">筛选方法</span>
    <input type="search" placeholder="筛选方法" data-hs-table-filter>
  </label>
  <span class="hs-table-count" data-hs-table-count></span>
</div>
<div class="hs-table-wrap" data-hs="table" role="region" tabindex="0" aria-labelledby="tab-m-cap" style="--hs-table-min: 32rem">
  <table class="hs-table" id="tab-m">
    <caption id="tab-m-cap"><span class="hs-label">表 4</span>三种方法的误差（示例值；n = 2000）</caption>
    <thead><tr>
      <th scope="col" data-sort="text">方法</th>
      <th scope="col" class="hs-num" data-sort="num">ECE（%）</th>
      <th scope="col" class="hs-num" data-sort="num">NLL</th>
    </tr></thead>
    <tbody>
      <tr><th scope="row">未校准</th><td class="hs-num" data-value="12.0">12.0</td><td class="hs-num">0.61</td></tr>
      <tr><th scope="row">温度缩放</th><td class="hs-num" data-value="3.1">3.1</td><td class="hs-num">0.52</td></tr>
      <tr><th scope="row">直方图分箱</th><td class="hs-num" data-value="4.0">4.0</td><td class="hs-num">0.55</td></tr>
    </tbody>
  </table>
</div>
```

- **类名与属性**：
  - `.hs-table-wrap`：横向滚动容器。滚动阴影画在容器自己的背景里，宽度随“还能往哪边滚”变化（滚动时间轴 `animation-timeline: scroll(self inline)` 驱动两个注册的数值属性）：不需要遮罩色，所以放在画布、纸面板、发光板、callout 上都正确；不支持滚动驱动动画的浏览器不显示阴影，滚动条仍在。`--hs-table-min` 设置表的最小宽度（否则表格压缩到容器宽）。`[data-max]` 限高并纵向滚动，高度用 `--hs-table-max`（默认 28rem）。
  - `table.hs-table`：`--text-sm`，`border-collapse: separate` + 零间距（线条与 collapse 相同，但吸顶行与冻结列能带着自己的底色和线移动），首尾列不留外侧内边距；单行表头时 `thead th` 吸顶，多行表头时整个 `thead` 吸顶（各行不会互相盖住）；表头弱色小字、不换行，底色取所在表面的 `--hs-surface`（纸面板、发光板、带底色的研究块与 callout、对话框都会设置它，默认是画布色）；`td` 与 `caption` 里的长串（纯文本网址、长标识符）可在任意处折行，不再把整张表撑宽，`.hs-num` 仍不换行；`tbody th` 中等字重；`tfoot` 上方粗线、半粗。`--dense` 压缩行高；`--plate` 用于白底版面里（表头底色改为白色，首尾列恢复内边距）；`--freeze` 冻结首列：横滚时行头（以及表头左上角）留在容器左缘，底色取 `--hs-surface`，悬停与选中态叠在其上保持不透明。
  - `.hs-num`：右对齐、等宽数字、不换行（列头与单元格都加）；`td.hs-nowrap` 不换行。
  - **小数点对齐**：在列头写 `th[data-align="decimal"]`（多行表头里哪一行都可以；跨多列的列头标记它覆盖的每一列），或只给个别单元格写 `td[data-align="decimal"]`（同一列里这样标记的单元格彼此对齐）。加载 `hs-data.js` 的页面上，每一个 `table.hs-table`（不限于 `data-hs="table"`）的这些列里，正文与表尾单元格从第一个 `.` 起的文字被包进 `span.hs-dec__tail`（没有 `.` 的单元格得到一个空的尾巴）；同一列所有尾巴的 `min-inline-size` 取最宽的那个（以 em 写入，随字号缩放），单元格右对齐，于是小数点落在同一条竖线上，整数与“—”在小数点之前结束。包装不增加字符：`textContent`、复制、排序与筛选看到的都是原文。

```html
<thead><tr><th scope="col">项</th><th scope="col" class="hs-num" data-align="decimal">值（示例）</th></tr></thead>
<tbody>
  <tr><th scope="row">甲</th><td class="hs-num">12.05</td></tr>
  <tr><th scope="row">乙</th><td class="hs-num">1,234.5</td></tr>
  <tr><th scope="row">丙</th><td class="hs-num">15</td></tr>
  <tr><th scope="row">丁</th><td class="hs-num">—</td></tr>
</tbody>
```

    重新测量的时机：载入、字体加载完成、外层 `details` / `dialog` 打开（打印前核心脚本展开 `details` 时也一样，第一帧就已对齐）、表格尺寸变化（切换标签页、改变窗口宽度）、筛选之后、图表重写数据表之后；没有显示的表格（关着的 `details`）等到显示时才处理。脚本改动或新增表格后调用 `HtmlStyle.alignDecimals(scope)`（`scope` 为元素或表格，省略为整页）。只认 `.` 作小数点，从单元格里第一个 `.` 算起。没有 JS 时这些单元格只是右对齐（`[data-align="decimal"]` 自带 `.hs-num` 的对齐与等宽数字）。`HS.chart` 生成的数据表的数值列也这样对齐。
  - 行状态：`tr:hover` 浅强调底；`tr[aria-selected="true"]` 选中底色。
  - **排序**：在 `.hs-table-wrap`（或 `table` 本身）上加 `data-hs="table"`；可排序的列头写 `data-sort`（值为 `num` 时按数字比较，其他值按文字比较）。脚本把列头内容包进 `button`，点击在升序 / 降序间切换，只在当前列写 `aria-sort`，并用 FLIP 动画重排（需要 `hs-motion.js`）。单元格可用 `data-value` 提供排序键（例如“1.2 万”写 `data-value="12000"`）。
  - **筛选与计数**：同一作用域内的 `[data-hs-table-filter]` 输入框按整行文字筛选（不区分大小写），`[data-hs-table-count]` 显示“可见 / 总数 行”。作用域是最近的 `[data-hs-table-scope]` 祖先，没有时是 `.hs-table-wrap` 的父元素。没有匹配时脚本插入一行 `tr.hs-table-empty`（“没有包含……的行”）：单元格的 `colspan` 按表格的真实列数（计入 `colspan` 与多行表头的 `rowspan`）；表格比滚动容器宽时，提示文字（`span.hs-table-empty__msg`）用 `position: sticky` 钉在容器的可见宽度内，横滚到哪里都在视野里（实测 390px 与 1280px）。刷新后浏览器恢复的输入框内容在初始化时立即生效。
  - **匹配高亮**：可见行里与查询相同的文字用 CSS 自定义高亮标出：`CSS.highlights` 中名为 `hs-match` 的 Highlight，样式为 data.css 里的 `::highlight(hs-match)`（底色 `--color-mark`，与 `<mark>` 相同）。高亮是覆盖在原有文字上的范围，不插入元素，所以不影响排序、复制、小数点尾巴和读屏；匹配可以跨越行内元素（`12<span>.5</span>`）。清空筛选即清除。页上所有表格共用这一个 Highlight，各自只替换自己的范围。
  - **查询写进网址**（可选）：在 `.hs-table-wrap`（或 `table`、`[data-hs-table-scope]`）上加 `data-hs-table-url`。查询以 `#q=<encodeURIComponent 后的文字>` 写进地址（`history.replaceState`：不产生历史记录、不滚动、不触发 `hashchange`；停止输入 150ms 后写入），载入时、以及地址变成 `#q=…` 时（例如点了 `<a href="#q=温度">`）读回并筛选。其他 `#…` 片段是页内锚点：不会被当成查询；第一次写入查询前地址里的锚点会在清空筛选时放回；筛选期间跟随一个页内锚点，地址里就只剩那个锚点（筛选框保持原值）。片段是整页共享的，每页只给一张表开启。

```html
<div class="hs-table-wrap" data-hs="table" data-hs-table-url role="region" tabindex="0" aria-labelledby="tab-m-cap">…</div>
```
- **状态**：`aria-sort="ascending|descending"`；筛选后被隐藏的行 `hidden`，匹配文字高亮。排序、筛选结果都会播报（筛选在停止输入 500ms 后播报；从网址恢复的查询不播报，计数与输入框显示它）。
- **响应式**：窄屏横滚，不缩小字号；表格超过容器宽度时，核心脚本自动给 `.hs-table-wrap` 加 `tabindex="0"`、`role="region"` 与名称以便键盘滚动（不再需要 `hs-code.js`；作者手写的 `tabindex` 不动）。
- **可访问性与键盘**：`caption` 写清口径与分母；列头 `th scope="col"`，行头 `th scope="row"`；排序按钮是原生 `button`（Tab 进入，Enter / Space 排序）；筛选框里 Esc 清空。排序按表格的真实列网格取列，多行表头里（例如第二行）的排序按钮也排对列；正文行里有合并单元格的表不支持排序。
- **动效级别**：L3（排序时的 FLIP 重排 `--duration-scene`；减少动态时不移动）。
- **组合建议**：图（结论）→ `details.hs-chart__data`（同源数据）；长明细表放在报告末尾并加 `data-max`。

## 比较矩阵

- **用途**：若干选项在若干特性上的是 / 否 / 部分。
- **何时用（何时不用）**：特性是离散判断时。程度差异用数值表。

```html
<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="tab-dec-cap">
  <table class="hs-table hs-matrix">
    <caption id="tab-dec-cap"><span class="hs-label">表 2</span>解码策略与温度的关系</caption>
    <thead><tr><th scope="col">策略</th><th scope="col">每步随机</th><th scope="col">随分布形状调整</th></tr></thead>
    <tbody>
      <tr><th scope="row">贪心</th><td><span class="hs-no">否</span></td><td><span class="hs-no">否</span></td></tr>
      <tr><th scope="row">温度采样</th><td><span class="hs-yes">是</span></td><td><span class="hs-partial">整体缩放</span></td></tr>
    </tbody>
  </table>
</div>
```

- **类名与属性**：`table.hs-matrix`：列头与单元格居中，首列左对齐。`.hs-yes`（成功色 ●）、`.hs-no`（淡色 ○，文字弱色）、`.hs-partial`（警示色 ◐）；符号由 CSS 生成，单元格里写文字。
- **状态 / 动效**：无。
- **响应式**：横滚。
- **可访问性与键盘**：符号只是辅助，“是 / 否 / 部分”必须写成文字。
- **组合建议**：矩阵后用一段话说明最重要的差异。

## 时间线

- **用途**：按时间排列的事件；`--dated` 版本把日期放在左栏。
- **何时用（何时不用）**：顺序与间隔本身是信息时。与时间无关的步骤用 `.hs-steps`。

```html
<ol class="hs-timeline hs-timeline--dated">
  <li data-major><time datetime="1983">1983</time><div><p class="hs-timeline__title">模拟退火</p><p class="hs-timeline__body">从高温开始逐步降温，在组合优化中寻找好的解。</p></div></li>
  <li aria-current="true"><time datetime="2017">2017</time><div><p class="hs-timeline__title">温度缩放</p><p class="hs-timeline__body">单参数的事后校准。</p></div></li>
</ol>
```

- **类名与属性**：`ol.hs-timeline`（左侧圆点 + 竖线）> `li`；`time` 或 `.hs-timeline__date`（强调色半粗等宽数字）；`.hs-timeline__title`（强文字半粗）；`.hs-timeline__body`（弱色小字）。`li[data-major]` 实心圆点；`li[aria-current]` 实心圆点 + 光环。`--dated`：≥768px 时第一个子元素是 7rem 的右对齐日期栏，其余进第二列。
- **状态**：`aria-current`（值可用 `"true"`、`"date"` 等）。
- **响应式**：767.98px 以下日期在上、内容在下。
- **可访问性与键盘**：日期用 `<time datetime>`；精度不同的日期（约 1868 年、1953 年 3 月）在文字里写清。
- **动效级别**：无。
- **组合建议**：变更日志、档案、项目复盘；与详情窗格并排时用 [layout.md](../design/layout.md) 的 L10 `.hs-chronicle`。横向图像时间线见 [media.md](media.md) 的 `.hs-vtimeline`。

## 图表容器与 `HS.chart`

- **用途**：带标题、读数、同源数据表的 SVG 图表。`HS.chart` 负责坐标轴、刻度、直接标签、参考线、注释、指针与键盘读数、生成数据表，以及 `update()` 时按 key 保持对象身份的过渡。
- **何时用（何时不用）**：需要交互读数或会随参数更新的图。只读的静态图优先由构建脚本输出 SVG（同样使用 `.ch-*` 类）。

```html
<figure class="hs-chart" id="fig-curve">
  <div class="hs-chart__head">
    <p class="hs-chart__title">熵随温度变化</p>
    <p class="hs-chart__sub">单位：nat（示例数据）</p>
  </div>
  <div class="hs-chart__canvas" id="curve"></div>
  <p class="hs-chart__readout">用鼠标指向曲线，或聚焦图后按左右方向键读取数值。</p>
  <figcaption><span class="hs-label">图 2</span>熵随温度单调上升。<span class="hs-source">数据：示例。</span></figcaption>
</figure>
<script>
document.addEventListener('hs:ready', function () {
  var chart = HtmlStyle.chart('#curve', {
    type: 'line',
    title: '熵随温度变化',
    describe: '温度从 0.5 到 2，熵从 0.6 升到 1.5（示例数据）。',
    x: { label: '温度 T', format: '0.0' },
    y: { label: 'H（nat）', format: '0.0', zero: true },
    series: [{ id: 'h', name: '熵', label: true, dots: true, values: [{ x: 0.5, y: 0.6 }, { x: 1, y: 1.1 }, { x: 2, y: 1.5 }] }],
    rules: [{ axis: 'y', value: 1.79, label: '上限 log 6' }],
    annotations: [{ x: 1, y: 1.1, text: 'T = 1', dx: 24, dy: -24 }]
  });
  /* 之后：chart.update({ series: [...] }) */
});
</script>
```

- **容器类名**：`.hs-chart`（grid）> `.hs-chart__head`（`.hs-chart__title` + `.hs-chart__sub`）、`.hs-chart__canvas`（`position: relative`，里面的 `svg` 撑满宽度；`HS.chart` 会自动给宿主加这个类）、`.hs-chart__readout`（读数文字，初始文字作为默认值保存在 `data-default`）、`details.hs-chart__data`（数据表，`summary` 为弱色小字）。
- **`HS.chart(host, spec)`**：`host` 为元素或选择器；返回对象有 `update(partialSpec)`（与旧 spec 浅合并后重画）。`spec` 字段：

| 字段 | 取值与默认 | 说明 |
|---|---|---|
| `type` | `'line'`（默认）· `'bar'` · `'scatter'` · `'heatmap'` | 面积与区间不是独立类型，而是系列上的 `area` / `band` 开关 |
| `width` `height` | 640 · 320 | `viewBox` 尺寸；文字由 `--hs-k` 保持设计字号 |
| `margin` | `{top:18, right:28, bottom:38, left:48}` | 可部分覆盖。没有写的上、下、左边距按文字的实际渲染尺寸自动加宽（不小于默认值）：左边距容纳最宽的 y 轴刻度（热力图为最宽的行名）；上边距容纳最上面的 y 刻度的上半截，有 y 轴标题时再加标题一行，标题在该刻度上方；下边距容纳刻度线与一行 x 刻度，有 x 轴标题时再加标题一行，标题在刻度下方。x 刻度按量得的字高挂在轴线下方。图的尺寸变化、字体加载后重新计算。写了的边保持不变，标题仍放在不越出 viewBox 上缘的位置 |
| `title` `describe` | 字符串 | 写入 SVG 的 `title` / `desc`，也是数据表 caption 的默认值 |
| `x` | `{ type:'band', domain, padding:0.22, ticks:6, format, label, nice }` | 图表 `type:'bar'` 或 `x.type:'band'` 时为分类轴（`domain` 给出顺序；线、点、注释、参考线与读数都落在分类带中心，柱占满分类带）；否则为线性轴。`format` 见 `HS.format`（分类轴只接受函数）。`nice:false` 关闭刻度取整 |
| `y` | `{ domain, zero, ticks:5, format, label, nice }` | 柱状图和 `zero:true` 时包含 0 |
| `series[]` | `{ id, name, values, className, area, band, errorbars, dots, r, dashed, label, labelDy, labels, labelFormat }` | 见下 |
| `stacked` | `false` | 仅柱状图：同一 x 上的各系列按顺序累加（正值从 0 向上、负值向下），未给 `y.domain` 时 y 轴自动包含累计值 |
| `rules[]` | `{ axis:'x'\|'y', value, label }` | 参考线（`.ch-rule`）与标签 |
| `annotations[]` | `{ x, y, text, dx:30, dy:-30 }` | 引线（`.ch-annot`）+ 标记圈（`.ch-marker`）+ 文字（`.ch-annot-text`） |
| `readout` | 默认开启（热力图除外） | `false` 关闭指针与键盘读数 |
| `table` | 默认生成 · `false` · `{ caption, maxRows:60 }` | 超过 `maxRows` 时按步长抽样并在 caption 注明 |
| `heat` | `{ rows, cols, values, format, labels }` | 热力图数据；`values` 为 `rows × cols` 二维数组，`labels:false` 不显示格内数字 |

  - 系列：`values` 为 `{x, y}` 数组，另可有 `y0` / `y1`（区间上下界）、`key`（对象身份，默认柱为 x、点为序号）、`r`（散点半径）、`className`（只对柱生效，追加到该柱）。`className` 缺省时按顺序取 `ch-s1…ch-s5`；写 `'ch-context'` 让该系列退为灰色背景。`area:true` 画到基线的面积；`band:true` 用 `y0`–`y1` 画区间带（同时仍画 `y` 的中心线，所以每个点都要有 `y`）；`errorbars:true` 在每个点画误差条（见下）；`dots:true` 在线上画点；`dashed:true` 虚线；`label:true` 在线末尾直接标注系列名（或写字符串），`labelDy` 微调；柱状图 `labels:true` 在柱顶标数值，格式 `labelFormat`；堆叠时数值写在段内居中，字色按对比度选（同热力图，见下），段高不到标签字号的 1.15 倍时隐藏（图宽变化时重新判断；数据表与读数里仍有该值）。
  - 误差条：`errorbars:true` 的系列在每个点画一条 `path.ch-err`：从 `y0` 到 `y1` 的竖线，两端各一道短横（半宽 4 个 viewBox 单位，分类轴上不超过分类带的四分之一），线宽 `--graphic-stroke`。折线与散点上为系列色，画在点的下面；并列柱上为 `.ch-err--bar`（`--color-text-strong`），柱顶数值标签移到误差条上端之上；堆叠柱不画。`x`、`y0`、`y1` 任一不是有限数的点不画误差条（`y` 缺失而 `y0`、`y1` 都有值时照画，与区间带相同）。数据表为该系列加“名称 下界”“名称 上界”两列，读数写成“名称 值（下界–上界）”。y 轴在没有 `y.domain` 时自动包含所有 `y0` / `y1`。

```js
HtmlStyle.chart('#err', { type: 'line', series: [{ id: 'm', name: '均值', errorbars: true, dots: true,
  values: [{ x: 1, y: 2.0, y0: 1.6, y1: 2.4 }, { x: 2, y: 2.6, y0: 2.1, y1: 3.0 }] }] });  /* 示例值 */
```
- **缺失值与退化数据**：`y`（或 `y0` / `y1`）为 `null`、`undefined`、`NaN`、`±Infinity` 的点是缺口：折线在此断开（不跨过缺口连线），面积与区间带只画有值的点，散点与标签跳过它，柱高为 0，堆叠时按 0 计；数据表写“—”（无穷写“∞”）。前后都没有可连的邻点的单个点画成圆点，所以只有一个点的系列也看得见。定义域退化时自动展开：没有有效数据 → [0, 1]；只有一个取值（常数序列、单点、全零）→ 该值 ± max(10 % × |值|, 1)；跨度小于该量级的双精度分辨率（约 10⁻¹² 倍）时同样处理；显式给出的相同端点（`domain: [2, 2]`）也一样。刻度循环有上限，SVG 属性里不会出现 `NaN`。热力图的缺失格用 `.hm-none`（井色），格内写“—”。刻度格式为 `'auto'`（省略时即是）时，一条轴上的刻度用同一种写法：小数位数由刻度步长决定（步长 2 → `0, 2, …, 10`；0.2 → `0.0, 0.2, …, 1.0`；0.05 → `0.05, 0.10, …`），带英文千分位；最大刻度达到 10⁹ 或步长小于 10⁻⁶ 时整轴改用科学计数法（`2e14`、`2e-8`），不写 19 位的千分位整数或一串零。压力测试页“退化数据”一节逐项实测这些情况。
- **状态**：宿主获得 `tabindex="0"`、`role="group"` 与说明键盘用法的 `aria-label`。指针移动或 ←/→/Home/End 时显示竖向读数线，并把“x = …：系列 值，……”写进 `.hs-chart__readout`；分类轴按分类顺序移动，数值轴从小到大；键盘操作同时播报，Esc 或失焦隐藏。
- **响应式**：SVG 按 `viewBox` 缩放；刻度与标签字号由 `--hs-k` 保持（clamp 在 0.5–2.6 倍之间）。文字相对变宽时边距自动加宽（见 `margin`），两端的 x 刻度向内对齐，不越出图框。同一条轴（含热力图的行名与列名）的刻度文字在当前渲染尺寸下会互相重叠时均匀抽稀：保留每第 k 个（取不重叠的最小 k；横向相邻文字至少隔 0.25em），分类轴尽量保留首尾两个；原点处第一个 x 刻度碰到 y 刻度时，分类轴隐藏 y 刻度、数值轴隐藏 x 刻度。被抽掉的刻度 `display: none` 并带 `data-hs-fit-hidden`（与热图格内数字相同的约定），SVG 上 `data-hs-hidden-ticks` 记个数；图变宽后重新判断并显示回来，网格线不受影响，数值都在数据表里。窄屏上考虑把横向图改为竖向 small multiples。
- **高密度图在窄屏横滚**：热图、宽矩阵这类格子不能再小的图，给画布加 `.hs-chart__canvas--scroll`，并用 `--hs-chart-min` 指定最小绘制宽度（通常等于 viewBox 宽度 ÷ 16，单位 rem）。窄于这个宽度时图在自己的框里横滚，页面不溢出；真正可以滚动时核心脚本给它 `tabindex="0"`、`role="region"` 与名称“可横向滚动的图：图 N”。打印时整图等比缩到纸宽（`--hs-k` 归 1，标签随图缩小，数值仍以数据表为准）。压力测试页图 3 用的就是它（`--hs-chart-min: 63.12rem`，对应 viewBox 1010）。
- **可访问性与键盘**：`title` / `describe` 写清结论；自动生成的数据表是图的等价物，保留它（`table:false` 只在你另外提供了同源表格时使用）。数据表外层是 `tabindex="0"`、`role="region"`、`aria-label="数据表：表题"` 的横滚容器。系列名称、坐标轴标签、类别名与表题在生成数据表时都会做 HTML 转义。
- **动效级别**：L2–L4。首次绘制直接是终态几何，不从基线长出，也不淡入（比较型图表一打开就可读）。`update()` 时已有的标记按 key 用 `HtmlStyle.tween` 从当前位置补间到新位置（需要 `hs-motion.js`；`--duration-narrative`；再次 `update()` 时从当前插值继续）；新进入的标记在终态位置淡入，离开的淡出后移除（`HtmlStyle.animate`，每个标记一个 `fade` 通道，`--duration-state`，进入 `--ease-enter`、离开 `--ease-exit`；淡入的终点是标记自己的 CSS 不透明度，面积、区间带、被淡化的系列不会先变成不透明）。正在淡出的标记在下一次 `update()` 里回来时复用同一个节点，从当前不透明度淡回，不会丢失或画成两个。减少动态或没有 `hs-motion.js` 时一切直接到位；淡变进行中切换到减少动态，淡变立即结束（离开的标记随即移除）。热力图的更新不补间也不淡变。图上没有 CSS 几何过渡。不要用动画做分析比较。
- **组合建议**：图 + `.hs-key` 句中图例（[editorial.md](editorial.md)）+ 数据表；会被参数驱动的图在 `HS.explorable` 的 `render` 里调用 `chart.update()`。

## SVG 图表词汇（`.ch-*`）

- **用途**：手写或构建脚本输出 SVG 时使用的类，与 `HS.chart` 生成的完全一致。颜色、线宽与字号都来自 token，自动适应深浅主题与打印。
- **何时用（何时不用）**：所有数据图。示意图用 [technical.md](technical.md) 的 `.dg-*`。

```html
<svg viewBox="0 0 320 160" role="img" aria-labelledby="mini-t">
  <title id="mini-t">两个系列的折线（示例）</title>
  <g class="ch-grid"><line x1="40" x2="300" y1="40" y2="40"/><line x1="40" x2="300" y1="90" y2="90"/></g>
  <g class="ch-axis"><line x1="40" x2="300" y1="140" y2="140"/><text class="ch-tick" x="34" y="44" text-anchor="end">1.0</text><text class="ch-tick" x="34" y="94" text-anchor="end">0.5</text></g>
  <path class="ch-line ch-context" d="M40,120L300,80"/>
  <path class="ch-line ch-s1" d="M40,130L170,70L300,40"/>
  <circle class="ch-dot ch-s1" cx="300" cy="40" r="4"/>
  <text class="ch-label" x="306" y="44">温度缩放</text>
  <line class="ch-rule" x1="40" x2="300" y1="60" y2="60"/>
</svg>
```

- **类名**：
  - 网格与轴：`.ch-grid`（`line` 或包住线的 `g`）、`.ch-axis`（轴线与刻度线；其中的 `text` 同刻度样式）、`.ch-tick`（刻度文字，等宽数字）、`.ch-tick--lg`（14px）、`.ch-title`（轴标题）。
  - 标记：`.ch-line`（2.25 线宽，圆角端点）、`.ch-area`（16% 透明填充）、`.ch-band`（14% 透明区间带）、`.ch-err`（误差条：竖线加两端短横，系列色，`--graphic-stroke` 线宽；`.ch-err--bar` 画在柱上时改用 `--color-text-strong`）、`.ch-bar`、`.ch-dot`（表面色描边）。
  - 系列色：`.ch-s1…ch-s5`（`--color-data-1…5`）、`.ch-context`（`--color-data-context` 灰）；没有系列类时用 `--color-data-focus`（强调色）。这些类设置 `--hs-series`，也可以给 `.hs-swatch` 用。
  - 修饰：`.ch-dash`（虚线）、`.ch-label`（直接标签）、`.ch-label--muted`、`.ch-label--inverse`（反色字，用于深色填充上的段内标签）、`.ch-label--halo`（`--color-text-inverse` 描边作底，用于中间调填充）、`.ch-annot`（注释引线）、`.ch-annot-text`、`.ch-marker`（空心强调色标记圈）、`.ch-rule`（强调色虚线参考线）、`.ch-focus-ring`（焦点环）。
  - 联动：SVG 上的 `[data-hs-series-dim]` 让其中没有 `[data-active]` 的 `.ch-line`、`.ch-bar` 降到 25%（由颜色键脚本设置，也可以由页面脚本设置）。
  - 文字尺寸：所有文字类使用 `calc(var(--hs-fs, var(--text-svg)) * var(--hs-k, 1))`；SVG 放在 `.hs-figure`、`.hs-plate`、`.hs-chart`、`.hs-panel`、`.hs-viewport`、`.hs-diagram` 或 `[data-hs-fit-scope]` 里时，核心脚本自动写入 `--hs-k`。
- **状态**：`[data-active]`、`[data-hs-series-dim]`。
- **可访问性与键盘**：`role="img"` + `title`（+ `desc`）；颜色不是唯一编码，用直接标签或线型区分系列。
- **动效级别**：`.ch-bar`、`.ch-dot`、`.ch-line`、`.ch-area` 的透明度变化有 `--duration-fast` 过渡。几何属性没有 CSS 过渡：页面脚本改动手写 SVG 的几何时用 `HtmlStyle.tween`（`examples/flagship/` 即如此），减少动态时它直接写终值。
- **组合建议**：一张图只强调一个系列（`ch-s1` 或焦点色），其余用 `ch-context`，并在线末尾直接标注。

## 图例与色阶

- **用途**：分类图例、顺序色阶、发散色阶。
- **何时用（何时不用）**：能直接标注时优先直接标注，或用句中颜色键；系列多于三个且无法直接标注时再用图例。

```html
<ul class="hs-legend">
  <li><span class="hs-swatch hs-swatch--line ch-s1"></span>温度缩放</li>
  <li><span class="hs-swatch hs-swatch--line ch-context"></span>未校准</li>
  <li><span class="hs-swatch hs-swatch--dot ch-s2"></span>单个样本</li>
</ul>

<div class="hs-legend hs-legend--seq">
  <span>每格样本数</span>
  <div class="hs-legend__ramp" aria-hidden="true"></div>
  <div class="hs-legend__ends"><span>0</span><span>120</span></div>
</div>
```

- **类名与属性**：`.hs-legend`（无符号的横向列表）> `li` > `.hs-swatch`（0.9rem 色块，颜色来自 `--hs-series`，配合 `.ch-s1…5` / `.ch-context`）+ 文字；`.hs-swatch--line`（短线）、`.hs-swatch--dot`（圆点）。色阶：`.hs-legend--seq`（纵向，最宽 16rem）> 标题 + `.hs-legend__ramp`（`--color-seq-1…7` 渐变）或 `.hs-legend__ramp--div`（`--color-div-n3…p3` 发散渐变）+ `.hs-legend__ends`（两端数值，等宽数字）。
- **状态 / 动效**：无。
- **响应式**：自动换行。
- **可访问性与键盘**：色块是装饰；文字说明系列。色阶两端写出实际数值与单位。
- **组合建议**：热力图配顺序色阶；正负差异配发散色阶（零点在中间）。

## 热力图

- **用途**：两个分类维度上的数值矩阵。
- **何时用（何时不用）**：行列都是分类、需要看整体格局时。需要精确比较时配同源数据表（`HS.chart` 自动生成）。

```html
<figure class="hs-chart">
  <div class="hs-chart__canvas" id="heat"></div>
  <figcaption>每个桶内的样本数（示例数据）。</figcaption>
</figure>
<script>
document.addEventListener('hs:ready', function () {
  HtmlStyle.chart('#heat', {
    type: 'heatmap', title: '样本数', height: 220,
    heat: { rows: ['A', 'B'], cols: ['低', '中', '高'], values: [[3, 10, 24], [7, 15, 2]], format: 'int' }
  });
});
</script>
```

- **类名与属性**：生成的格子为 `rect.hm-cell.hm-1…hm-7`（`--color-seq-1…7`，在全体值的最小与最大之间线性分 7 级，1 浅 7 深；深色主题下色阶反转）。格内文字 `.hm-label` 至少 12px（`--text-2xs`）；字色逐格按对比度选：读出格子的计算填充色，比较它与 `--color-text-strong`（`.hm-label--light`）和 `--color-text-inverse`（`.hm-label--dark`）的 WCAG 对比度，取较高的一个；内置顺序色阶 7 级在浅深主题下均达到 ≥4.5:1，无需 halo，自定义填充或堆叠柱段中两者都不到 4.5:1 时再启用 `.hm-label--halo` / `.ch-label--halo`（3px 的 `--color-text-inverse` 描边作底，数字对 halo 约 11.6:1 以上）。图周围的配色可能变化时重新选择：系统深浅色切换，或根元素、图的任一祖先的 `class`、`data-theme`、`data-surface` 改变（例如页面脚本给外层加上或去掉 `.hs-plate--lit`）；由一个全文档的 MutationObserver 负责，只重画位于被改动元素之内的图。更新数据时格子与标签按行列位置复用，几何直接到位（没有补间与淡变）。手写 SVG 时使用同样的类，并自己按上面的规则选字色。
- **状态**：热力图没有指针读数（`readout` 不适用），依靠格内数字与数据表。
- **响应式**：格内数字按设计字号显示，图变窄时格子变小。核心脚本（`HtmlStyle.fitText`，HS.chart 与手写 SVG 都适用）逐个检查格内标签：放不进自己的格子（左右各留 1px，高度至少 1em）时隐藏（`display: none` + `data-hs-fit-hidden`，SVG 上 `data-hs-hidden-labels` 记个数），图变宽后再显示；数字留在数据表里。标签所在的格子是 HS.chart 关联的格，手写 SVG 则是锚点落在其中的 `.hm-cell`（或 `[data-hs-cell]`；任意标签可用 `[data-hs-cell-label]` 参与）。默认逐个隐藏，所以可能只有一部分格子有数字；希望“要么全显示、要么全不显示”时在 `svg` 上加 `data-hs-cell-labels="together"`。行列很多时仍可直接 `labels:false`。行名与列名是刻度文字，放不下时按“图表容器”的响应式规则均匀抽稀（保留首尾），图变宽后再显示。
- **可访问性与键盘**：配 `.hs-legend--seq` 色阶并写出两端数值。
- **动效级别**：无。
- **组合建议**：热力图 + 色阶 + 数据表。

## 散点

- **用途**：两个连续变量的关系。
- **写法**：`HS.chart(host, { type: 'scatter', series: [{ id, name, r, values: [{x, y, r, key}] }] })`；只画点（`.ch-dot`），不画线，可配 `rules` 与 `annotations`。手写时使用 `circle.ch-dot.ch-s1`。
- **何时用（何时不用）**：点数在几百以内。上万个点改用 canvas（见 [spatial.md](spatial.md) 的画布约定）或分箱后的热力图。
- **可访问性**：指针 / 键盘读数按 x 值逐个移动；同一 x 上的多个系列一起读出。

## 数据标注

- **用途**：把解释直接写在图上：参考线、转折点、异常值。
- **何时用（何时不用）**：读者需要知道“看哪里”时。关键结论不要只放在悬停里。

```html
<div class="hs-chart__canvas">
  <svg viewBox="0 0 320 160" role="img" aria-label="带标注的曲线（示例）"><path class="ch-line ch-s1" d="M20,140L300,30"/></svg>
  <p class="hs-annot" style="inset-inline-start: 58%; inset-block-start: 8%">此处开始饱和（示例标注）</p>
</div>
```

- **类名与属性**：SVG 内：`.ch-rule`（参考线）、`.ch-annot`（引线）、`.ch-marker`（标记圈）、`.ch-annot-text`（注释文字）；`HS.chart` 的 `rules` 与 `annotations` 生成同样的元素。HTML 叠加：`.hs-annot`（绝对定位、左侧强调色细线、半透明表面底、`--text-xs`、不响应指针），用行内的 `inset-inline-start` / `inset-block-start`（百分比）定位；容器必须是定位元素（`.hs-chart__canvas`、`.hs-figure__frame`、`.hs-hotspots` 都已是 `position: relative`）。
- **状态**：无。
- **响应式**：`.hs-annot` 没有窄屏规则，可能盖住数据；窄屏上改为图下的文字说明，或改用 SVG 内的标注（随图缩放）。
- **可访问性与键盘**：标注内容要在图注或正文中同样出现。
- **动效级别**：无。
- **组合建议**：一张图 1–3 条标注。

## 洞见句

- **用途**：一个大号数字锚定一句结论，并写明依据。
- **何时用（何时不用）**：报告的分节结论。数字没有分母或条件时不要放大。

```html
<div class="hs-insight">
  <p class="hs-insight__figure">−8.9 pt</p>
  <p class="hs-insight__text">温度缩放后，校准误差下降了 8.9 个百分点。</p>
  <p class="hs-insight__basis">测试集 n = 2000；单个种子（示例值）。</p>
</div>
```

- **类名与属性**：`.hs-insight`（上细线）> `.hs-insight__figure`（`--text-2xl` 强调色等宽数字）+ `.hs-insight__text`（强文字）+ `.hs-insight__basis`（弱色小字依据）。≥768px 时数字占 10rem 左栏。
- **状态 / 动效**：无。
- **响应式**：767.98px 以下上下排列。
- **可访问性与键盘**：数字与单位写在一起；百分点与百分比区分清楚。
- **组合建议**：结论先行的报告：每节一个洞见句 + 一张图。

## 仪表盘面板

- **用途**：不同跨度的面板网格，避免等大卡片阵列。
- **何时用（何时不用）**：一屏内需要同时看到多个视图时。线性报告不用仪表盘。

```html
<div class="hs-dash">
  <section class="hs-dash__panel" data-span="8" aria-labelledby="p-trend"><h3 id="p-trend">趋势</h3><p>图……</p></section>
  <section class="hs-dash__panel" data-span="4" aria-labelledby="p-kpi"><h3 id="p-kpi">关键指标</h3><p>……</p></section>
  <section class="hs-dash__panel" aria-labelledby="p-table"><h3 id="p-table">明细</h3><p>表……</p></section>
</div>
```

- **类名与属性**：`.hs-dash`（≥1024px 为 12 列网格，更窄时单列；间距 `--space-4`；子元素默认占满一行）> `.hs-dash__panel`（白底细框、`--radius-lg`；其中 `h3` 缩为 `--text-base`）。`data-span="3|4|5|6|7|8|9"` 只在 ≥1024px 生效；不写 `data-span` 即整行。
- **状态 / 动效**：无。
- **响应式**：1023.98px 以下全部单列。
- **可访问性与键盘**：每个面板一个标题；面板顺序就是窄屏阅读顺序。
- **组合建议**：最重要的视图跨 8 列放在左上；需要协调多视图时，用一个 `HS.explorable` 模型驱动所有面板。

## 参数模型：`HS.explorable` 与 `data-hs-out`

- **用途**：读者改变输入（滑杆、单选、复选、数字框），一个 `compute` 函数算出派生值，所有标了 `data-hs-out` 的位置（读数、KPI、正文里的数字）同步更新，`render` 负责画图。
- **何时用（何时不用）**：读者的问题空间大于作者能静态列举的例子时。默认状态必须就是主论证状态，静态 HTML 里先写好默认值。

```html
<figure class="hs-plate hs-plate--lit hs-explorable" id="temp-model" aria-labelledby="tm-title">
  <div class="hs-plate__head"><p class="hs-plate__title" id="tm-title">温度如何改变最大概率</p><p class="hs-plate__hint">拖动滑块或使用方向键</p></div>
  <div class="hs-explorable__controls">
    <div class="hs-slider">
      <label for="tm-t">温度 T</label>
      <input class="hs-range" id="tm-t" name="t" type="range" min="0.1" max="5" step="0.05" value="1" data-format="0.00" style="--hs-fill: 18.37%">
      <output for="tm-t" data-hs-out="t" data-format="0.00">1.00</output>
    </div>
  </div>
  <p class="hs-explorable__readout"><span>最大概率 <b data-hs-out="pmax" data-format="pct1">50.4%</b></span></p>
  <p class="hs-explorable__presets">试试
    <button class="hs-chip" type="button" data-hs-preset='{"t":0.2}'>接近贪心 0.2</button>
    <button class="hs-chip" type="button" data-hs-reset>恢复默认</button>
  </p>
  <figcaption>logits 为假设值（3.2, 2.5, 1.9, 1.1, 0.4, −0.3）。</figcaption>
</figure>
<p>当温度为 <span class="hs-var" data-hs-model="temp-model" data-hs-scrub="t" data-hs-out="t" data-format="0.00" data-label="温度">1.00</span> 时，最大概率是 <span class="hs-var" data-hs-model="temp-model" data-hs-out="pmax" data-format="pct1">50.4%</span>。</p>
<script>
document.addEventListener('hs:ready', function () {
  var z = [3.2, 2.5, 1.9, 1.1, 0.4, -0.3];
  HtmlStyle.explorable('#temp-model', {
    compute: function (s) {
      var m = Math.max.apply(null, z.map(function (v) { return v / s.t; }));
      var e = z.map(function (v) { return Math.exp(v / s.t - m); });
      var sum = e.reduce(function (a, b) { return a + b; }, 0);
      return { pmax: Math.max.apply(null, e) / sum };
    },
    render: function (state, derived, ctx) { /* 画图；ctx.source 为 init|input|change|preset|reset|scrub|api */ }
  });
});
</script>
```

- **类名与属性**：
  - 输入：容器内所有带 `name` 的 `input` / `select` / `textarea`。`range` 与 `number` 读成数字，`checkbox` 读成布尔值，`radio` 取选中项（数字字符串转成数字）。范围滑杆的 `--hs-fill` 与 `aria-valuetext` 由脚本维护（格式取 `data-format`，单位取 `data-unit`）。
  - 输出：`[data-hs-out="键"]`，键可以是输入名或 `compute` 返回的字段；数字按 `data-format` 格式化。容器有 id 时，容器外带 `data-hs-model="容器id"` 的元素（或其后代中的 `[data-hs-out]`）也会更新。**归属规则**：元素自己或祖先写了 `data-hs-model` 时，只属于那个模型（即使它在另一个模型的容器里）；没写时属于包含它的模型。输出、预设、重置与行内可拖数字都按这条规则绑定，所以两个模型可以使用同名输入。`[data-hs-roll]` 让数字从旧值滚动到新值（初次渲染不滚动）。
  - 预设与重置：`[data-hs-preset='{"t":0.2}']`（JSON，写入输入后更新并播报“已应用：……”）；`[data-hs-reset]` 恢复初始值。容器外的预设按钮需要 `data-hs-model`。
  - 行内可拖数字：`.hs-var[data-hs-scrub="输入名"]`：只绑定到它所属模型里的同名输入。可读名称用 `data-label` 指定（避免无脚本时在无角色 `<span>` 上挂 `aria-label`），脚本启用时写入 `role="slider"` 与 `aria-label` / `aria-valuenow / min / max / valuetext`。横向拖动（拖过 240px 走完整个范围），或用方向键按输入的 `step` 改值、PageUp / PageDown 一次 10 步、Home / End 到最小 / 最大值（`range` 输入没写 `min` / `max` 时按 0 / 100）。指针取消（`pointercancel`）或丢失捕获时结束拖动。
  - 布局类（patterns 层）：`.hs-explorable`、`__controls`（自动列宽）、`__readout`（等宽数字，`b` 为强文字）、`__presets`；`.hs-var`（强调色等宽数字）。
- **API**：`HS.explorable(el, { compute(state) → derived, render(state, derived, ctx) })` 返回 `{ update(), set(values), state }`，同时挂在 `el._hsExplorable`；每次更新在容器上派发 `hs:change`（`detail: { state, derived, source }`）。
- **状态**：所有输出同源，文字与图不会不一致。
- **响应式**：控件网格自动换行；手机上控件在图下方。
- **可访问性与键盘**：每个输入有 `label`；拖动数字有方向键替代（满足 2.5.7）；读数区不要加 `aria-live`（拖动时会刷屏），重要的结果写在 `output` 里。
- **动效级别**：L0（跟随输入）+ L2（`data-hs-roll`）。
- **组合建议**：夜色版面 + 控件 + 读数 + 句中可拖数字 + 打印时的静态默认状态（见 [patterns.md](../patterns.md) 的 Explorable）。

### 滑杆填充：`HS.rangeFill`

`.hs-range` 的轨道按 `--hs-fill` 填色。加载 `hs-data.js` 后，页面上**每一个** `.hs-range`（包括不在参数模型、回放控制器里的独立滑杆）都在加载时和每次 `input` 事件时按 `(value − min) / (max − min)` 更新 `--hs-fill`；带 `data-format` 或 `data-unit` 的同时更新 `aria-valuetext`。脚本直接改 `input.value` 不会触发事件，改完调用 `HS.rangeFill(input)`（或派发一个 `input` 事件）。回放控制器的时间轴由 `hs-motion.js` 自己维护，不受影响。没有加载 `hs-data.js` 的页面，独立滑杆的填充停在 CSS 默认的 50%，需要在标记里写好初始 `--hs-fill`。

## 数字格式：`HS.format(value, spec)`

| `spec` | 结果 |
|---|---|
| `'int'` | 四舍五入取整，千分位逗号：`1204.6 → "1,205"` |
| `'pct'` | 乘 100 取整加 %：`0.504 → "50%"` |
| `'pct1'`…`'pct9'` | 乘 100 保留 n 位：`0.504 → "50.4%"` |
| `'0.00'`（任意个 0） | 固定小数位：`1.5 → "1.50"` |
| `'0'` | 取整，无千分位 |
| `'sci'` | 科学计数法两位：`0.00012 → "1.20e-4"` |
| 函数 | 原样调用 |
| 省略或 `'auto'`（单个数值） | ≥1000 取整加千分位；≥10 保留一位并去掉“.0”；≥1 保留两位并只去掉一个末尾 0（`2 → "2.0"`，`1.5 → "1.5"`）；<1 保留两位有效数字（`0.5 → "0.50"`，`0 → "0.0"`） |
| 坐标轴上的 `'auto'`（`HS.chart` 的 `x.format` / `y.format` 省略时） | 整轴统一：小数位数 = 刻度步长的十进制位数（d3 的 precisionFixed），英文千分位：`0, 2, …, 10`、`0.0, 0.2, …, 1.0`、`0, 1,000, …, 5,000`；最大刻度 ≥ 10⁹ 或步长 < 10⁻⁶ 时整轴写成 `2e14`、`2e-8` |

- `null`、`NaN` 输出“—”，`±Infinity` 在所有内置格式下输出“∞”“-∞”（函数格式收到原值）。单个数值的 `'auto'`（表格、读数、柱顶标签、格内数字）按量级取位数，同一列里的数字位数可能不同；需要统一时写明格式。年份这类不该分组的整数在轴上写 `format: '0'`（`'auto'` 会写成 `1,990`）。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 地理可视化 / 地图 | **未实现**：没有投影、底图、瓦片或地理数据加载 | 构建脚本把地理数据投影成静态 SVG（路径带类名，配色用 `--color-seq-*` / `--color-div-*`），放进 [spatial.md](spatial.md) 的平移缩放视窗（`.hs-viewport.hs-infinite[data-hs="panzoom"] > .hs-viewport__stage > .hs-world > svg`）；图例用 `.hs-map-legend` + `.hs-legend--seq`；地点注释用 `.hs-hotspots`；同时提供按地区排序的 `.hs-table` 作为等价物 |
| 关系网络 / 概念图 | 无图表类型 | 可操作的网络用图探索器 `data-hs="graph"`（[spatial.md](spatial.md)）；静态概念图用 `.dg-*` 图元（[technical.md](technical.md)） |
| 刷选（brush）、缩放坐标轴 | 未实现 | 用滑杆或分段控件选择区间，交给 `HS.explorable` 重画 |
| 箱线图、小提琴图 | 无专属类型 | 区间带用 `band:true`，误差条用 `errorbars:true`（见 `HS.chart`）；分布用分位点（`.ch-dot`） |
| 实时数据流 | 未实现（无网络） | 不适用于离线页面；需要时在页面脚本中自行更新 `chart.update()` 并显示数据时间戳 |
| 数据下载 | 无专属组件 | `a.hs-button.hs-button--quiet[download]` 指向随页的 CSV / JSON |

## 实现现状与注意事项

- **粘性表头只在表格容器内部滚动时生效。**`.hs-table-wrap` 是横向滚动容器，同时也成为纵向的滚动容器，所以表头粘在容器顶端而不是页面顶端。想让表头在长表中保持可见，就给容器加 `data-max`（限高后在容器内滚动）。多行表头靠 `thead` 自身吸顶（只在 Chromium 中验证；不支持 `thead` 吸顶的浏览器里表头随表滚走，但各行不会重叠）。
- 冻结首列是可选的（`.hs-table--freeze`），不是默认：行头很宽时，冻结会在窄屏上占掉大半可视宽度。行头较短的宽表（如逐列比较的数值表）才加。
- KPI 的值过长（如 2⁶⁴ 的全部位数）时，`hs-data.js` 的 `HS.fitKpis` 会自动缩放 `--hs-kpi-size`（不低于 12px）并在必要时切换 `data-kpi-wide` 宽轨保持单行；无脚本时回退为单元格内折行，不压到相邻一格。必须连在一起的部分（如 `10⁻³²⁴`、数值与单位）用 `<span class="hs-nowrap">` 包住，否则可能在指数中间断开。
- **小数点对齐**只认 `.` 作小数点（`1.234,5` 这类写法不支持），从单元格里第一个 `.` 算起，所以 `n.a.` 之类的文字也会被切开，缺失值写“—”。整列按最长的小数部分对齐：一个特别长的尾巴（如 31 位小数）会把整列数字推向左边。测量时被隐藏的单元格沿用上次量得的宽度；由脚本新增或改写的表格要调用 `HtmlStyle.alignDecimals(scope)`。CSS 无法对齐小数点，没有 JS 时只有右对齐。
- **匹配高亮**依赖 CSS 自定义高亮（`CSS.highlights`，Chromium 105 起）；没有这个 API 的浏览器里筛选照常工作，只是没有高亮。只在 Chromium 中验证。少数大小写转换会改变字符串长度（如 `İ`），含这类字符的行仍按筛选显示，但不画高亮。
- **查询写进网址**用的是整页共用的 `#` 片段：每页只给一张表加 `data-hs-table-url`（多张表会读到同一个查询）。查询与页内锚点轮流占用这个片段：跟随锚点后地址里只剩锚点，筛选框里的文字不变。
- `HS.format(v, 'auto')` 对单个数值按量级取位数（见“数字格式”），同一表格列里的数字位数可能不同（`2.0`、`12.3`、`0.50`）；数据表、读数与柱顶标签都用它，需要统一时给 `y.format` / `labelFormat`。坐标轴刻度不受影响（整轴统一位数）。坐标轴的 `'auto'` 带千分位，年份写 `format: '0'`。
- `HS.chart` 的上、下、左边距随文字的渲染尺寸加宽，右边距固定（28 个 viewBox 单位）：窄屏上线末尾的系列名（`label: true`）、靠右的注释文字可能越出图框，需要时加大 `margin.right` 或改用图例。轴标题不折行也不截短，比图还宽的标题会越出 viewBox。边距加宽会让绘图区变小：在 320px 宽的 640 × 320 图里，有两条轴标题时上下边距约为 52 与 70（默认 18 与 38）；刻度很长的图考虑换单位或用科学计数法。
- 刻度文字与热图格内数字在放不下时隐藏，不会重叠；被隐藏的值都在数据表里。隐藏结果按屏幕上的渲染尺寸决定，打印时沿用（打印不重新测量）；`.hs-chart__canvas--scroll` 的图在打印时 `--hs-k` 归 1，文字比屏幕上相对更大或更小，屏幕上的抽稀结果对纸面不一定最优。
- 标签字色（热图、堆叠段内数值）跟随系统深浅色，以及根元素或图的任一祖先的 `class`、`data-theme`、`data-surface` 变化重新计算。内置顺序色阶 `--color-seq-1…7` 均已满足 ≥4.5:1 无需 halo，自定义填充或堆叠柱段才可能触发 `.hm-label--halo` / `.ch-label--halo`。用别的方式改变图周围的配色（例如脚本直接改写祖先 `style` 里的颜色变量、靠兄弟选择器换色）不会触发，需要再调用一次 `chart.update({})`。
- 误差条不画在堆叠柱上；没有箱线图、小提琴图（见“未实现”）。热力图的更新不补间也不淡变，行列数变化时直接重画。
