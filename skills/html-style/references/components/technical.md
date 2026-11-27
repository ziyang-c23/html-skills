# 技术与工程组件 · technical

实现位置：`assets/css/components/technical.css`；高亮、行号、标记与差异在 `assets/js/hs-code.js`，复制按钮由核心 `assets/js/html-style.js` 处理。本文件只写已经实现的类名、属性与行为。

## 什么时候读这份文件

- 写技术教程、工程文档、调试指南、源码导读：代码块（文件名、语言、行号、标记行、起始行号、差异、软换行、限高、复制）、行内代码与按键、终端、执行输出、文件树。
- 写 API 参考：签名、参数表、版本徽章。
- 写操作流程：编号步骤、检查点、症状 → 原因 → 修复。
- 画架构图、流程图、工作流：SVG 图元 `.dg-*`。
- 不在这里：标签页（多语言代码切换）见 [navigation.md](navigation.md)；提示框见 [editorial.md](editorial.md)；可排序表格见 [data.md](data.md)；可交互的关系图见 [spatial.md](spatial.md)。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-code.js" defer></script>
```

- 以上为交给 `scripts/build.mjs` 的源文件写法；直接静态 HTML 使用指向 `assets/` 的相对路径。
- `hs-code.js` 不需要 `data-hs`：它在页面就绪时给所有 `.hs-code` 加高亮、行号与标记，然后调用核心的溢出扫描。
- 溢出扫描在核心 `html-style.js` 里（`HtmlStyle.scanOverflow(范围)`），没有加载 `hs-code.js` 的页面也生效：页面就绪、字体加载完成、窗口尺寸变化和被观察元素尺寸变化（展开 `details`、切换标签页）后，让**正在溢出**的滚动块可以用键盘到达：代码、终端、输出里的 `pre`，`.hs-table-wrap`，`.hs-tree`，`.hs-chart__canvas--scroll`，以及块级公式 `math[display="block"]`（例如窄屏上的推导步骤）。它们获得 `tabindex="0"`；其中 `pre` 与 `div` 同时获得 `role="region"` 与 `aria-label`（代码块为“代码：文件名”，没有文件名时依次用 `.hs-code__lang` 的文字、语言名，都没有时为“代码：片段”；终端为“终端：标题”；输出为 `.hs-output__label` 的文字或“输出”；表格容器为“可横向滚动的表格”；文件树为“文件树”；宽图容器为“可横向滚动的图：…”；其余为“可滚动的内容”），`<math>` 只加 `tabindex`，保留公式语义。行内公式在 `base.css` 中默认允许自身盒内横滚，宽过所在行时核心脚本补加 `.hs-math-scroll` 与 `tabindex="0"`（方向键滚动），行变宽后撤销。不再溢出时只撤销脚本自己加上的属性（元素正有焦点时等它失焦）；作者写好的 `tabindex`、`role`、`aria-label` 不动。
- 复制按钮 `[data-hs-copy]` 是核心脚本的全局委托，不需要额外模块。
- 没有 JS 时：代码以纯文本显示（没有高亮与行号），复制按钮无效（打印时被隐藏）。手写了 `tok-*` 的代码不依赖 JS。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 代码块 | `figure.hs-code`（`data-lines` `data-start` `data-mark` `data-wrap` `data-max` `data-lang`）`.hs-code__head` `__file` `__lang` `__actions` | `hs-code.js` | 文件名、语言、行号、标记、差异 |
| 复制 | `button.hs-copy[data-hs-copy]` `.hs-copy__label`；源上的 `data-copy` | 核心 | 复制后 `data-state="done\|error"` |
| 行内代码 / 按键 | `code`、`kbd`、`samp`（base） | 无 | 浅底等宽 / 键帽 |
| 语法记号 | `.tok-k` `-s` `-c` `-n` `-f` `-t` `-o` `-p` `-v` `-a` `-err` | `hs-code.js` 生成或手写 | 每个记号对比度 ≥ 5.4:1 |
| 终端 | `figure.hs-terminal` `__head` `__title` `__meta`；`.hs-prompt` `.hs-cmd` `.hs-out` `.hs-err` `.hs-ok` | 复制只取 `$ ` 行 | 夜色表面：机器的声音 |
| 执行输出 | `.hs-output` `.hs-output__label` | 无 | 紧跟代码块的运行结果 |
| 文件树 | `.hs-tree` `[data-type="dir"]` `[data-state="new\|changed"]` `.hs-tree__note` | 溢出时可聚焦 | 带连线的目录结构 |
| API 参考 | `.hs-api` `.hs-api__sig` `.hs-api__badges` | 无 | 签名 + 徽章 + 参数表 |
| 参数表 | `table.hs-params` `.hs-type` `.hs-default` `.hs-required` | 无 | 名称、类型、默认值、必填 |
| 步骤 | `ol.hs-steps` `li[data-state="done"]` `li[aria-current="step"]` `.hs-step__body` `.hs-step__title` | 无 | 带竖线的编号步骤 |
| 检查点 | `.hs-checkpoint` | 无 | “此时应该看到……” |
| 调试示例 | `.hs-debug` `section[data-part="symptom\|cause\|fix"]` `.hs-debug__label` | 无 | 症状 → 原因 → 修复 |
| 图元 | `.hs-diagram`、`.dg-node`（`--accent` `--muted` `--data`）`.dg-label` `.dg-sub` `.dg-edge`（`--accent` `--dashed` `--flow`）`.dg-arrow`（`--accent`）`.dg-group` `.dg-group-label`、`[data-active]` `[data-dim]` | 无（`--flow` 由 motion 层驱动） | 架构图 / 流程图 / 工作流 |
| 配置说明 | 组合 | — | 标签页 + 代码块 + 参数表 |
| 技术说明 | `.hs-callout[data-kind="info"]` | — | 见 editorial 族 |

---

## 代码块

- **用途**：可复制、可引用到行的代码。
- **何时用（何时不用）**：读者要阅读、复制或对照的代码。示意性的伪代码用 [research.md](research.md) 的 `.hs-algorithm`。不要把静态高亮的代码称为“可运行的 playground”。

```html
<figure class="hs-code" data-lines data-mark="3" id="code-softmax">
  <figcaption class="hs-code__head">
    <span class="hs-code__file">softmax.py</span><span class="hs-code__lang">Python 3 · 标准库</span>
    <span class="hs-code__actions"><button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">复制</span></button></span>
  </figcaption>
  <pre><code class="language-python">import math

