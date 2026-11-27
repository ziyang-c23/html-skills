# Pattern 索引

## 什么时候读这份文件

内容里出现了一种反复出现的阅读或操作关系——“这句主张的证据在哪”“先猜再看答案”“同一模型的三处读数要同步”“动画在打印时怎么办”——而单个组件表达不了时读。Pattern 是几个组件按固定关系的组合，服务一个读者任务；它不是页面模板，一页可以用多个，也可以一个都不用。

本文件分三类，每条都标明实现状态：

- **A. Pattern 类**：`assets/css/patterns/patterns.css`（`@layer patterns`）里有专属类，部分有脚本（`hs-reading.js`、`hs-data.js`）。
- **B. 组件配方**：没有专属类，用现有组件与布局按文中写法组合。
- **C. 研究中提出、尚未实现**：只记录现状与最接近的组合。

组件类名的完整说明见 [组件索引](components/index.md)，页面构图见 [场景索引](layouts.md)，键盘与焦点规则见 [交互系统](interaction.md)。新 Pattern 的晋升条件见 [evolution.md](design/evolution.md) §2。

## 速查

| Pattern | 读者任务 | 类型 | 核心类 / hook | 示例 |
|---|---|---|---|---|
| Argument spine 论证主线 | 核验、扫读 | A | `ol.hs-spine` | flagship、paper-notes、essay |
| Claim–evidence card 主张卡 | 核验 | A | `.hs-claim-card` + `.hs-slots` + `.hs-evidence-links` | essay |
| Evidence trace 证据追踪 | 核验 | A（脚本） | `[data-hs-trace]` → `[data-hs-traced]` | 无 |
| Source pair 原文与解读 | 核验、学习 | A | `.hs-source-pair` | paper-notes |
| Predict then reveal 先预测后揭示 | 学习 | A（脚本） | `.hs-predict[data-hs="predict"]` | paper-notes |
| Worked example → exercise 例题与变式 | 学习与保持 | A | `.hs-block[data-kind="example"]` → `.hs-exercise` + `details.hs-solution` | paper-notes |
| Decision record 决策记录 | 判断并行动 | A | `.hs-adr` | review |
| Layered reading 分层阅读 | 扫读 ↔ 深读 | A（脚本） | `[data-hs="depth"]` + `[data-layer]` | essay |
| Storyboard fallback 静态分镜 | 全部动态内容的静态等价 | A | `ol.hs-storyboard` | motion-lab、review |
| Explorable 可探索模型 | 探索、核验 | A（脚本） | `.hs-explorable` + `HS.explorable` + `.hs-var` | flagship、tutorial、review |
| Definition on demand 定义回看 | 跟随论证、学习 | B | `.hs-block[data-kind="definition"]` + `.hs-term[data-hs-def]` + `.hs-notation` | 部分：flagship、paper-notes |
| Setup → result → ablation | 核验、比较 | B | `dl.hs-setup` + `table.hs-results` + `table.hs-ablation` | paper-notes、flagship |
| Answer-first briefing 结论先行 | 判断并行动 | B | `.hs-briefing`（L7）+ `.hs-kpis` + `.hs-insight` | review |
| Scrollytelling 滚动叙事 | 被引导理解 | B | `.hs-scrolly[data-hs="scrolly"]`（L3）+ `hs:step` + 分镜 | flagship |
| Martini glass 马提尼杯 | 被说服 → 探索 | B | 作者叙事 → `.hs-explorable` → 方法节 | flagship（整页） |
| Replay 步进回放 | 理解过程 | B | `data-hs="playback"` + 分镜 | motion-lab、review |
| Procedure loop 做—看—确认 | 复现过程 | B | `ol.hs-steps` + `.hs-code` + `.hs-terminal` + `.hs-checkpoint` | tutorial |
| Prose–figure link 图文互指 | 比较、定位 | B | `.hs-key[data-hs-target]` + `data-hs="keys"`；`.hs-hotspots` + 列表 | essay、interaction-lab |

---

## A. Pattern 类

### Argument spine 论证主线

- **读者任务**：第一遍扫读就看到“问题 → 机制 → 证据 → 边界”整条链，每一环都能跳到正文。
- **骨架**：

