# 研究与论证组件 · research

实现位置：`assets/css/components/research.css`。本族几乎全部是 CSS：推理单元共用一套 `.hs-block[data-kind]` 语法，证据装置（公式、推导、算法、实验设置、结果与消融表、对照）各有专属类。定义回看与引用预览的脚本在 `assets/js/hs-reading.js`（见 [editorial.md](editorial.md)）。

## 什么时候读这份文件

- 写研究构想、论文笔记、学术文章、课程笔记：研究问题、动机、假设、关键洞见、方法、定义、假定、定理 / 引理 / 推论 / 命题、证明、例题、反例、局限、失效情形、案例。
- 需要编号公式与交叉引用、记号表、逐行带理由的推导、伪代码、实验设置卡、结果表与消融表、差值与置信区间、两种方法的逐行对照、多面板科学图。
- 不在这里：脚注、引用与参考文献的通用写法、提示框、摘要、主张强度标签见 [editorial.md](editorial.md)；排序与筛选表格、图表、KPI 见 [data.md](data.md)；代码块见 [technical.md](technical.md)；“主张—证据—边界”这类组合见 [patterns.md](../patterns.md)。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-reading.js" defer></script>   <!-- 仅当使用 data-hs-def 定义回看或引用预览 -->
<script src="html-style:assets/js/hs-navigation.js" defer></script> <!-- 仅当需要命令菜单索引公式与定义块 -->
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- 公式在源文件（`*.src.html`）里写 `data-tex` 由 `scripts/build.mjs` 本地转为 MathML Core，或在静态 HTML 中直接写真实的 MathML（`<math display="block">`）。不要把原始 LaTeX 当作已经渲染的公式。
- 编号（定义 1、式 (3)、算法 1、表 2）全部手写；需要自动编号时由构建脚本生成。
- 带 id 的 `.hs-block`、`.hs-equation`、`figure`、`table` 会进入命令菜单的“图表与公式”组。

## 速查

| 组件 | 根类 / 钩子 | 一句话 |
|---|---|---|
| 推理块语法 | `.hs-block[data-kind]` `.hs-block__head` `__kind` `__name` `__body` `__foot` | 一套结构，17 种 `data-kind` |
| 研究问题 | `data-kind="question"`；问题集 `ol.hs-rq-list` | 上下细线的大号衬线问句；Q1、Q2 编号列表 |
| 动机 | `data-kind="motivation"` | 无框，弱色标签 |
| 假设 | `data-kind="hypothesis"` | 警示色虚线框（未检验） |
| 关键洞见 | `data-kind="insight"` | 玫瑰色竖条 + 浅玫瑰底 |
| 方法 | `data-kind="method"` | 白底 |
| 定义 / 假定 | `data-kind="definition"` / `"assumption"` | 白底细框；假定用信息色标签 |
| 定理 / 引理 / 推论 / 命题 | `data-kind="theorem\|lemma\|corollary\|proposition"` | 白底 + 强调色竖条 |
| 证明 | `data-kind="proof"` | 无框，左线，末尾 ∎ |
| 例题 / 反例 | `data-kind="example"` / `"counterexample"` | 成功色 / 危险色浅底 |
| 局限 / 失效情形 | `data-kind="limitation"` / `"failure"` | 警示色 / 危险色浅底 |
| 案例 | `data-kind="case"`；两栏案例 `.hs-case` | 白底细框；元信息 + 正文 |
| 字段槽 | `dl.hs-slots` | 块内的“条件 / 现象 / 证据”字段 |
| 公式 | `.hs-equation` `__num` `__note` `__body` | 编号、可锚定、可横滚 |
| 记号表 | `table.hs-table.hs-notation` | 符号列用数学字体 |
| 推导 | `ol.hs-derivation` `__expr` `__why` | 每行：表达式 + 理由 |
| 算法 | `figure.hs-algorithm` `__io`、`.kw` `.cm`、`[data-indent]` | 上下粗线的伪代码 |
| 实验设置卡 | `dl.hs-setup`（`dd[data-missing]`、`div[data-wide]`） | 缺项显式标“缺失” |
| 结果表 | `table.hs-results`（`td[data-best]` `tr[data-base]` `tr[data-group-start]` `.hs-ci`） | 最优、基线、分组、区间 |
| 消融表 | `table.hs-ablation`（`td[data-changed]`） | 被改动的组件高亮 |
| 差值 | `.hs-delta[data-sign]` | 正负着色，正值自动加“+” |
| 对照 | `.hs-versus` `__row` `__head` | 同一维度上的 A / B 逐行对照 |
| 多面板图 | `.hs-panels` `.hs-panel` `.hs-panel__tag`（editorial 族） | (a)(b)(c) |

---

## 推理块语法：`.hs-block[data-kind]`