def softmax(z, t=1.0):
    m = max(v / t for v in z)
    e = [math.exp(v / t - m) for v in z]
    s = sum(e)
    return [v / s for v in e]</code></pre>
</figure>
```

- **类名与属性**：
  - `figure.hs-code`（细框、`--radius-lg`、`--color-code-surface`）> `figcaption.hs-code__head`（浅色头条）> `.hs-code__file`（等宽强文字）+ `.hs-code__lang`（前面自动画一条分隔线）+ `.hs-code__actions`（靠右的按钮组）；然后 `pre > code`。
  - 语言：`code` 上写 `class="language-xxx"`，或在 `figure` 上写 `data-lang="xxx"`。`hs-code.js` 支持 `python`（`py`）、`js`（`javascript` `ts` `typescript`）、`bash`（`sh` `shell` `zsh` `console`）、`json`、`css`、`html`（`xml` `svg`）；`diff` 只做按行着色。其他语言保持纯文本。
  - `data-lines`：显示行号（CSS 计数）。`data-start="41"`：行号从 41 开始。`data-mark="3,5-7"`：标记这些行（按显示行号计，即已加上 `data-start` 的偏移）；写了 `data-mark` 时自动启用按行包裹。
  - `class="language-diff"`：以 `+` / `-` 开头的行获得 `data-diff="+|-"`（插入 / 删除底色）。行首的 `+` / `-` 是真实文字，脚本把它包进 `span.hs-diff-mark` 并着色（插入为成功色、删除为危险色，半粗），没有另外的伪元素符号；复制时原样保留。
  - `data-wrap`：软换行（默认横向滚动）。`data-max`：限高并纵向滚动，高度用 `style="--hs-code-max: 20rem"` 调整（默认 26rem）。
  - 脚本把每行包成 `span.hs-line`（`[data-mark]`、`[data-diff]` 写在行上）；空行里放一个换行符，保持一行高度，手动选择复制时也是真正的空行。按行包裹的代码块，复制按钮在点击的那一刻从各行读出当前的源码（见下节），因此得到与源码逐字相同的文字：空行不含空格，diff 的 `+` / `-` 保留，行号不出现；页面脚本之后改写了代码，复制到的也是改写后的版本。`pre` 只有在可滚动、因而变得可聚焦时，才获得 `role="region"` 与 `aria-label="代码：文件名"`（普通 `pre` 不允许 `aria-label`）。`code` 里已经有子元素（手写记号）时，脚本完全不改动它；这时要行号就得自己写 `span.hs-line`。
- **状态**：标记行 `--color-code-highlight` 底 + 左侧 2px 强调色。复制按钮见下节。
- **响应式**：默认横向滚动，不缩小字号；溢出时 `pre` 自动获得 `tabindex="0"`、`role="region"` 与名称，以便键盘滚动，窗口变宽、不再溢出时撤销。放进 wide 通道时加 `.hs-lane-wide`。
- **可访问性与键盘**：行号由 CSS 生成、`user-select: none`，复制时不会带上。代码的语言和文件名写在头条里，而不是只靠颜色区分。
- **动效级别**：L1（仅复制按钮）。
- **组合建议**：代码块 → `.hs-output` 或 `.hs-terminal`（真实运行的输出）。教程中“步骤—代码—输出”成组放在同一个 `.hs-step__body` 里。

## 复制按钮

- **用途**：一键复制代码或命令，并告诉读者是否成功。
- **何时用（何时不用）**：代码块与终端都放；正文里的短命令不需要。

```html
<button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">复制</span></button>
<button class="hs-copy" type="button" data-hs-copy="#config-full"><span class="hs-copy__label">复制完整配置</span></button>
<pre id="config-full" data-copy="key = &quot;value&quot;">key = "value"  # 显示的版本带注释</pre>
```

- **类名与属性**：`[data-hs-copy]` 为空时复制所在 `.hs-code` / `.hs-terminal` 的 `pre`；写选择器时复制那个元素。源元素上的 `data-copy` 是作者写的复制文字，会代替它的显示文字（写在 HTML 里，或由页面脚本随时设置，都算作者的，始终优先）。没有 `data-copy` 时：`hs-code.js` 按行包裹过的代码块，在同一次点击的捕获阶段（核心的复制处理之前）从 `span.hs-line` 逐行读出当前源码，临时借给核心作为 `data-copy`，用完立即移除，所以 DOM 里不会留下会过期的复制文字；其他源元素按显示文字（`innerText`）复制。`.hs-copy__label` 是会被替换的文字（没有时替换按钮本身的文字）。
- **状态**：成功 `data-state="done"`（成功色，文字“已复制”）；失败 `data-state="error"`（危险色，“请手动复制”，并自动选中源文字）。1.8 秒后恢复。终端里只复制以 `$ ` 开头的行，并去掉提示符。在精细指针（`@media (hover: hover) and (pointer: fine)`）且启用 JS 时，位于 `.hs-code` / `.hs-terminal` 内的复制按钮常态淡出，在代码块 `:hover`、`:focus-within` 或 `done` / `error` 状态时显现；触屏与无 JS 时始终可见。
- **响应式**：2rem 高的小胶囊。
- **可访问性与键盘**：结果通过 `HS.announce()` 播报（成功为礼貌播报，失败为强调播报）。
- **动效级别**：L1。
- **组合建议**：给隐藏了长注释的代码提供 `data-copy`，确保复制到的是能运行的版本。

## 行内代码与按键

- **用途**：正文里的标识符、文件名、短命令；键盘按键。
- **何时用（何时不用）**：标识符与路径用 `code`；按键用 `kbd`；程序输出的片段用 `samp`。不要用等宽字体排普通标签或小号数据。

```html
<p>运行 <code>python3 build.py</code>，然后按 <kbd>⌘</kbd> <kbd>K</kbd> 打开查找。输出以 <samp>OK</samp> 结尾。</p>
```

- **类名与属性**：base 层：`code`（不在 `pre` 里时加浅底、`--radius-xs`，长标识符 `overflow-wrap: anywhere`）；`kbd`（白底、细框、下边 2px 的键帽）。
- **状态 / 响应式 / 动效**：无。
- **可访问性与键盘**：组合键写成多个 `kbd`；在文字里说明 Mac / 其他平台的差异。

## 语法记号类

- **用途**：代码着色的角色类。`hs-code.js` 自动生成；手写高亮或静态导出时直接使用。
- **何时用（何时不用）**：只用于代码。不要拿 `tok-*` 给正文上色。

```html
<pre><code><span class="tok-k">def</span> <span class="tok-f">softmax</span>(<span class="tok-v">z</span>, <span class="tok-v">t</span><span class="tok-o">=</span><span class="tok-n">1.0</span>):  <span class="tok-c"># 示例</span></code></pre>
```

- **类名与属性**：`tok-k` 关键字（强调色，中等字重）· `tok-s` 字符串（成功色）· `tok-c` 注释（弱色斜体）· `tok-n` 数字（警示色）· `tok-f` 函数（信息色）· `tok-t` 类型与字面常量（玫瑰色）· `tok-o` 运算符与 `tok-p` 标点（弱色）· `tok-v` 变量（强文字色）· `tok-a` 属性、装饰器、JSON 键（玫瑰色）· `tok-err` 错误（危险色波浪线）。颜色来自 `--color-code-*` token，深浅主题各自满足对比度。
- **状态 / 响应式 / 动效**：无。
- **可访问性与键盘**：颜色不是唯一信息；错误行同时在旁边文字里说明。
- **组合建议**：`HS.highlight(源码, '语言')` 返回同样的 HTML 字符串，可在页面脚本里用。

## 终端

- **用途**：命令与真实输出。系统规则：终端使用夜色表面，代表“机器的声音”。
- **何时用（何时不用）**：粘贴实际运行得到的输出。不要手编输出；不能运行时写明“示例输出”。

```html
<figure class="hs-terminal" aria-label="build.py 的运行输出">
  <figcaption class="hs-terminal__head"><span class="hs-terminal__title">在仓库根目录运行</span><button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">复制命令</span></button></figcaption>
  <pre><code><span class="hs-prompt">$ </span><span class="hs-cmd">python3 examples/flagship/build.py</span>