```html
<section class="hs-summary" aria-labelledby="spine-t">
  <h2 id="spine-t" data-unnumbered data-hs-no-anchor>论证主线</h2>
  <ol class="hs-spine">
    <li><span class="hs-spine__role">问题</span><span class="hs-spine__text">……<a href="#why">§1</a></span></li>
    <li data-role="mechanism"><span class="hs-spine__role">机制</span><span class="hs-spine__text">……<a href="#bias">§4</a></span></li>
    <li data-role="evidence"><span class="hs-spine__role">证据</span><span class="hs-spine__text">……<span class="hs-claim" data-claim="measured">实测</span> <a href="#toy">§6</a></span></li>
    <li data-role="limits"><span class="hs-spine__role">边界</span><span class="hs-spine__text">……<a href="#limits">§8</a></span></li>
  </ol>
</section>
```

- **实现**：每行“`--hs-spine-w`（默认 6.5rem）角色列 | 文字”，角色前由 CSS 计数编号；`li[data-role="limits"]` 的角色用警示色（其他 `data-role` 值只作语义标记）；479.98px 以下角色与文字上下排列。纯 CSS。
- **示例**：flagship（`examples/flagship/index.html#summary-title`）、paper-notes（`examples/paper-notes/index.html#spine-title`）（每环带主张强度标签）、essay（`examples/essay/index.html#note-example`）（链放进 `.hs-annotated`，旁边一条 `.hs-margin`）。
- **不要用于**：只有一个结论的文章；不是链条的并列要点（用列表）；代替目录（它是论证摘要，不是导航）。

### Claim–evidence card 主张卡

- **读者任务**：一张卡只记一个可被反驳的主张，以及它依赖的机制、证据位置、边界和把握。
- **骨架**：

```html
<article class="hs-claim-card" aria-labelledby="card-1">
  <p class="hs-claim-card__claim" id="card-1">一句能被反驳的主张。</p>
  <dl class="hs-slots">
    <div><dt>机制</dt><dd>……</dd></div>
    <div><dt>证据</dt><dd>原文 §6.1 表 2</dd></div>
    <div><dt>边界</dt><dd>……</dd></div>
    <div><dt>把握</dt><dd><span class="hs-claim" data-claim="cited">引述</span>没有复现。</dd></div>
  </dl>
  <p class="hs-evidence-links"><span class="hs-visually-hidden">证据位置：</span><a href="#tab-2">表 2</a><a href="#walk-evidence">上文“证据”</a></p>
</article>
```

- **实现**：白底细框卡片，主张用衬线 `--text-lg`；`.hs-slots` ≥768px 为“7.5rem 标签 | 内容”；证据链接是 2rem 高的胶囊。打印时卡片不跨页断开。
- **示例**：essay（`examples/essay/index.html#card-1`） 的三张卡，每张外包一层 `.hs-annotated` 以便配边注。
- **不要用于**：把每段正文都做成卡片（卡片网格是反模式）；写不出可反驳句子的“主张”。

### Evidence trace 证据追踪

- **读者任务**：指向或聚焦一句主张时，它引用的图表同时被框出来。
- **骨架**：`<p data-hs-trace="#fig-2, #tab-1">……<a href="#fig-2">图 2</a>……</p>`
- **实现**：`hs-reading.js` 全局委托（不需要 `data-hs`）：`pointerover` 或 `focusin` 时给目标加 `data-hs-traced`（2px 强调色外框，偏移 6px），离开或失焦时移除。
- **示例**：现有页面都没有使用。
- **注意**：高亮外观与焦点环相同（2px 强调色），目标本身可聚焦时会被误读为焦点；目标不在视口内时高亮看不见，所以主张里必须同时有指向目标的链接；键盘触发依赖主张里有可聚焦的元素。
- **不要用于**：目标离主张一屏以上的情况（直接链接更好）。

### Source pair 原文与解读

- **读者任务**：把“论文说”和“我认为”分开放，逐段对照。
- **骨架**：