- **用途**：把论证拆成可以被引用、被检验的单元。同一套 HTML 结构，用 `data-kind` 表达角色；视觉差异全部来自 CSS。
- **何时用（何时不用）**：一个单元会被引用（“由定义 2”“见局限 1”）、或读者需要把它和正文区分开时用。连续的因果论证写成段落，不要把每段都包成块。

```html
<div class="hs-block" data-kind="definition" id="def-softmax">
  <p class="hs-block__head"><span class="hs-block__kind">定义 1</span> <span class="hs-block__name">带温度的 softmax</span></p>
  <div class="hs-block__body">
    <p>给定 logits 与温度 T &gt; 0，第 i 个候选的概率为……</p>
  </div>
  <p class="hs-block__foot">来源：本文约定。</p>
</div>
```

- **类名与属性**：
  - `.hs-block`：单列 grid（`grid-template-columns: minmax(0, 1fr)`，所以块里的宽表格、长公式只在自己的容器里横滚，不会把块撑出视口），间距 `--space-3`，内边距 `--space-5 / --space-6`，`--radius-lg`；直接子元素外边距清零。组件变量 `--hs-b`（标签与竖条色，默认强调色）、`--hs-b-surface`（底色，默认透明）。
  - `.hs-block__head`（`p`）> `.hs-block__kind`（种类与编号，用 `--hs-b` 着色）+ `.hs-block__name`（名称，CSS 在中文里加全角括号“（）”，在 `:lang(en)` 里加半角括号）。**两个 `span` 之间留一个空格**：flex 布局里看不出来；命令菜单与定义预览会按读者看到的文字补上间隔和括号，但复制、页内查找和外部索引拿到的是纯文本，没有空格时会读成“定义 1带温度的 softmax”。
  - `.hs-block__body`（子元素间距 `--space-3`）；`.hs-block__foot`（弱色小字：来源、条件、回链）。
  - `data-kind` 取值：`question` `motivation` `hypothesis` `insight` `method` `definition` `assumption` `theorem` `lemma` `corollary` `proposition` `proof` `example` `counterexample` `limitation` `failure` `case`。没有写 `data-kind` 时是无底色的强调色标签块。遵循单一边界原则：白纸底块（`definition`、`assumption`、`theorem`、`lemma`、`corollary`、`proposition`、`method`、`case`）放入纸面板 `.hs-plate`（非 `--outline`）或 `.hs-summary` 内时，自动退化为凹陷底色 `--color-surface-well` 并去掉外框，避免大框套小框。
- **状态**：无交互状态。`id` 让它可以被链接、被 `data-hs-def` 回看、被命令菜单索引。
- **响应式**：块内是普通流式内容；公式在自身容器里横滚。
- **可访问性与键盘**：种类与编号写成可见文字。块用 `div`；如果需要地标，可以改为 `section` 并 `aria-labelledby` 指向 `.hs-block__head`。
- **动效级别**：无。
- **组合建议**：编号按种类分别计（定义 1、定义 2；定理 1……），手写或由构建脚本生成；正文里用 `<a href="#def-softmax">定义 1</a>` 交叉引用。

### 研究问题（question）与问题集（`.hs-rq-list`）

- **用途**：开篇用一句话提出要回答的问题；多个子问题用 Q1、Q2 编号。
- **何时用（何时不用）**：研究构想、论文笔记的开头。一页只有一个主问题块。

```html
<div class="hs-block" data-kind="question" id="rq">
  <p class="hs-block__head"><span class="hs-block__kind">研究问题</span></p>
  <p class="hs-block__body">只调整一个温度参数，能否在不改变准确率的前提下修正过度自信？</p>
</div>

<ol class="hs-rq-list">
  <li id="rq1">温度缩放能否找回已知的真实温度？</li>
  <li id="rq2">分布偏移时，拟合的温度是否仍然有效？</li>
</ol>
```

- **类名与属性**：`question`：无底色，上下细线，内边距只在上下；`.hs-block__body` 为衬线 `--text-xl`。`ol.hs-rq-list`：CSS 计数，每项前显示“Q1”“Q2”（强调色，3rem 列）。
- **组合建议**：问题块 → 动机 → 假设；每个 Qn 在后文的结果节里被回答，并链接回 `#rq1`。

### 动机（motivation）

- **用途**：说明问题为什么重要、现有做法缺什么。
- **何时用（何时不用）**：需要把动机与主张分开时。一般情况写成导语段即可。

```html
<div class="hs-block" data-kind="motivation">
  <p class="hs-block__head"><span class="hs-block__kind">动机</span></p>
  <div class="hs-block__body"><p>现有方法需要重新训练；能否只在事后修正？</p></div>
</div>
```

- **类名与属性**：`motivation`：无内边距、无底色，标签用弱文字色。视觉上接近正文，只靠标签区分。

### 假设（hypothesis）

- **用途**：尚未检验的猜想及其可证伪的预测。虚线框本身就表示“未检验”。
- **何时用（何时不用）**：研究构想中的 H1、H2。已经被数据支持的结论不要继续用假设块。