<span class="hs-out">（把实际输出原样粘贴在这里）</span></code></pre>
  <p class="hs-terminal__meta">运行环境与版本写在这里。</p>
</figure>
```

- **类名与属性**：`figure.hs-terminal`（`color-scheme: dark`，`--radius-lg`）> `figcaption.hs-terminal__head`（`.hs-terminal__title` 等宽小字 + 靠右的复制按钮）+ `pre > code` + `.hs-terminal__meta`（环境说明）。行内角色：`.hs-prompt`（强调色，不可选中）、`.hs-cmd`（强文字）、`.hs-out`（弱色）、`.hs-err`（危险色）、`.hs-ok`（成功色）。
- **状态**：复制按钮同上；复制时只取 `$ ` 开头的行。
- **响应式**：横向滚动，溢出时可聚焦。
- **可访问性与键盘**：`aria-label` 说明这是谁的输出；提示符是文字“$ ”，读屏会读出，这是有意的。
- **动效级别**：L1（复制）。
- **组合建议**：代码块 → 终端；终端的 `.hs-terminal__meta` 写 Python 版本、随机种子。

## 执行输出

- **用途**：紧跟在代码块后的运行结果（非终端场景，例如函数返回值）。
- **何时用（何时不用）**：输出很短、与上方代码一一对应时。长日志用终端。

```html
<div class="hs-output">
  <span class="hs-output__label">输出</span>
  <pre>（实际运行得到的输出）</pre>