```html
<div class="hs-source-pair hs-lane-wide">
  <div class="hs-source-pair__original" data-label="论文说（第 1 节，意译）"><p>……</p></div>
  <div class="hs-source-pair__reading"><p>我的理解……</p></div>
</div>
```

- **实现**：1024px 以上两列，以下上下排列；原文侧为井色底衬线字，标签由 `data-label` 经 CSS 生成（复制文字时不带标签）。纯 CSS。
- **示例**：paper-notes（`examples/paper-notes/index.html#why`）（两处，放在 wide 通道）。
- **不要用于**：长段逐字引用（版权与可读性：写短的意译并标“意译”）；解读并不逐段回应原文的情况（写正文即可）。

### Predict then reveal 先预测后揭示

- **读者任务**：先给出自己的预测，再看答案和解释，差异本身就是学习材料。
- **骨架**：

```html
<div class="hs-predict hs-plate hs-plate--outline" data-hs="predict" id="predict"
     data-right="对。……" data-wrong="不对。……">
  <p><strong>先猜一下</strong>……</p>
  <div class="hs-predict__options" role="group" aria-label="选项">
    <button class="hs-chip" type="button" data-option="0.2">0.2</button>
    <button class="hs-chip" type="button" data-option="2" data-correct>2</button>
  </div>
  <p class="hs-predict__verdict"></p>
  <div class="hs-predict__reveal"><p>答案与解释……</p></div>
</div>
```

- **实现**：`hs-reading.js` 的 `predict`：点选项后写 `aria-pressed`，容器 `data-state="revealed"`，结论写进 `.hs-predict__verdict`（`data-correct="true|false"` 着色），`.hs-predict__reveal` 设为可见，播报结论，派发 `hs:predict`（`detail: { value, correct }`）；未选中的选项降到 0.55 透明度。
- **显示规则在共享层**（`patterns.css`）：脚本就绪（`data-hs-ready`）前隐藏选项、直接显示答案；就绪后答案等读者选择（`data-state="revealed"`）才出现；空的 `.hs-predict__verdict` 不占位。**不要**在 `.hs-predict__reveal` 上写 `hidden`：那会让无 JS 读者和打印都看不到答案。
- **打印 / 无 JS**：无 JS 时直接显示答案、隐藏按钮；打印时按钮隐藏、答案一律印出（不论读者是否已选择）。
- **示例**：paper-notes（`examples/paper-notes/index.html#predict`）（偏差修正前的一步预测）。
- **不要用于**：没有唯一可辩护答案的问题；计分测验；答案就是全文主结论的情况（主结论不能藏在交互后面）。

### Worked example → exercise 例题与变式练习

- **读者任务**：看完一道步骤完整的例题，立刻做一道只改一个条件的变式，解答可以展开核对。
- **骨架**：

```html
<div class="hs-block" data-kind="example" id="ex-worked">
  <p class="hs-block__head"><span class="hs-block__kind">例题</span> <span class="hs-block__name">手算两步</span></p>
  <div class="hs-block__body">……</div>
</div>
<div class="hs-exercise" id="exercise">
  <p class="hs-exercise__label">变式练习</p>
  <p>其他条件不变……</p>
  <details class="hs-solution"><summary>查看解答</summary><p>……</p></details>
</div>
```

- **实现**：`.hs-exercise` 为 1.5px 强调色描边框，`.hs-solution` 是原生 `details`。打印时 `details` 全部展开（CSS + `beforeprint`），解答随题目印出。
- **示例**：paper-notes（`examples/paper-notes/index.html#ex-worked`） → 变式练习（`examples/paper-notes/index.html#exercise`）。
- **不要用于**：没有真实练习时凑一个；把读懂正文必需的推导只放在解答里。

### Decision record 决策记录

- **读者任务**：复盘与文档里记下一个决定的背景、备选、决定、后果和状态，包括当时的不确定性。
- **骨架**（决定的标题写在 `.hs-adr` 之外，框内的 `h3` 是字段标签）：