```html
<div class="hs-block" data-kind="hypothesis" id="h1">
  <p class="hs-block__head"><span class="hs-block__kind">假设 H1</span> <span class="hs-block__name">过度自信来自尺度</span></p>
  <dl class="hs-slots">
    <div><dt>预测</dt><dd>拟合的温度大于 1，且准确率不变。</dd></div>
    <div><dt>放弃条件</dt><dd>若拟合温度小于 1，或准确率改变，则放弃 H1。</dd></div>
    <div><dt>检验</dt><dd>见 <a href="#setup">实验设置</a>。</dd></div>
  </dl>
</div>
```

- **类名与属性**：`hypothesis`：`--hs-b` 为警示色，1.5px 虚线边框（`--color-warning-line`）。字段用 `.hs-slots`。
- **组合建议**：每个假设写“预测”与“放弃条件”，紧跟在假设旁边，不放到附录。

### 关键洞见（insight）

- **用途**：全文最值得记住的一句观察或结果。
- **何时用（何时不用）**：每页最多一两个。洞见要有证据链接；没有证据的猜测用假设或 `.hs-claim[data-claim="speculation"]`。

```html
<div class="hs-block" data-kind="insight">
  <p class="hs-block__head"><span class="hs-block__kind">结果</span></p>
  <div class="hs-block__body"><p>温度只改变分布的形状，不改变排序（见 <a href="#prop-order">性质 1</a>）。</p></div>
</div>
```

- **类名与属性**：`insight`：`--hs-b` 为玫瑰色，左侧 4px 竖条，浅玫瑰底；正文 `--text-lg` 强文字色。

### 方法（method）

- **用途**：方法或流程的形式说明。
- **何时用（何时不用）**：方法本身会被引用或比较时。实现细节放进代码块或算法块。

```html
<div class="hs-block" data-kind="method" id="method-ts">
  <p class="hs-block__head"><span class="hs-block__kind">方法</span> <span class="hs-block__name">温度缩放</span></p>
  <div class="hs-block__body"><p>在独立的校准集上最小化负对数似然……</p></div>
</div>
```

- **类名与属性**：`method`：白色底（`--color-surface`），无边框。

### 定义（definition）与假定（assumption）

- **用途**：定义术语与记号；列出推导所依赖的假定（A1、A2）。
- **何时用（何时不用）**：术语首次出现的地方。假定要编号，推导与局限节引用编号。

```html
<div class="hs-block" data-kind="assumption" id="a1">
  <p class="hs-block__head"><span class="hs-block__kind">假定 A1</span> <span class="hs-block__name">同分布</span></p>
  <div class="hs-block__body"><p>校准集与测试集来自同一分布。</p></div>
</div>
```

- **类名与属性**：二者都是白底 + `--color-line-subtle` 细框；`assumption` 的标签用信息色。定义块的 `.hs-block__body` 会被 `data-hs-def` 预览取用（见 [editorial.md](editorial.md) 的术语回看）。
- **组合建议**：定义块 + 记号表 + `data-hs-def` 回看 = Definition on demand。

### 定理、引理、推论、命题（theorem / lemma / corollary / proposition）

- **用途**：形式化的陈述。
- **何时用（何时不用）**：有证明或出处的陈述。启发式的经验观察用洞见或推断标签。

```html
<div class="hs-block" data-kind="proposition" id="prop-order">
  <p class="hs-block__head"><span class="hs-block__kind">性质 1</span> <span class="hs-block__name">温度不改变排序</span></p>
  <div class="hs-block__body"><p>对任意 T &gt; 0，若 z<sub>a</sub> &gt; z<sub>b</sub>，则 p<sub>a</sub>(T) &gt; p<sub>b</sub>(T)。</p></div>
</div>
```

- **类名与属性**：四者都是白底，左侧 4px 竖条（`--hs-b`）；`lemma` 与 `corollary` 的竖条用 `--color-accent-strong`。英文内容（`lang="en"`）的正文自动斜体，中文不斜体。
- **组合建议**：紧跟一个 `proof` 块；在正文里用“由性质 1”链接回来。

### 证明（proof）

- **用途**：陈述的证明。
- **何时用（何时不用）**：放在陈述之后。很长的证明可以放进 `details`（打印时自动展开），但结论本身不能只在折叠里。

```html
<div class="hs-block" data-kind="proof">
  <p class="hs-block__head"><span class="hs-block__kind">证明</span></p>
  <p>两个概率的比是 exp((z<sub>a</sub> − z<sub>b</sub>)/T)，分子为正、T 为正，所以比值大于 1。</p>
</div>
```

- **类名与属性**：`proof`：无底色、无圆角，左侧 1px 细线，左内边距 `--space-5`；标签在中文里半粗、英文里斜体；**最后一个子元素**末尾由 CSS 加“∎”（右浮动）。

### 例题（example）与反例（counterexample）