</div>
```

- **类名与属性**：`.hs-output`（左侧成功色细线、浅底）> `.hs-output__label`（成功色小标签）+ `pre`。`.hs-code + .hs-output` 时两者只隔 `--space-2`。
- **状态 / 动效**：无。
- **响应式**：`pre` 横向滚动。
- **可访问性与键盘**：标签文字写清这是谁的输出。
- **组合建议**：Explorable 里的实时输出用 `data-hs-out`（见 [data.md](data.md)），不用这个静态块。

## 文件树

- **用途**：项目或输出目录的结构，可标注新增与修改。
- **何时用（何时不用）**：说明文件放在哪里、教程会改动哪些文件。只有一两个文件时写在段落里。

```html
<div class="hs-tree" role="group" aria-label="examples/flagship 目录">
  <ul>
    <li data-type="dir"><span>examples/flagship</span>
      <ul>
        <li><span>compute.py</span><span class="hs-tree__note">计算全部数字</span></li>
        <li data-state="new"><span>build.py</span><span class="hs-tree__note">本节新增</span></li>
        <li data-state="changed"><span>index.src.html</span><span class="hs-tree__note">本节修改</span></li>
        <li><details data-type="dir"><summary>assets</summary>
          <ul><li><span>logo.svg</span></li></ul>
        </details></li>
      </ul>
    </li>
  </ul>