```html
<h3 id="adr-3">决策 3：单一 token 源</h3>
<article class="hs-adr" aria-labelledby="adr-3" data-hs-no-anchor>
  <section><h3 data-unnumbered>状态</h3><p><span class="hs-badge hs-adr__status" data-tone="success">已采纳</span></p></section>
  <section><h3 data-unnumbered>背景</h3><p>……</p></section>
  <section><h3 data-unnumbered>备选</h3><ul><li>……</li></ul></section>
  <section><h3 data-unnumbered>决定</h3><p>……</p></section>
  <section><h3 data-unnumbered>后果</h3><p>……</p></section>
</article>
```

- **实现**：上方 1.5px 强文字色线，字段之间细线；768px 以上为“9rem 标签 | 内容”。纯 CSS（字段标签必须是 `h3`，样式选择器是 `.hs-adr h3`）。在 `data-numbered` 文章里给字段 `h3` 加 `data-unnumbered`；在 `data-hs-anchors` 文章里给 `.hs-adr` 加 `data-hs-no-anchor`，否则字段标题会获得锚点并进入命令菜单。
- **示例**：review（`examples/review/index.html#decisions`） 的“关键决策”一节（每条决策放在手风琴里）。
- **不要用于**：没有备选的事项（那只是记录）；需要并排比较多个方案的数值时（用 `.hs-table` 或 `.hs-matrix`）。

### Layered reading 分层阅读

- **读者任务**：同一篇文章提供略读、通读、细读三层，读者自己决定深度。
- **骨架**：

```html
<article class="hs-article" id="essay">
  <div data-hs="depth" data-target="#essay" role="radiogroup" aria-labelledby="depth-l">
    <span id="depth-l">阅读深度</span>
    <div class="hs-segmented">
      <label><input type="radio" name="depth" value="skim"><span>略读</span></label>
      <label><input type="radio" name="depth" value="read" checked><span>通读</span></label>
      <label><input type="radio" name="depth" value="deep"><span>细读</span></label>
    </div>
  </div>
  <p>不带标记的段落属于略读层，始终显示。</p>
  <p data-layer="read">通读层……</p>
  <p data-layer="deep">细读层……</p>
</article>
```

- **实现**：`hs-reading.js` 的 `depth` 把选中值写到目标的 `data-depth`，存进 `localStorage`（键 `html-style:depth`，同源的所有页面共用），并播报“阅读深度：…”。CSS：`skim` 隐藏 `read` 与 `deep`，`read` 隐藏 `deep`；`[data-layer="deep"]` 有左侧竖线。
- **长页的读法切换**（同一模块，页面不写脚本）：
  - 同一个目标可以有几个开关（例如窄屏放在章首、≥1024px 放在 sticky 目录上方），它们保持一致；只提供其中几档也可以（例如只有 `skim` 与 `deep`）。
  - 切换时，阅读线（`scroll-padding-top` 处）上的那一块留在原位；它被收起时，由它的收起提示或其后第一个可见块代替。
  - 链接、⌘K 结果或地址栏指向被收起层里的元素时，先切到能显示它的最浅一档，再滚动并聚焦。
  - 层上加 `data-fold`，收起时在原处显示一行 `.hs-fold-note`：自动列出层里的块名（推理块、练习、代码、表），或用 `data-fold="自己写的说明"`；按钮“在这里展开”切换深度，内容从提示所在的位置展开，焦点移进去。
  - 收起只是 CSS 隐藏：展开的解答、预测题的结果、仪器的参数都保留。
- **无 JS / 打印**：无 JS 时没有 `data-depth`，三层全部显示。隐藏规则写在 `@media not print` 里，所以打印总是三层全印，与读者在屏幕上选的深度无关（打印仿真验证）。
- **示例**：essay（`examples/essay/index.html#essay`）（三层字数由构建脚本算出并写在控件下方）；建在 html-style 之上的课程技能用两档（先读主线 / 完整笔记）与 `data-fold`。
- **不要用于**：把证据、边界或限定条件放进深层（略读读者会得到更强的结论）；被隐藏后会改变句意的段落。

### Storyboard fallback 静态分镜

- **读者任务**：任何随时间变化的东西（回放、滚动叙事、动画）都有一组可打印、无 JS 也可读的静态关键帧。
- **骨架**：