- **用途**：把抽象陈述具体化；用反例划出陈述的边界。
- **何时用（何时不用）**：课程笔记的例题配后续练习（见 [patterns.md](../patterns.md) 的 Worked example → exercise）。

```html
<div class="hs-block" data-kind="example" id="ex-1">
  <p class="hs-block__head"><span class="hs-block__kind">例 1</span> <span class="hs-block__name">两个候选</span></p>
  <div class="hs-block__body"><p>设 z = (1, 0)（示例值）……</p></div>
</div>
<div class="hs-block" data-kind="counterexample">
  <p class="hs-block__head"><span class="hs-block__kind">反例</span></p>
  <div class="hs-block__body"><p>当……时，结论不成立。</p></div>
</div>
```

- **类名与属性**：`example`：成功色标签 + `--color-success-surface` 底；`counterexample`：危险色标签 + `--color-danger-surface` 底。

### 局限（limitation）与失效情形（failure）

- **用途**：写明结论何时不该被相信：成立条件、未测范围、失败的具体情形。
- **何时用（何时不用）**：限定条件就地写在主张旁边；“局限”一节只做汇总。失效情形用 `.hs-slots` 写清条件、现象与证据。

```html
<div class="hs-block" data-kind="failure" id="fail-shift">
  <p class="hs-block__head"><span class="hs-block__kind">失效情形</span> <span class="hs-block__name">分布偏移</span></p>
  <div class="hs-block__body">
    <dl class="hs-slots">
      <div><dt>条件</dt><dd>测试数据与校准集不再同分布。</dd></div>
      <div><dt>现象</dt><dd>拟合的温度不再合适。</dd></div>
      <div><dt>证据</dt><dd>引用来源与定位。<span class="hs-claim" data-claim="cited">引述</span></dd></div>
    </dl>
  </div>
</div>
```

- **类名与属性**：`limitation`：警示色标签 + `--color-warning-surface` 底；`failure`：危险色标签 + `--color-danger-surface` 底。

### 案例（case）与两栏案例 `.hs-case`

- **用途**：`data-kind="case"` 是一段案例说明；`.hs-case` 是带元信息侧栏的案例研究版式（项目、时间、角色 | 正文）。
- **何时用（何时不用）**：复盘、作品集、领域应用的具体实例。

```html
<article class="hs-case" aria-labelledby="case-1-title">
  <div class="hs-case__meta">
    <p><strong id="case-1-title">案例名称</strong>一句话背景</p>
    <p>时间：2026 年（示例）</p>
    <p>角色：设计与实现</p>
  </div>
  <div class="hs-flow">
    <p>发生了什么、怎样决定、结果如何……</p>
  </div>
</article>
```

- **类名与属性**：`data-kind="case"`：白底细框。`.hs-case`：白底、`--radius-xl`、内边距 `--space-6`；≥1024px 时两列（`minmax(12rem, 0.4fr)` 元信息 + 正文）；`.hs-case__meta` 小字弱色，其中 `strong` 换行显示为 `--text-base` 强文字色。正文用 `.hs-flow` 获得段间距。

### 推理块的共同规则

- **状态**：都没有交互状态。
- **响应式**：块内文字随容器折行；表格与公式在自身容器里横滚。
- **可访问性与键盘**：种类靠可见文字表达，颜色只是辅助；不要在块里嵌套块超过一层。
- **动效级别**：无。不要给推理块加入场动画。
- **打印**：`.hs-block` 印成带细框的纸面并避免跨页断开。

## 字段槽 `.hs-slots`

- **用途**：在一个块里列出带标签的字段：假设的“预测 / 放弃条件”，失效的“条件 / 现象 / 证据”，主张卡片的“依据 / 限定”。
- **何时用（何时不用）**：3–6 个固定字段。字段很多、需要比较时用表或 `.hs-setup`。

```html
<dl class="hs-slots">
  <div><dt>预测</dt><dd>……</dd></div>
  <div><dt>放弃条件</dt><dd>……</dd></div>
</dl>
```

- **类名与属性**：`dl.hs-slots` > `div` > `dt`（弱色小字）+ `dd`。≥768px 时每个字段为“7.5rem 标签 | 内容”两列。
- **状态 / 动效**：无。
- **响应式**：767.98px 以下标签在上。
- **可访问性与键盘**：用 `dl`；每个 `div` 包一对 `dt` / `dd`。
- **组合建议**：`.hs-block` 与 `.hs-claim-card`（见 [patterns.md](../patterns.md)）内部。

## 公式、编号与记号表

> 源文件（`*.src.html`）用 `data-tex` 写公式，`scripts/build.mjs` 在构建期生成 MathML Core 并在 `<annotation>` 里保留 TeX。MathML Core 只认 `mathvariant="normal"`，所以 `\mathbf`、`\mathbb`、`\mathcal`、`\mathfrak`、`\boldsymbol` 等由构建换成 Unicode 数学字母（𝐱、ℝ、ℒ、𝔤、𝜽），在 Chromium 里也显示正确。编号公式把 `data-tex` 和 `data-display="true"` 写在 `.hs-equation__body` 上。