</div>
```

- **类名与属性**：`.hs-tree`（等宽、白底细框、`--radius-lg`）> 嵌套 `ul`（子层带竖线与横向连线）。`[data-type="dir"] > span` 或 `> summary` 为目录名（半粗，后面自动加“/”）；可折叠的目录写成 `details[data-type="dir"] > summary + ul`。`li[data-state="new"]` 第一个 `span` 变成功色并加“ +”，`"changed"` 变警示色并加“ ~”。`.hs-tree__note` 是无衬线小字说明。
- **状态**：`details[open]`。折叠目录没有展开箭头（marker 被隐藏），需要时在 `summary` 文字里说明，例如“assets（1 个文件）”。
- **响应式**：横向溢出时可滚动并可聚焦。
- **可访问性与键盘**：外层 `role="group"` + `aria-label`；“+ / ~”由 CSS 生成，所以在 `.hs-tree__note` 里用文字说明新增或修改。
- **动效级别**：无。
- **组合建议**：文件树 + 终端（重建命令），见 `examples/flagship/index.html` 的“方法、数据与复现”一节。

## API 参考

- **用途**：一个函数或接口的签名、版本、说明、参数与示例。
- **何时用（何时不用）**：工程文档的参考条目，字段顺序固定。概念解释写在别的页面或小节里，不混进参考条目。

```html
<section class="hs-api" id="api-chart" aria-labelledby="api-chart-title">
  <h3 id="api-chart-title">HS.chart</h3>
  <pre class="hs-api__sig"><code><span class="tok-f">HS.chart</span>(host, spec) → Chart</code></pre>
  <div class="hs-api__badges"><span class="hs-badge">hs-data.js</span><span class="hs-badge" data-tone="success">稳定</span></div>
  <p>在 host 里画一张 SVG 图，返回带 <code>update(spec)</code> 方法的对象。</p>
  <div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="api-chart-params">
    <table class="hs-table hs-params">
      <caption id="api-chart-params">参数</caption>
      <thead><tr><th scope="col">名称</th><th scope="col">类型</th><th scope="col">默认值</th><th scope="col">说明</th></tr></thead>
      <tbody>
        <tr><th scope="row"><code>host</code><span class="hs-required">必填</span></th><td><span class="hs-type">Element | string</span></td><td><span class="hs-default">—</span></td><td>容器元素或选择器</td></tr>
        <tr><th scope="row"><code>spec.type</code></th><td><span class="hs-type">string</span></td><td><span class="hs-default">"line"</span></td><td>"line"、"bar"、"scatter" 或 "heatmap"</td></tr>
      </tbody>
    </table>
  </div>
</section>
```

- **类名与属性**：`.hs-api`（上细线，grid）；其中 `h3` 用等宽字体。`.hs-api__sig`（等宽、浅底、`--radius-md`、可横滚；内部的 `.tok-f` 加粗）；`.hs-api__badges`（徽章组，徽章见 [feedback.md](feedback.md) 的 `.hs-badge`）。参数表见下节。
- **状态 / 动效**：无。
- **响应式**：签名横滚；参数表在 `.hs-table-wrap` 里横滚。
- **可访问性与键盘**：每个条目一个带 id 的标题，供目录与命令菜单索引。
- **组合建议**：签名 → 一句说明 → 参数表 → 示例代码块 → 错误与边界（`.hs-callout`）。

## 参数表

- **用途**：参数的名称、类型、默认值、是否必填、约束与说明。
- **何时用（何时不用）**：两个以上参数。手机上参数很多时，可以改为每个参数一组 `.hs-deflist`。

```html
<div class="hs-table-wrap">
  <table class="hs-table hs-params">
    <caption>playback 的属性</caption>
    <thead><tr><th scope="col">属性</th><th scope="col">类型</th><th scope="col">默认值</th><th scope="col">说明</th></tr></thead>
    <tbody>
      <tr><th scope="row"><code>data-frames</code></th><td><span class="hs-type">整数</span></td><td><span class="hs-default">2</span></td><td>总帧数</td></tr>
      <tr><th scope="row"><code>data-fps</code></th><td><span class="hs-type">数字</span></td><td><span class="hs-default">2</span></td><td>播放速度（帧 / 秒）</td></tr>
    </tbody>
  </table>