```html
<ol class="hs-storyboard" aria-label="冒泡排序每一趟结束时">
  <li><div class="hs-storyboard__frame" aria-hidden="true">……静态图……</div><span>初始：6 2 7 4 1 8 3 5</span></li>
  <li><div class="hs-storyboard__frame" aria-hidden="true">……</div><span>第 1 趟后：……</span></li>
</ol>
```

- **实现**：自动列宽网格（每帧至少 12rem），帧号由 CSS 计数；帧是白底细框。纯 CSS；帧的内容通常由构建脚本或页面脚本生成，文字说明写在帧外。
- **示例**：motion-lab（`examples/motion-lab/index.html#bench-sort`） 的冒泡排序回放下方的六帧分镜；review（`examples/review/index.html#chronicle`） 的编年详情里，回放旁也有一组分镜。
- **不要用于**：帧之间没有可比的状态（那就不该用动画）。帧号是序列编号，只用于真实的时间顺序。

### Explorable 可探索模型

- **读者任务**：改变一个输入，图、读数和正文里的数字同步更新；默认状态就是作者的主论证。
- **骨架**：

```html
<figure class="hs-plate hs-plate--lit hs-explorable" id="temp" aria-labelledby="temp-t">
  <div class="hs-plate__head"><p class="hs-plate__title" id="temp-t">……</p><p class="hs-plate__hint">拖动滑块或使用方向键</p></div>
  <div class="hs-explorable__controls">
    <div class="hs-slider">
      <label for="t">温度 T</label>
      <input class="hs-range" id="t" name="t" type="range" min="0.1" max="5" step="0.05" value="1" data-format="0.00">
      <output for="t" data-hs-out="t" data-format="0.00">1.00</output>
    </div>
  </div>
  <p class="hs-explorable__readout"><span>熵 <b data-hs-out="H" data-format="0.000">…</b> nat</span></p>
  <p class="hs-explorable__presets">试试 <button class="hs-chip" type="button" data-hs-preset='{"t":0.2}'>接近贪心 0.2</button></p>
  <figcaption>输入为假设值……</figcaption>
</figure>
<p>此时最大概率是 <span class="hs-var" data-hs-model="temp" data-hs-out="pmax" data-format="pct1">…</span>。</p>
```

（“…”处在真实页面里写默认状态下由脚本算出的值，无 JS 时读者看到的就是它。）

- **实现**：`HS.explorable(el, { compute, render })`（`hs-data.js`，在 `hs:ready` 里调用）读取容器内所有带 `name` 的输入，`compute` 的结果写进 `[data-hs-out]`（容器外用 `data-hs-model="容器 id"`），`render` 画图；`[data-hs-preset]`、`[data-hs-reset]`、`[data-hs-roll]`；`.hs-var[data-hs-scrub]` 让句中数字可拖。布局类在 patterns.css：控件区自动列宽（每列至少 14rem）、读数区等宽数字。
- **打印 / 无 JS / 减少动态**：控件与预设打印时隐藏，发光板印成纸面，留下 HTML 里写好的默认值；无 JS 同样显示默认值；减少动态时读数直接到位（`data-hs-roll` 不滚动）。
- **示例**：flagship（`examples/flagship/index.html#temp`）（封面仪器，正文 `.hs-var` 与 KPI 同源）、tutorial（`examples/tutorial/index.html#result`）（“先看结果”切分器）、review（`examples/review/index.html`）（层叠层筛选与读数）。
- **不要用于**：问题空间只有两三种情况（并排的静态图更清楚）；没有引导的控件堆；主结论只能经交互看到。句中可拖数字必须配一个可见的原生滑杆（2.5.7 替代，见 [交互系统](interaction.md) §6）。

---

## B. 组件配方

以下配方没有专属类；骨架只写关系，类名都是真实的。已在 [场景索引](layouts.md) 给出骨架的，这里只链接过去。

### Definition on demand 定义回看

- **读者任务**：术语第一次出现时就地定义，之后任何地方都能回看定义，不必翻回去。
- **骨架**：