- **用途**：可编号、可锚定、可交叉引用的展示公式；集中定义符号的记号表。
- **何时用（何时不用）**：被引用的公式才编号。行内公式用 `<math>`（不带 `display="block"`）。

```html
<div class="hs-equation" id="eq-softmax">
  <math display="block"><msub><mi>p</mi><mi>i</mi></msub><mo>=</mo><mfrac><mrow><mi>exp</mi><mo>(</mo><msub><mi>z</mi><mi>i</mi></msub><mo>/</mo><mi>T</mi><mo>)</mo></mrow><mrow><msub><mo>∑</mo><mi>j</mi></msub><mi>exp</mi><mo>(</mo><msub><mi>z</mi><mi>j</mi></msub><mo>/</mo><mi>T</mi><mo>)</mo></mrow></mfrac></math>
  <span class="hs-equation__num">(1)</span>
  <p class="hs-equation__note">T = 1 时就是普通的 softmax。</p>
</div>
<p>由 <a href="#eq-softmax">式 (1)</a> 可知……</p>

<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="notation-cap">
  <table class="hs-table hs-notation">
    <caption id="notation-cap">记号</caption>
    <thead><tr><th scope="col">符号</th><th scope="col">含义</th><th scope="col">类型与范围</th><th scope="col">首次定义</th></tr></thead>
    <tbody>
      <tr><td><math><mi>T</mi></math></td><td>温度</td><td>实数，T &gt; 0</td><td><a href="#eq-softmax">式 (1)</a></td></tr>
      <tr><td><math><msub><mi>z</mi><mi>i</mi></msub></math></td><td>第 i 个 logit</td><td>实数</td><td><a href="#def-softmax">定义 1</a></td></tr>
    </tbody>
  </table>
</div>
```

- **类名与属性**：
  - `.hs-equation`：grid（公式 | 编号），`math` 或 `.hs-equation__body`（预渲染的 SVG / HTML 公式）在自身容器内横向滚动；`.hs-equation__num` 弱色等宽数字；`.hs-equation__note` 跨两列的小字说明。`:target` 时整块浅强调色底。
  - `table.hs-notation`（与 `.hs-table` 同用）：第一列 `td` 不换行、数学字体、强文字色。符号列要用 `td`（样式只作用于 `td:first-child`）。
- **状态**：`:target` 高亮被链接到的公式。
- **响应式**：长公式不缩小字号，而是在 `.hs-equation` 内横滚；base 层的 `math[display="block"]` 同样可横滚。
- **可访问性与键盘**：MathML 由浏览器朗读；编号是可见文字，引用链接写“式 (1)”。记号表放在 `.hs-table-wrap[role="region"][tabindex="0"]` 里以便键盘横滚。
- **动效级别**：无。
- **组合建议**：记号表放在第一次大量使用符号之前，或放在边注 / 附录并从正文链接；跨章节的课程共用一张记号表。

## 推导

- **用途**：逐行展开的推导，每行写明依据。
- **何时用（何时不用）**：读者需要核对每一步时。只给结论时用一行公式加文字。

```html
<ol class="hs-derivation" id="deriv-entropy" aria-label="推导：熵对温度的导数">
  <li>
    <div class="hs-derivation__expr"><math display="block"><mi>H</mi><mo>=</mo><mi>log</mi><mi>Z</mi><mo>−</mo><mi>β</mi><mi>𝔼</mi><mo>[</mo><mi>z</mi><mo>]</mo></math></div>
    <p class="hs-derivation__why">把 log p<sub>i</sub> = βz<sub>i</sub> − log Z 代入 <a href="#eq-entropy">式 (3)</a></p>
  </li>
  <li>
    <div class="hs-derivation__expr"><math display="block"><mfrac><mrow><mi>d</mi><mi>H</mi></mrow><mrow><mi>d</mi><mi>T</mi></mrow></mfrac><mo>≥</mo><mn>0</mn></math></div>
    <p class="hs-derivation__why">由<strong>第 1 行</strong>与链式法则</p>
  </li>
</ol>
```

- **类名与属性**：`ol.hs-derivation`（CSS 计数，行号弱色）> `li`（行间细线）> `.hs-derivation__expr`（可横滚）+ `.hs-derivation__why`（弱色小字；其中 `strong` 用强调色，用来指向前面的行）。
- **状态**：无。
- **响应式**：≥1024px 为“行号 | 表达式 | 理由”三列；以下理由在表达式下方。
- **可访问性与键盘**：有序列表本身表达步骤顺序；用 `aria-label` 说明这段推导推出了什么。
- **动效级别**：无。逐步揭示推导时，用读者控制的 `details` 或 motion 系统的回放控制器，不要自动播放。
- **组合建议**：推导结束后紧跟一个“数值核对”提示框（`data-kind="success"` 的 `.hs-callout` + `.hs-claim[data-claim="measured"]`）。放进 wide 通道时加 `.hs-lane-wide`。