</div>
```

- **类名与属性**：`table.hs-params`（与 `.hs-table` 同用）：首列 `td` 或 `th[scope="row"]` 里的 `code` 去掉底色、加中等字重；`.hs-type`（类型色等宽，不换行）；`.hs-default`（弱色等宽）；`.hs-required`（危险色小字，文字写“必填”）。
- **状态 / 动效**：无（排序见 [data.md](data.md)）。
- **响应式**：放进 `.hs-table-wrap` 横滚。
- **可访问性与键盘**：参数名用 `th scope="row"`；“必填”是文字，不只是颜色。
- **组合建议**：配置说明（见文末组合方式）。

## 步骤与检查点

- **用途**：读者边读边做的编号步骤；每步之后用检查点确认“此时应该看到什么”。
- **何时用（何时不用）**：真实的先后顺序。没有顺序的要点用列表；不要为了好看给不成序列的内容编号。

```html
<ol class="hs-steps">
  <li id="step-1" data-state="done">
    <div class="hs-step__body">
      <h3 class="hs-step__title">准备数据</h3>
      <p>运行 <code>python3 compute.py &gt; data.json</code>。</p>
    </div>
  </li>
  <li id="step-2" aria-current="step">
    <div class="hs-step__body">
      <h3 class="hs-step__title">生成页面</h3>
      <p>运行 <code>python3 build.py</code>。</p>
      <div class="hs-checkpoint"><p><strong>检查点：</strong>目录里出现 index.html，用浏览器直接打开即可。</p></div>
    </div>
  </li>
  <li id="step-3">
    <div class="hs-step__body"><h3 class="hs-step__title">检查</h3><p>……</p></div>
  </li>
</ol>
```

- **类名与属性**：
  - `ol.hs-steps`（CSS 计数）> `li`（“2.75rem 圆圈 | 内容”两列，圆圈之间画竖线）> `.hs-step__body` > `.hs-step__title`（`--text-lg`）+ 内容（间距 `--space-4`）。
  - `li[data-state="done"]`：圆圈填色并显示 ✓；`li[aria-current="step"]`：圆圈外加一圈浅强调色光环。
  - `.hs-checkpoint`：浅成功色底，左侧 ✓；**内容要包在一个子元素里**（如上例的 `p`），因为它是“图标 | 内容”两列网格。
- **状态**：完成与当前由作者写在 HTML 里；没有脚本自动推进。
- **响应式**：单列结构，窄屏同样适用。
- **可访问性与键盘**：每步有 id，方便读者从终端回来时定位；步骤标题用 `h3`。在 `data-numbered` 文章里，这些 `h3` 也会被编号，必要时加 `data-unnumbered`。
- **动效级别**：无。
- **组合建议**：步骤 → 代码块 → 终端 → 检查点；出错时链接到下面的调试示例。

## 调试示例：症状 → 原因 → 修复

- **用途**：常见错误的识别与恢复。
- **何时用（何时不用）**：读者很可能遇到的错误。罕见边角情况放 FAQ（手风琴）。

```html
<div class="hs-debug" id="debug-nan">
  <section data-part="symptom">
    <p class="hs-debug__label">症状</p>
    <p>温度很小时输出 <code>nan</code>。</p>
  </section>
  <section data-part="cause">
    <p class="hs-debug__label">原因</p>
    <p>指数溢出：没有先减去最大值。</p>
  </section>
  <section data-part="fix">
    <p class="hs-debug__label">修复</p>
    <figure class="hs-code">
      <pre><code class="language-diff">- e = [math.exp(v / t) for v in z]
+ m = max(v / t for v in z)
+ e = [math.exp(v / t - m) for v in z]</code></pre>
    </figure>
  </section>