```html
<div class="hs-block" data-kind="definition" id="def-x">
  <p class="hs-block__head"><span class="hs-block__kind">定义 1</span> <span class="hs-block__name">……</span></p>
  <div class="hs-block__body"><p>我们把它叫作 <dfn>……</dfn>……</p></div>
</div>
<p>……后文回看 <a class="hs-term" href="#def-x" data-hs-def="#def-x">术语</a> 的定义。</p>
<!-- 记号集中在 table.hs-table.hs-notation，“首次定义”列链接回 #def-x -->
```

- **实现**：点击 `data-hs-def` 弹出定义预览（`hs-reading.js`：标题取 `.hs-block__head`，内容取 `.hs-block__body`；焦点进入预览，Esc 返回链接）。无 JS 时是普通锚点，跳到定义；打印时就是一个链接。
- **示例**：定义块见 flagship（`examples/flagship/index.html#def-softmax`） 与 paper-notes（`examples/paper-notes/index.html#notation`），记号表见 paper-notes；`data-hs-def` 回看目前没有页面使用。
- **不要用于**：只出现一次的术语；不要做成悬停即显示（共享层有意只响应点击）。

### Setup → result → ablation 设置—结果—消融

- **读者任务**：核对一个数字时，同时看到它的条件、对照和改动了什么。
- **骨架**：

```html
<dl class="hs-setup" id="setup" aria-label="实验设置">
  <div><dt>任务与数据</dt><dd>……</dd></div>
  <div><dt>预算</dt><dd data-missing>原文未报告</dd></div>
</dl>
<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="res-cap">
  <table class="hs-table hs-results"><caption id="res-cap">……（▲ 表示该列最优）</caption>…
    <tr data-base>…</tr><tr>…<td class="hs-num" data-best>…</td><td class="hs-num"><span class="hs-delta" data-sign="-">−…</span></td></tr>…
  </table>
</div>
<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="abl-cap">
  <table class="hs-table hs-ablation"><caption id="abl-cap">……</caption>…<td data-changed>…</td>…</table>
</div>
<p>……<span class="hs-claim" data-claim="measured">实测</span>（条件见 <a href="#setup">设置</a>）</p>
```

- **实现**：纯 CSS。设置卡 ≥768px 两列，缺项自动加前缀“缺失：”；表格在自身容器里横滚；打印时设置卡与表格不跨页断开。三者共用同一组条件与 id，完整模型固定在消融表首行。
- **示例**：paper-notes（`examples/paper-notes/index.html#toy`）（设置卡、结果表、消融表齐全）、flagship（`examples/flagship/index.html#setup-sim`）（设置卡 + 结果表）。
- **不要用于**：只有一个数字的陈述（写进句子并注明条件）。数字必须来自随页面交付并运行过的脚本。

### Answer-first briefing 结论先行简报

- **读者任务**：决策者先拿到结论与确定程度，再按需核对。
- **组合与骨架**：L7 `.hs-briefing` > `.hs-briefing__verdict`（一句衬线结论）+ `.hs-kpis`（值、单位、分母、比较基线）+ `.hs-figure--wide` 关键图 + `.hs-table-wrap` 明细；分节结论用 `.hs-insight`；首屏结论带 `.hs-claim`。骨架见 [场景索引](layouts.md)「数据报告」。
- **实现**：纯 CSS；KPI 767.98px 以下两列。没有动效。
- **示例**：review（`examples/review/index.html#verdict`） 的“结论”一节；flagship（`examples/flagship/index.html#summary-title`） 的 `.hs-summary` + KPI 带是较弱的近似。
- **不要用于**：叙事型文章；KPI 没有分母或基线时不要放大。

### Scrollytelling 滚动叙事

- **读者任务**：被作者一步一步引导，看同一个对象经历几个状态。
- **组合与骨架**：L3 `.hs-scrolly` > `.hs-scrolly__stage`（sticky 舞台，通常是一块发光板）+ `.hs-scrolly__steps` > `.hs-scrolly__step`（每步一个观察，数字写在步骤文字里）。骨架见 [场景索引](layouts.md)「滚动叙事」。
- **实现**：**步骤激活没有共享脚本**：页面用 IntersectionObserver 自己设当前步（flagship 用 `rootMargin: '-45% 0px -45% 0px'` 写 `data-current`），舞台在减少动态时瞬时更新。≥1024px 步骤在左、舞台在右；以下舞台在上、最高 52vh，步骤文字放在半透明画布底卡片上。打印与无 JS 时靠每步自足的文字，或另给一组 `.hs-storyboard`。
- **示例**：flagship（`examples/flagship/index.html#scrolly`）（五步切换温度，舞台与封面同源）。
- **不要用于**：劫持滚动、改变滚动速度或方向；一步里同时改变多个编码；关键信息只出现在过渡中间帧。