## 算法（伪代码）

- **用途**：带编号行、输入输出说明的伪代码。
- **何时用（何时不用）**：读者需要理解控制流时。可运行的实现用代码块。

```html
<figure class="hs-algorithm" id="alg-ts">
  <figcaption><span class="hs-label">算法 1</span>温度缩放</figcaption>
  <div class="hs-algorithm__io">
    <p><b>输入</b> 校准集的 logits 与标签</p>
    <p><b>输出</b> 温度 T̂</p>
  </div>
  <ol>
    <li><span class="kw">for</span> T in 候选网格 <span class="kw">do</span></li>
    <li data-indent="1">计算 NLL(T) <span class="cm">// 式 (4)</span></li>
    <li><span class="kw">end for</span></li>
    <li><span class="kw">return</span> 使 NLL 最小的 T</li>
  </ol>
</figure>
```

- **类名与属性**：`figure.hs-algorithm`（上下 1.5px 强文字色粗线）> `figcaption`（下方细线）+ `.hs-algorithm__io`（`b` 为强文字）+ `ol`（等宽字体，CSS 行号用弱文字色：正文会引用“第 7–9 行”，它是必读文字）。行内关键字 `.kw`（代码关键字色）、注释 `.cm`（斜体弱色）；缩进用 `li[data-indent="1|2|3"]`（每级 1.5em）。
- **状态**：无。
- **响应式**：`ol` 横向可滚（溢出时核心脚本自动设为键盘可达区域），行内 `white-space: pre`，所以 `li` 里不要写多余的换行与缩进；打印时自动折行且保留行号。
- **可访问性与键盘**：每行是一个列表项；关键字也是文字，颜色只是辅助；行号固定在左侧栏内，不会随 `data-indent` 偏移。
- **动效级别**：无。
- **组合建议**：算法 → 复杂度说明（段落）→ 对应的代码块（[technical.md](technical.md)），在代码块里用 `data-mark` 标出与算法行对应的行。

## 实验设置卡

- **用途**：把实验条件集中成一张卡：任务与数据、指标与方向、基线、预算、随机性、环境、统计方法。原文没有报告的字段要明确写“缺失”。
- **何时用（何时不用）**：任何报告数字的实验、模拟或基准。条件只有一两项时写成一句话。

```html
<dl class="hs-setup" id="setup" aria-label="实验设置">
  <div><dt>任务与数据</dt><dd>5 分类；合成数据（示例）</dd></div>
  <div><dt>指标与方向</dt><dd>NLL ↓、ECE ↓（15 个等宽桶）、准确率 ↑</dd></div>
  <div><dt>基线</dt><dd>未校准（T = 1）</dd></div>
  <div><dt>预算</dt><dd data-missing>原文未报告调参次数</dd></div>
  <div><dt>随机性</dt><dd>单个种子；未报告跨种子方差</dd></div>
  <div><dt>环境</dt><dd>Python 3 标准库</dd></div>
  <div data-wide><dt>代码</dt><dd><a href="compute.py">compute.py</a> 第 3 部分</dd></div>
</dl>
```

- **类名与属性**：`dl.hs-setup`（白底、细框、`--radius-lg`）> `div` > `dt`（弱色小字）+ `dd`。`dd[data-missing]` 用警示色，并由 CSS 加前缀“缺失：”。≥768px 为两列；`div[data-wide]` 跨两列。
- **状态**：无。
- **响应式**：767.98px 以下单列。
- **可访问性与键盘**：`aria-label` 或在前面放一个标题说明这是哪个实验的设置。
- **动效级别**：无。
- **组合建议**：Setup → result → ablation：设置卡、结果表、消融表共用同一组条件与 id（见 [patterns.md](../patterns.md)）。

## 结果表、消融表、差值与区间

- **用途**：报告点估计、区间与 n，标出最优与基线；消融表显示改动了哪个组件、相对完整模型差多少。
- **何时用（何时不用）**：任何带数字的比较。需要读者排序或筛选时，再在外层加 `data-hs="table"`（见 [data.md](data.md)）。