</div>
```

- **类名与属性**：`.hs-debug`（白底细框）> `section[data-part="symptom|cause|fix"]`（之间细线；症状段浅危险色底）> `.hs-debug__label`（危险 / 警示 / 成功色小标题）+ 内容。
- **状态 / 动效**：无。
- **响应式**：纵向三段，任何宽度都一样。
- **可访问性与键盘**：标签是文字；修复的代码可复制。
- **组合建议**：症状段放真实的报错文本（终端或 `.hs-output`）；修复段用 diff 代码块。

## 图元：架构图、流程图、工作流（`.dg-*`）

- **用途**：手写或构建脚本生成的内联 SVG 示意：组件与数据流、流程分支、工作流阶段。颜色与线宽全部来自 token，自动适应深浅主题。
- **何时用（何时不用）**：结构关系比文字清楚时。没有空间意义的列表不要画成方框图；需要读者点选、拖动的关系网络用 [spatial.md](spatial.md) 的图探索器。

```html
<figure class="hs-diagram" id="fig-pipeline">
  <svg viewBox="0 0 520 150" role="img" aria-labelledby="pipe-t pipe-d">
    <title id="pipe-t">构建流程</title>
    <desc id="pipe-d">compute.py 生成 data.json，build.py 读取它生成 index.html。</desc>
    <defs>
      <marker id="pipe-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-arrow" d="M0,0L10,5L0,10Z"/></marker>
      <marker id="pipe-arrow-accent" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-arrow dg-arrow--accent" d="M0,0L10,5L0,10Z"/></marker>
    </defs>
    <rect class="dg-group" x="4" y="4" width="512" height="142" rx="12"/>
    <text class="dg-group-label" x="18" y="26">构建期</text>
    <g class="dg-node"><rect x="20" y="48" width="130" height="56" rx="10"/><text class="dg-label" x="85" y="81" text-anchor="middle">compute.py</text></g>
    <path class="dg-edge" d="M150,76H192" marker-end="url(#pipe-arrow)"/>
    <g class="dg-node dg-node--data"><rect x="195" y="48" width="130" height="56" rx="10"/><text class="dg-label" x="260" y="81" text-anchor="middle">data.json</text></g>
    <path class="dg-edge dg-edge--accent" d="M325,76H367" marker-end="url(#pipe-arrow-accent)"/>
    <g class="dg-node dg-node--accent"><rect x="370" y="48" width="130" height="56" rx="10"/><text class="dg-label" x="435" y="81" text-anchor="middle">index.html</text></g>
  </svg>
  <figcaption><span class="hs-label">图 1</span>页面中的每个数字都来自 data.json。</figcaption>
</figure>
```

- **类名与属性**：
  - `.hs-diagram`：其中的 `svg` 撑满宽度、使用无衬线字体；带 `viewBox` 时核心脚本写入 `--hs-k`，文字保持设计字号（`--hs-fs` 默认 14px，`.dg-sub` 与 `.dg-group-label` 默认 12px）。
  - 节点 `g.dg-node` 内的 `rect / circle / ellipse / path / polygon`：表面填充 + `--color-line-strong` 描边。修饰：`--accent`（浅强调底、强调描边）、`--muted`（井色底、浅描边）、`--data`（浅底虚线框，表示数据或文件）。
  - 文字：`.dg-label`（强文字色）；`.dg-sub`（弱色小字）；`.dg-group-label`。三者放在 `g.dg-node` 里面或外面效果相同；节点里没有类名的 `text` 用强文字色与 `--hs-fs`（默认 14px）。
  - 连线：`.dg-edge`（无填充，`--graphic-stroke`）；`--accent`（强调色加粗）；`--dashed`（虚线，表示可选或异步）；`--flow`（流动虚线，见动效）。箭头写在 `marker` 里，路径用 `.dg-arrow` 或 `.dg-arrow--accent`；每个 `marker` 的 id 在页面内唯一。
  - 分组：`.dg-group`（虚线框）+ `.dg-group-label`。
  - 状态钩子：`.dg-node[data-active]`（强调色粗描边）；任何元素加 `[data-dim]` 降到 32% 透明度（`--duration-state` 过渡）。
- **状态**：页面脚本可以切换 `data-active` / `data-dim` 来讲解一条路径。
- **响应式**：SVG 等比缩放；窄屏时让图按 `viewBox` 缩小，文字由 `--hs-k` 保持可读。图太宽时考虑竖向重画一版，而不是强行缩小。
- **可访问性与键盘**：`role="img"` + `title` + `desc`，`desc` 用一两句话说清结构；图注再给出要点。
- **动效级别**：静态为主。`.dg-edge--flow` 是无限循环的流动虚线，只在 `data-motion-state="full"` 且未暂停环境动效（`data-ambient` 不为 `paused`）时运行，属于 L5；用它时页头要提供 `[data-hs-ambient-toggle]`。
- **组合建议**：架构图 → 节点解释（段落或 `.hs-deflist`）→ 对应代码；流程图的分支用 `--dashed`；工作流阶段用 `.dg-group` 分组。

## 配置说明（组合）

- **用途**：同一配置在不同平台或语言中的写法、字段含义与默认值。
- **写法**：没有专属类。用 [navigation.md](navigation.md) 的标签页（`data-sync` 让整页的同类标签一起切换）放各平台的代码块，下面跟一张参数表，完整配置放进手风琴。

```html
<div class="hs-tabs" data-hs="tabs" data-sync="os">
  <div role="tablist" aria-label="操作系统">
    <button type="button" role="tab" id="cfg-mac" aria-controls="cfg-mac-p" aria-selected="true" data-value="mac">macOS</button>
    <button type="button" role="tab" id="cfg-linux" aria-controls="cfg-linux-p" aria-selected="false" data-value="linux">Linux</button>
  </div>
  <div role="tabpanel" id="cfg-mac-p" aria-labelledby="cfg-mac" tabindex="0">
    <figure class="hs-code"><pre><code class="language-bash">export TMPDIR="$PWD/tmp"