### Martini glass 马提尼杯

- **读者任务**：先被说服，再自己探索。
- **骨架**（页面级结构）：

```html
<section class="hs-cover hs-cover--split hs-container">…作者的默认状态（只读或可调的仪器）…</section>
<div class="hs-shell hs-shell--longform">
  <nav class="hs-rail hs-rail--sticky">…</nav>
  <article class="hs-article">…作者路径（可含一段 .hs-scrolly）… …开放的 .hs-explorable… <h2 id="method">方法、数据与复现</h2>…</article>
</div>
```

- **实现**：组合 Explorable 与 Scrollytelling 的行为；打印时留下默认状态与方法节。
- **示例**：flagship（`examples/flagship/index.html`） 整页：封面仪器给出默认状态 → 正文逐节解释 → “方法、数据与复现”。
- **不要用于**：作者路径还没讲清楚就把读者丢进沙盒。

### Replay 步进回放

- **读者任务**：自己控制速度，逐帧看一个过程。
- **骨架**：

```html
<div class="hs-transport" data-hs="playback" data-frames="27" data-fps="2" id="replay">
  <button class="hs-button" type="button" data-hs-play data-label-play="播放" data-label-pause="暂停">播放</button>
  <button class="hs-button hs-button--quiet" type="button" data-hs-step="-1">上一步</button>
  <button class="hs-button hs-button--quiet" type="button" data-hs-step="1">下一步</button>
  <button class="hs-button hs-button--ghost" type="button" data-hs-reset>重置</button>
  <input class="hs-range" type="range" data-hs-scrub aria-label="帧">
  <span class="hs-transport__time" data-hs-frame-label>1 / 27</span>
</div>
<ol class="hs-storyboard">…关键帧…</ol>
<!-- 页面脚本：replay.addEventListener('hs:frame', e => 渲染第 e.detail.index 帧) -->
```

- **实现**：`hs-motion.js` 的 `playback`：从不自动播放；单步、拖动、重置先暂停；离开视口或切换标签页时暂停；减少动态时仍可播放，但每帧渲染不加补间（在 `hs:frame` 里查 `HtmlStyle.motion.allowed()`）。打印时传输条隐藏，分镜留下。代码执行轨迹可在 `hs:frame` 里切换代码块中 `.hs-line` 的 `data-mark`。
- **示例**：motion-lab（`examples/motion-lab/index.html#bench-sort`）（冒泡排序 27 帧 + 六帧分镜）、review（`examples/review/index.html#chronicle`）（样式按层叠层逐层装配的回放，每层一帧）。
- **不要用于**：只需比较两个状态（并排静态图）。

### Procedure loop 做—看—确认

- **读者任务**：在页面与终端之间往返，每一步都知道做对了没有。
- **组合与骨架**：`ol.hs-steps`（每步 `h3.hs-step__title`，`li[aria-current="step"]` / `[data-state="done"]` 由作者写）→ `figure.hs-code`（`data-mark` 标新加的行）→ `figure.hs-terminal`（真实运行输出）→ `.hs-checkpoint`（此时应该看到什么）；常见错误写成 `.hs-debug`（症状 → 原因 → 修复），FAQ 用手风琴。骨架见 [场景索引](layouts.md)「技术教程」。
- **实现**：纯 CSS（代码高亮与行号来自 `hs-code.js`，复制来自核心）；步骤是单列结构，窄屏同样适用；打印时代码与终端折行、步骤不跨页断开。没有自动推进步骤的脚本。
- **示例**：tutorial（`examples/tutorial/index.html#steps`）（七步，每步一条检查命令与检查点；调试（`examples/tutorial/index.html#debug`） 一节用 `.hs-debug`）。
- **不要用于**：没有先后顺序的要点（不要为了好看编号）。