```html
<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="tab-res-cap">
  <table class="hs-table hs-results" id="tab-results">
    <caption id="tab-res-cap"><span class="hs-label">表 1</span>测试集结果（n = 2000，示例值；括号内为 95% 区间；▲ 表示该列最优）</caption>
    <thead><tr><th scope="col">方法</th><th scope="col" class="hs-num">ECE ↓</th><th scope="col" class="hs-num">准确率 ↑</th><th scope="col" class="hs-num">相对基线</th></tr></thead>
    <tbody>
      <tr data-base><th scope="row">未校准</th><td class="hs-num">0.120 <span class="hs-ci">(0.11–0.13)</span></td><td class="hs-num">0.81</td><td class="hs-num"><span class="hs-delta" data-sign="0">0.000</span></td></tr>
      <tr><th scope="row">温度缩放</th><td class="hs-num" data-best>0.031 <span class="hs-ci">(0.02–0.04)</span></td><td class="hs-num">0.81</td><td class="hs-num"><span class="hs-delta" data-sign="-">−0.089</span></td></tr>
    </tbody>
  </table>
</div>

<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="tab-abl-cap">
  <table class="hs-table hs-ablation">
    <caption id="tab-abl-cap"><span class="hs-label">表 2</span>消融（示例值）</caption>
    <thead><tr><th scope="col">配置</th><th scope="col">校准集</th><th scope="col">搜索区间</th><th scope="col" class="hs-num">ECE</th></tr></thead>
    <tbody>
      <tr><th scope="row">完整</th><td>独立</td><td>[0.05, 10]</td><td class="hs-num">0.031</td></tr>
      <tr><th scope="row">复用训练集</th><td data-changed>训练集</td><td>[0.05, 10]</td><td class="hs-num">0.094</td></tr>
    </tbody>
  </table>
</div>
```

- **类名与属性**：
  - `table.hs-results`：`td[data-best]` 加粗并在后面加强调色“ ▲”；`tr[data-base]` 整行浅强调色底（基线）；`tr[data-group-start]` 上方 1.5px 分组线；`.hs-ci` 弱色小号区间。
  - `table.hs-ablation`：`td[data-changed]` 浅警示色底、强文字（被替换或去掉的组件）。
  - `.hs-delta[data-sign="+|-|0"]`：成功色 / 危险色 / 弱色；`+` 由 CSS 自动加在前面，负号要写进文字（用 U+2212 “−”）。颜色只表示方向，不表示好坏：误差下降是好事时，在列名里写清方向（“↓ 越低越好”）。
  - 数值列加 `.hs-num`（右对齐、等宽数字）。
- **状态**：无（排序与选中行见 [data.md](data.md)）。
- **响应式**：外层 `.hs-table-wrap` 横滚；可用 `style="--hs-table-min: 36rem"` 设定最小宽度。
- **可访问性与键盘**：`▲` 由 CSS 生成，读屏不一定读出，所以在 `caption` 里写明“▲ 表示该列最优”。区间类型（SD、SE、95% CI）与 n 写在 `caption` 或列名里。
- **动效级别**：无。
- **组合建议**：完整模型固定在消融表首行；差值列相对完整模型；在结果旁写 `.hs-claim[data-claim="measured"]` 并链接到设置卡。

## 对照（`.hs-versus`）

- **用途**：两种方法、两个版本在同一组维度上的逐行对照，单元格可以是一两句话。
- **何时用（何时不用）**：维度是文字描述时。纯数值或多于两列的比较用 `.hs-table` 或 `.hs-matrix`（见 [data.md](data.md)）。

```html
<div class="hs-versus" role="table" aria-label="方法 A 与方法 B 的对照">
  <div class="hs-versus__row" role="row"><span role="columnheader">维度</span><span class="hs-versus__head" role="columnheader">方法 A</span><span class="hs-versus__head" role="columnheader">方法 B</span></div>
  <div class="hs-versus__row" role="row"><span role="rowheader">需要的数据</span><span role="cell">A：独立的校准集</span><span role="cell">B：同一校准集</span></div>
  <div class="hs-versus__row" role="row"><span role="rowheader">是否改变排序</span><span role="cell">A：不改变</span><span role="cell">B：可能改变</span></div>
</div>
```

- **类名与属性**：`.hs-versus`（上方 1.5px 强文字色线）> `.hs-versus__row`（下方细线）；每行第一个单元格是维度标签（弱色小字）；`.hs-versus__head` 是列名（半粗强文字）。≥768px 为“9rem | 1fr | 1fr”三列。
- **状态**：无。
- **响应式**：767.98px 以下三格纵向堆叠，列名不会在每行重复，所以单元格开头要写出所属方法（如上例的“A：”）。
- **可访问性与键盘**：`div` 没有表格语义，用 `role="table|row|columnheader|rowheader|cell"` 补上。
- **动效级别**：无。
- **组合建议**：Source pair、论文笔记里“原文做法 / 笔记者建议”的对照。

## 研究语境中的引用

- **用途**：在研究内容里，引用要带定位，并区分“论文声称”与“本文核实”。
- **何时用（何时不用）**：每个依赖他人结果的主张。
- **写法**：沿用 [editorial.md](editorial.md) 的 `.hs-cite` 与 `.hs-bibliography`；定位写在方括号里。

```html
<p>作者报告温度缩放在多个数据集上有效<a class="hs-cite" href="#ref-1">1，表 1</a>。<span class="hs-claim" data-claim="cited">引述</span></p>
<p>本页的模拟复现了同一趋势（见 <a href="#tab-results">表 1</a>）。<span class="hs-claim" data-claim="measured">实测</span></p>
```