open tmp/demo.html</code></pre></figure>
  </div>
  <div role="tabpanel" id="cfg-linux-p" aria-labelledby="cfg-linux" tabindex="0">
    <figure class="hs-code"><pre><code class="language-bash">export TMPDIR="$PWD/tmp"
xdg-open tmp/demo.html</code></pre></figure>
  </div>
</div>
```

- **注意**：打印时只输出当前标签面板；需要存档的配置不要只放在标签页里。

## 技术说明

- **用途**：补充性的实现细节、版本差异、性能提示。
- **写法**：用 [editorial.md](editorial.md) 的提示框：`<aside class="hs-callout" data-kind="info">`；风险操作用 `data-kind="danger"`，弃用说明用 `data-kind="warning"` 并写明替代方案与时间。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 浏览器内可运行的代码（playground） | 未实现 | 用 `HS.explorable` 做参数化的计算模型（[data.md](data.md)）；真正的执行环境不在本系统范围内，不要把静态代码标成可运行 |
| 更多语言的高亮（Rust、Go、SQL……） | 未实现（显示为纯文本） | 构建时用本地工具输出 `tok-*` 记号的 HTML，代码块里有子元素时脚本不会改动 |
| 代码与说明并排（example pane） | 无专属类 | `.hs-split`（≥768px 两列）放说明与代码块；窄屏自动上下排列 |
| 执行轨迹回放（逐行高亮） | 无专属组件 | `data-hs="playback"` 回放控制器（[spatial.md](spatial.md) 的模拟视图）+ 页面脚本按帧切换 `.hs-line[data-mark]` |
| 自动布局的流程图 / 架构图 | 未实现 | 构建脚本计算坐标后输出 `.dg-*` SVG；或用图探索器（力导向，[spatial.md](spatial.md)） |
| 版本徽章、弃用标记 | 无专属类 | `.hs-badge[data-tone]`（[feedback.md](feedback.md)）+ `.hs-callout[data-kind="warning"]` |
| 错误码表 | 无专属类 | `.hs-table` + `.hs-params` 的列约定 |

## 实现现状与注意事项

- `.hs-code` 只在 `figure`（或任何带该类的元素）里找 `pre > code`；没有 `code` 子元素的 `pre` 不会被处理。
- 复制文字在点击时读取：按行包裹的代码读 `span.hs-line`（空行里的换行符记作空行，行与行之间补一个换行）；页面脚本把代码整体换成纯文本（例如改写 `code.textContent`）后没有行元素，复制按显示文字进行，结果同样逐字，但高亮与行号不会自动恢复。作者写的 `data-copy` 不随代码变化：改了代码又想复制新版本时，同时更新或删掉它。
- 让溢出块可聚焦的扫描在核心 `html-style.js` 里：没有 `hs-code.js` 的页面里溢出的代码、终端、输出、表格容器、文件树与公式同样可聚焦；`hs-code.js` 高亮后复用同一扫描。
- 行内公式在 `base.css` 中保持原生 `display: math` 并设置 `max-inline-size: 100%; overflow-x: auto`（不要改写成 `inline-block`，否则 Chromium 会把 MathML 子元素按普通盒子竖排）；核心脚本只在支持 `display: math` 的浏览器上给溢出的行内公式加 `.hs-math-scroll` 与 `tabindex="0"`。