### Prose–figure link 图文互指

- **读者任务**：读到句子里的系列名时，在图中找到它；或从图上的编号找到说明。
- **骨架**：

```html
<div data-hs="keys">
  <p><span class="hs-key" data-series="1" data-hs-target="#line-a">前三名</span>随温度下降……</p>
  <figure class="hs-figure"><svg viewBox="0 0 300 120" role="img" aria-label="……"><path id="line-a" class="ch-line ch-s1" d="…"/></svg></figure>
</div>
<figure>
  <div class="hs-hotspots" data-hs="hotspots" id="anatomy"><img src="…" alt="…">
    <button class="hs-hotspot" type="button" style="--x: 30%; --y: 42%" aria-label="1：编码器">1</button></div>
  <ol class="hs-hotspot-list"><li>编码器：……</li></ol>
</figure>
```

- **实现**：`keys`（`hs-reading.js`）给带目标的键加 `tabindex="0"`，悬停或聚焦时给目标与键加 `data-active`，目标所在 SVG 的其他系列降到 25% 透明度；`hotspots`（`hs-media.js`）点按编号时切换对应列表项并播报。打印与无 JS 时颜色点和列表照常显示。颜色从不是唯一编码，句子要说出系列名。
- **示例**：essay（`examples/essay/index.html#map`）（地图四站与正文颜色键）、interaction-lab（`examples/interaction-lab/index.html#hotspots`）（热点与列表）。
- **不要用于**：说明超过一句话的注释（写进列表或正文，不写进浮层）。

---

## C. 研究中提出、尚未实现

来源：`docs/research/content-landscape.md` §5.2 与 §2 各画像的“组件”栏。

| Pattern | 现状 | 最接近的组合 |
|---|---|---|
| Counterfactual control 反事实控件 | 无专属实现 | Explorable：输入是假设参数，输出写进 `.hs-slots` 里的 `[data-hs-out]` |
| Change → impact → action 变更—影响—行动 | 无专属类，无示例 | `ol.hs-timeline.hs-timeline--dated` 每个版本一项 + `.hs-callout[data-kind="warning"]` 写破坏性变更 + diff 代码块写迁移 |
| Snapshot compare 快照对比 | 未实现 | 页面脚本把当前参数与读数追加为 `.hs-table` 的一行，或复制当前 SVG 到 `.hs-panels` |
| Range brush 区间刷选（时间轴、图表） | 未实现 | 两个滑杆（起点、终点）+ `HS.explorable` 重画 |
| Facet filter 分面筛选 | 已实现：单组内“或”筛选、多组指向同一 `data-target` 时跨维度“且”交集筛选，及各芯片 `[data-hs-filter-count]` 动态分面计数 | 每个维度放一组 `data-hs="filter" data-target="#list"` 芯片，并可配 `[data-hs-filter-count]` 显示交集命中数 |
| Uncertainty display 不确定性编码（分位点图、HOPs） | 未实现 | 静态分位点图用 `.ch-dot` 手写；抽样动画用回放控制器并给静态分镜 |
| Evidence replay 证据回放 | 未实现（Experiment 层） | 回放控制器 + 同一时间游标驱动的多个视图 |
| Reproducibility panel 可复现面板 | 无专属类 | `dl.hs-setup` 写仓库、提交、环境、命令、种子，命令用 `.hs-terminal` |
| Participatory data、声音化叙事 | 未实现（Experiment 层） | — |

## 共同规则

1. Pattern 只组合现有组件，不引入新的视觉原语；新 Pattern 要在两种不同内容类型里真实出现过才进入 patterns.css（[evolution.md](design/evolution.md) §2）。
2. 默认状态承载主结论；无 JS、打印、减少动态时内容完整（逐条见上文“打印 / 无 JS”）。
3. 编号只给真实序列（论证主线、分镜帧、步骤）；颜色不作唯一编码；交互里的按键与替代操作按 [交互系统](interaction.md) 实现。
4. 页面里出现的数字来自随页面交付并运行过的脚本；骨架里的数字只是占位。