- **类名与属性 / 状态 / 键盘 / 动效**：同 editorial 族的引用（点击预览，L2）。
- **组合建议**：Paper Notes 把“论文说”与“我认为”在视觉上分开：评论进 `.hs-sidenote` 或单独的 `.hs-block`（如 `data-kind="insight"` 并写明“笔记者”）。

## 多面板科学图

- **用途**：同一张图里的 (a)(b)(c) 面板，共享尺度与图例。
- **写法**：结构与类名见 [editorial.md](editorial.md) 的“多面板图”（`.hs-panels` > `.hs-panel` > 图 + `.hs-panel__tag`）。研究图的额外要求：面板标签写在 `.hs-panel__tag` 里，总图注逐一说明每个面板比较什么；同一量在各面板使用相同的坐标范围；原图注明“图源”，重绘注明“据……重绘”。
- **组合建议**：需要放大时外层加 `data-hs="lightbox"`，面板图包在 `button.hs-thumb` 里（见 [media.md](media.md)）；SVG 文字使用 `.ch-*` 类，由核心脚本保持字号。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 自动编号（定义 n、式 (n)、算法 n） | 未实现 | 构建脚本生成编号与交叉引用文字 |
| 运行时 LaTeX 渲染 | 未实现，不引入网络库 | 源文件写 `data-tex` 由 `scripts/build.mjs` 在构建期转为 MathML Core，或手写 MathML |
| 记号悬停回看（点符号看定义） | 未实现 | 符号旁写 `<a class="hs-term" href="#def-x" data-hs-def="#def-x">`，或链接到记号表行 |
| 证明逐步展开 / 全部展开 | 无专属组件 | 每一步一个 `details`（打印时自动展开）；或 motion 系统的回放控制器 |
| 假设的反事实控件（改一个假设，预测同步变化） | 无专属组件 | `HS.explorable`（见 [data.md](data.md)）：输入是假设参数，输出写进 `.hs-slots` 的 `data-hs-out` |
| 不确定性的专门编码（分位点图、HOPs） | 未实现 | 静态分位点图用 SVG + `.ch-dot` 手绘；抽样动画用回放控制器，并提供静态替代 |
| 可复现性面板 | 无专属类 | `dl.hs-setup` 写仓库、提交、环境、命令、种子；命令用 `.hs-terminal` |

## 实现现状与注意事项

- 本文件里的单列 grid（`.hs-block`、`.hs-slots` 及其字段、`.hs-setup` 的字段、`.hs-derivation`、`.hs-rq-list`、`.hs-algorithm__io`、`.hs-versus__row`、`.hs-case`）都显式写 `grid-template-columns: minmax(0, 1fr)`，避免隐式 `auto` 轨道被内部宽表或代码块撑宽；宽内容只在自己的 `.hs-table-wrap`、`pre` 或公式里横滚。
- 其他族的单列 grid 也显式写轨道：editorial 的 `.hs-figure` 与 `.hs-panel`、data 的 `.hs-chart` 与 `.hs-kpi`、patterns 的 `.hs-predict`、`.hs-claim-card` 与 `.hs-explorable`、technical 的 `.hs-debug`。所以图里的 `details.hs-chart__data` 展开后，宽数据表只在自己的 `.hs-table-wrap` 里横滚，不会把整张图撑宽，页面不需要补规则。
- 带底色的块（定义、假定、定理类、方法、例题、反例、局限、失败、案例、洞见）把自己的底色写进 `--hs-surface`，块里表格的吸顶表头与冻结列用它作底色，不会露出画布色（`hypothesis` 为虚线透明框，不覆写 `--hs-surface`）。
- 块标题的读取：`hs-navigation.js`（命令菜单）与 `hs-reading.js`（定义预览）按读者看到的文字取标题，flex 子项之间补空格、保留 CSS 生成的括号；两个 `span` 之间没有空格也读作“定义 1（带温度的 softmax）”。纯文本的使用者仍然拿到 `textContent`，所以写法上继续留空格。
- `td[data-best]` 的 ▲ 与 `.hs-block__name` 的括号都是 CSS 生成内容，复制文字时不会带上。
- `.hs-algorithm ol` 是 `white-space: pre` 的等宽伪代码，行号通过绝对定位固定在左侧栏内，因此 `li[data-indent]` 与子元素 `[data-indent]` 都只缩进语句而不移动行号。若行内改用 MathML 并把 `.cm` 排成右侧一栏，可在页面 `@layer page` 中改为 `white-space: normal` 并将缩进写在语句子元素上。
- SVG 研究图的文字靠 `HtmlStyle.fitText` 保持设计字号，所以在 viewBox 单位里，文字会按“viewBox 宽 ÷ 渲染宽”放大（上限 2.6 倍；例如 640 宽的 viewBox 在 390px 视口里约放大 1.8 倍）。由构建脚本生成的图，标签相对锚点的偏移写成 `dx` / `dy` 的 em，边距按最窄的渲染宽度留，避免刻度和图例在窄屏伸出 SVG 边界。
