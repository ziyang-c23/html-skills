# 导航与操作组件 · navigation

实现位置：`assets/css/components/navigation.css`；行为在 `assets/js/hs-navigation.js`，主题、动效开关与复制由核心 `assets/js/html-style.js` 内建。本文件只写已经实现的类名、属性与行为；没有实现的需求集中在文末「未实现 / 组合方式」。

## 什么时候读这份文件

- 搭页面外壳：页头（含窄屏站点菜单）、品牌、页脚、跳过链接、阅读进度、回到顶部。
- 让读者在长页面里定位：目录（侧栏 sticky 或正文内折叠）、面包屑、分页、上一篇 / 下一篇、浮动导航、⌘K 命令菜单（可带站内页面索引）。
- 多页文档、课程的层级导航：文档导航树。
- 在同一位置切换或收起内容：标签页、手风琴。
- 需要按钮、图标按钮、切换按钮的样式与状态。所有族共用这一套按钮。
- 不在这里：表单控件、开关、筛选芯片见 [feedback.md](feedback.md)；页面栅格与侧栏外壳（`.hs-shell`）的通道见 [layout.md](../design/layout.md)（按内容选配置见 [layouts.md](../layouts.md)）；对话框（modal / drawer）的样式在 feedback 族，打开它们的 `data-hs-open` 属性在本族。

## 加载

```html
<link rel="stylesheet" href="html-style:assets/css/html-style.css">
<script src="html-style:assets/js/html-style.js" defer></script>
<script src="html-style:assets/js/hs-navigation.js" defer></script>
```

- 源文件（`*.src.html`）复制 `assets/templates/page.src.html`，用 `html-style:` 前缀并在 `<head>` 开头保留 `<script data-hs-boot></script>`，由 `scripts/build.mjs` 构建单文件；直接静态 HTML 复制 `assets/templates/page.html`（把路径改为指向 `assets/` 的相对路径，并保留首段内联 boot 脚本）。
- `data-hs="名称"` 的元素在 `DOMContentLoaded` 时初始化一次，成功后获得 `data-hs-ready`。本族的注册名：`toc`、`tabs`、`floatnav`、`back-to-top`、`progress`、`command`。
- 不需要 `data-hs` 的全局委托：`[data-hs-command-open]`、`[data-hs-open]`、`[data-hs-close]`、`[data-hs-theme-toggle]`、`[data-hs-motion-toggle]`、`[data-hs-ambient-toggle]`、`[data-hs-copy]`。
- 加载 `hs-navigation.js` 即自动生效、不需要 `data-hs` 的：`.hs-header` 里有 `.hs-nav` 时的窄屏站点菜单；每个 `.hs-doctree` 展开当前页所在的分支；页面定义了 `window.HtmlStyleSiteIndex` 时命令菜单列出其他页面。
- 没有 JS 时：链接照常跳转，`<details>` 照常展开，标签页的所有面板依次显示（前提是 HTML 里不写 `hidden`），目录没有当前项高亮；767.98px 以下 `.hs-nav` 换行排在品牌下方（页头变高，不再吸顶），没有菜单按钮。

## 速查

| 组件 | 根类 / 钩子 | JS | 一句话 |
|---|---|---|---|
| 页头 / 导航条 / 品牌 | `.hs-header` `.hs-header__inner` `.hs-brand` `.hs-nav` `.hs-header__tools` | `hs-navigation.js`（窄屏菜单）；工具按钮走全局委托 | 半透明 sticky 页头；767.98px 以下 `.hs-nav` 收进菜单按钮打开的抽屉 |
| 页脚 | `.hs-footer` `.hs-footer__inner` `.hs-footer__colophon` | 无 | 版权说明 + 链接分组 |
| 侧栏 / 旁注盒 | `.hs-rail`（`--sticky` `--toc` `--inline` `--inline-only`）`.hs-rail__title` `.hs-aside` | 无 | 外壳里的目录栏；正文旁的浅色说明盒 |
| 目录（sticky） | `.hs-toc` + `data-hs="toc"` | `hs-navigation.js` | scrollspy，唯一当前项 `aria-current="true"`；页内跳转期间不闪 |
| 目录（正文内） | `details.hs-toc.hs-toc--inline` | 无 | 窄屏或短文的折叠目录 |
| 文档导航树 | `nav.hs-doctree` | `hs-navigation.js`（展开当前分支） | 多页文档的层级导航，`details` 折叠，当前页 `aria-current="page"` |
| 面包屑 | `nav.hs-breadcrumb` | 无 | 层级位置 |
| 分页 | `nav.hs-pagination` | 无 | 列表页码 |
| 上一篇 / 下一篇 | `nav.hs-pager` + `a[rel]` | 无 | 文末两张链接卡 |
| 标签页 | `.hs-tabs` + `data-hs="tabs"` | `hs-navigation.js` | roving tabindex，移动指示条，可跨组同步 |
| 手风琴 | `.hs-accordion > details` | 无（CSS 过渡） | 原生 details；`name` 实现互斥 |
| 阅读进度 | `.hs-progress` + `data-hs="progress"` | CSS 滚动时间线，JS 兜底 | 页头底边的进度线 |
| 回到顶部 | `.hs-back-to-top` + `data-hs="back-to-top"` | `hs-navigation.js` | 滚过 1.5 屏后出现 |
| 命令菜单 | `[data-hs-command-open]`、`dialog.hs-command` | `hs-navigation.js` | ⌘K / Ctrl+K / `/`，索引本页章节、图表、公式、操作，以及可选的站内页面索引；拼音首字母可搜中文 |
| 搜索框 | `.hs-search` | 无（配合 `data-hs-table-filter`） | 圆角输入外壳 |
| 浮动导航 | `.hs-floatnav` + `data-hs="floatnav"` | `hs-navigation.js` | 底部胶囊，显示当前章节 |
| 跳过链接 | `.hs-skip` | 无 | 聚焦时滑入 |
| 按钮 | `.hs-button`（`--quiet` `--ghost` `--small`） | 无 | 全站共用 |
| 图标按钮 | `.hs-icon-button` | 无 | 2.5rem 圆形 |
| 切换 | `[aria-pressed]`、`.hs-toggle` + `[data-show]` | 页头切换由核心处理 | 状态写在 ARIA 上 |

---

## 页头、导航条与品牌

- **用途**：站点身份、主导航与全局工具（查找、主题、动效）。整页只有一个。
- **何时用（何时不用）**：所有常规页面都用。全屏展览或嵌入式单图不需要页头时可以省略，但要保留跳过链接与页脚说明。不要在页头里放第二套章节导航，章节导航交给目录或浮动导航。

```html
<a class="hs-skip" href="#main">跳到正文</a>
<header class="hs-header">
  <div class="hs-header__inner">
    <a class="hs-brand" href="../index.html"><span class="hs-brand__mark" aria-hidden="true">✦</span>html-style<span class="hs-brand__sub">design system</span></a>
    <nav class="hs-nav" aria-label="示例">
      <a href="../essay/index.html" aria-current="page">随笔</a>
      <a href="../tutorial/index.html">教程</a>
    </nav>
    <div class="hs-header__tools">
      <button class="hs-command-trigger" type="button" data-hs-command-open aria-keyshortcuts="Control+K Meta+K /">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
        <span class="hs-command-trigger__label">查找</span><kbd>⌘K</kbd>
      </button>
      <button class="hs-icon-button hs-toggle" type="button" data-hs-theme-toggle aria-label="主题：跟随系统（点击切换）">
        <svg data-show="auto" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16Z" fill="currentColor"/></svg>
        <svg data-show="light" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/></svg>
        <svg data-show="dark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>
      </button>
      <button class="hs-icon-button hs-toggle" type="button" data-hs-motion-toggle aria-pressed="false" aria-label="减少动态效果">
        <svg data-show="full" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M3 12c2.5-5 5.5-5 8 0s5.5 5 8 0"/><path d="M3 18c2.5-5 5.5-5 8 0" opacity=".45"/></svg>
        <svg data-show="reduced" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M4 12h16"/><path d="M4 17h10" opacity=".45"/></svg>
      </button>
    </div>
  </div>
  <div class="hs-progress" data-hs="progress" aria-hidden="true"></div>
</header>
```

- **类名与属性**：
  - `.hs-header`（sticky，`z-index: var(--z-header)`，背景是 86% 的 canvas 加模糊）> `.hs-header__inner`（宽度与 `--container-max` 对齐，最小高度 `--header-height`）。
  - `.hs-brand` > `.hs-brand__mark`（✦，全站唯一装饰符号）+ 文字 + `.hs-brand__sub`（Newsreader 斜体副名；1023.98px 以下隐藏，让品牌、六个导航链接和工具按钮在 768px 起保持一行）。
  - `.hs-nav` 里的 `a[aria-current="page"]` 加粗并画 2px 强调色下划线。
  - `.hs-header__tools` 放工具按钮；没有 `.hs-nav` 时它自动靠右。
  - `.hs-command-trigger` 在 1023.98px 以下收成 2.5rem × 2.5rem 的放大镜图标：`kbd` 隐藏，`.hs-command-trigger__label` 只在视觉上隐藏、仍留在无障碍树里，所以收起后按钮仍有名称“查找”。
  - 切换按钮：`[data-hs-theme-toggle]`（子元素 `svg[data-show="auto|light|dark"]`），`[data-hs-motion-toggle]`（`svg[data-show="full|reduced"]`），`[data-hs-ambient-toggle]`（`svg[data-show="running|paused"]`，只在页面有 L5 环境动效时放）。按钮里可选 `.hs-toggle__value`，核心脚本会写入“浅色 / 深色 / 跟随系统”“完整 / 已减少”“运行中 / 已暂停”。
  - 窄屏站点菜单（`hs-navigation.js` 生成，作者不写）：页头里有 `.hs-nav` 时，`.hs-header__tools` 的第一个位置插入 `button.hs-icon-button.hs-nav-toggle`（`aria-label="站点导航"`、`aria-haspopup="dialog"`，只在 767.98px 以下显示）。第一次点击时生成 `dialog.hs-drawer.hs-nav-drawer[data-side="start"]`（id 默认 `hs-nav-drawer`，被占用时加序号），之后一直复用：标题“站点导航”，`nav.hs-nav-drawer__nav`（`aria-label` 沿用 `.hs-nav` 的）> `ul.hs-nav-drawer__list` > `li` > 复制来的链接，`aria-current="page"` 原样保留（当前页底色 `--color-accent-quiet`），每项至少 `--target-comfort` 高。页头有环境动效开关时，抽屉末尾还有 `.hs-nav-drawer__tools` 里一个带文字的同功能按钮（只在 479.98px 以下显示）。
- **状态**：主题按钮的 `data-value="auto|light|dark"` 与 `aria-label` 由 JS 写；循环顺序为跟随系统 → 浅色 → 深色。动效按钮与环境按钮用 `aria-pressed`。三者都持久化到 `localStorage`（键 `html-style:theme|motion|ambient`），由 boot 脚本在首帧前恢复。抽屉里的环境按钮与页头的那个同步（核心脚本更新所有 `[data-hs-ambient-toggle]`）。
- **响应式**：1023.98px 以下查找按钮收成 2.5rem 图标，`.hs-nav` 的链接不换行。767.98px 以下 `.hs-nav` 隐藏，由菜单按钮和抽屉接替；页头仍是一行、高度不变。479.98px 以下品牌字号与间距收小，320px 宽时品牌旁正好放下四个 40px 按钮（菜单、查找、主题、动效）；放不下第五个，所以有菜单按钮时页头的环境动效开关隐藏，改在抽屉里（命令菜单里也有“暂停或继续背景动态”）。实测 320 / 390 / 480 / 767px 九个示例页都没有横向溢出，所有工具按钮 40 × 40px（Chromium 159）。没有脚本时（`@media (scripting: none)`）767.98px 以下 `.hs-nav` 换行排在品牌下方，页头变高（390px：两行链接，约 135px），并改为随页面滚走，免得变高的页头挡住锚点跳转的落点。
- **可访问性与键盘**：`.hs-nav` 用 `<nav aria-label>`；当前页写 `aria-current="page"`，不要只靠颜色。所有工具按钮都有可读的 `aria-label`；图标 `aria-hidden="true"`。切换主题、动效时 `HS.announce()` 播报结果。抽屉是模态对话框：打开后焦点在“关闭”按钮上，页面其余部分不可聚焦（inert）；Esc、单击遮罩（拖动后松开在遮罩上不算，`HS.lightDismiss`）、“关闭”按钮都会关闭并把焦点还给菜单按钮；点抽屉里的链接（不带修饰键时）先关闭抽屉再跳转，从别的页面返回时抽屉是关着的；本页锚点链接与目录一样平滑滚动并聚焦目标。
- **动效级别**：L1（链接与按钮的颜色过渡）。页头本身不做入场动画；抽屉沿用 feedback 族的从左滑入（减少动态时只淡入）。
- **组合建议**：页头下方紧接 `<main id="main">`。长文把章节目录放进 `.hs-shell` 的侧栏，不放进页头。站点链接只写一份在 `.hs-nav` 里，窄屏菜单由脚本复制，不要再手写一个抽屉。

## 页脚

- **用途**：版权与制作说明、数据来源、站内链接。
- **何时用（何时不用）**：常规页面都用。不要把正文结论或行动项放进页脚。

```html
<footer class="hs-footer">
  <div class="hs-footer__inner">
    <p class="hs-footer__colophon">以 html-style 排版。正文默认静态可读；动效只在帮助理解时出现。</p>
    <div><h2>本页数据</h2><ul><li><a href="compute.py">compute.py</a></li><li><a href="data.json">data.json</a></li></ul></div>
    <nav aria-label="站点"><h2>系统</h2><ul><li><a href="../index.html">全部示例</a></li></ul></nav>
  </div>
</footer>
```

- **类名与属性**：`.hs-footer` > `.hs-footer__inner`（≥768px 时为 1.4fr + 若干 10rem 列）；`.hs-footer__colophon` 限宽 28em；列标题用 `h2`（已缩到 `--text-sm`），列表自动去掉项目符号。
- **状态**：链接悬停变强调色并出现下划线。
- **响应式**：767.98px 以下单列堆叠。
- **可访问性与键盘**：站点链接组用 `<nav aria-label>`；数据来源组用普通 `div`。
- **动效级别**：L1。
- **组合建议**：打印时 `.hs-footer nav` 被隐藏，普通 `div` 列保留，所以“本页数据”一类需要随纸面保留的信息放在 `div` 里。

## 侧栏（rail）与旁注盒（aside）

- **用途**：`.hs-rail` 是 `.hs-shell` 外壳里的持续导航栏（目录、文档导航）。`.hs-aside` 是一块浅色背景的补充说明盒（前置知识、版本、术语）。
- **何时用（何时不用）**：rail 只用于长文与文档外壳；短文不要为了“看起来完整”加侧栏。`.hs-aside` 放补充信息；与段落一一对应的旁注用 [editorial.md](editorial.md) 的 `.hs-sidenote`。

```html
<div class="hs-shell hs-shell--longform">
  <nav class="hs-rail hs-rail--sticky" aria-label="本文目录">
    <p class="hs-rail__title">目录</p>
    <div class="hs-toc" data-hs="toc">
      <ol>
        <li><a href="#problem">问题</a></li>
        <li><a href="#method">方法</a></li>
      </ol>
    </div>
  </nav>
  <article class="hs-article" data-hs-anchors>
    <aside class="hs-aside">
      <p class="hs-aside__title">前置知识</p>
      <p>会读 Python 函数签名即可。</p>
    </aside>
    <h2 id="problem">问题</h2>
    <p>……</p>
    <h2 id="method">方法</h2>
    <p>……</p>
  </article>
</div>
```

- **类名与属性**：
  - `.hs-rail`：小字号与紧行距；`.hs-rail__title` 是栏标题（不要用全大写字距标签）。
  - `.hs-rail--sticky`：≥1024px 时 sticky 于页头下方，超高时自身滚动（`overscroll-behavior: contain`）。
  - `.hs-rail--toc`：`.hs-shell--docs` 的右侧本页目录；只在 ≥1440px 显示。
  - `.hs-rail--inline`：1023.98px 以下仍然显示（作为普通块排在正文前）；不加时窄屏隐藏。
  - `.hs-rail--inline-only`：≥1024px 隐藏，用于正文里的折叠目录。
  - `.hs-aside` > `.hs-aside__title`：浅色圆角盒，子元素间距 `--space-3`。
- **状态**：无。目录的当前项由 `toc` 处理。
- **响应式**：1023.98px 以下，`.hs-shell` 里除 `.hs-rail--inline` 之外的 rail 全部隐藏，所以必须在正文里放一份 `.hs-toc--inline`（见下）。
- **可访问性与键盘**：rail 用 `<nav aria-label>`；sticky rail 自身可滚动，当前项由脚本滚入可见区。
- **动效级别**：无。
- **组合建议**：rail + `.hs-toc[data-hs="toc"]` + 正文里的 `details.hs-toc--inline.hs-rail--inline-only`，是长文的标准组合（见 `examples/flagship/index.html`）。

## 目录（sticky 与正文内）

- **用途**：让读者看到全文结构、当前位置并跳转。
- **何时用（何时不用）**：三个以上二级标题、需要回查的长文、文档与课程笔记。线性短随笔不需要。

```html
<!-- 侧栏里的 scrollspy 目录 -->
<div class="hs-toc" data-hs="toc">
  <ol>
    <li><a href="#entropy">熵</a>
      <ol><li><a href="#entropy-bound">上界</a></li></ol>
    </li>
    <li><a href="#sampling">采样</a></li>
  </ol>
</div>
<p class="hs-toc__meta">按 <kbd>/</kbd> 或 <kbd>⌘K</kbd> 查找章节与图表</p>

<!-- 正文内的折叠目录：窄屏与短文 -->
<details class="hs-toc hs-toc--inline hs-rail--inline-only">
  <summary>目录</summary>
  <ol>
    <li><a href="#entropy">熵</a></li>
    <li><a href="#sampling">采样</a></li>
  </ol>
</details>
```

- **类名与属性**：
  - `.hs-toc`：`ol` 去掉编号，第一层带左侧细线；嵌套 `ol ol a` 缩进并缩小字号。当前项左边线变强调色，并在线上出现 ✦。
  - `data-hs="toc"`：放在包住链接的元素上（`nav`、`div` 均可）。只处理 `a[href^="#"]` 且目标 id 存在的链接。
  - `.hs-toc__meta`：目录下的小字说明。
  - `.hs-toc--inline`：浅色圆角盒，`summary` 加粗。配 `.hs-rail--inline-only` 时在 ≥1024px 隐藏。
- **状态**：当前项的样式认 `aria-current="true"`、`"location"` 与 `"page"`（多页文档或课程目录里指向整页的链接写 `"page"`，作者自己写，脚本不动它）。脚本只写 `aria-current="true"`，同一时刻最多一个。判定线是“页头高度 + 24px + 视口高度的 18%”；滚到页底时最后一项为当前；在第一节之前（超过半屏）没有当前项。每次变化在 `document` 上派发 `hs:section`，`detail` 为 `{ id, title }`。**页内跳转期间不跟随滚动位置**：点目录链接、在命令菜单里打开本页条目、点回到顶部时，页面平滑滚过中间各节；这段时间每个目录都保持不动——指向目的地的项立刻成为当前项（只变一次、只派发一次 `hs:section`），滚动结束（`scrollend`，且页面确实停在目的地；没有该事件时为最后一次滚动后 300ms，完全没滚动时 500ms）后才恢复按位置判定，目的地即使滚不到判定线（页尾几节）也保持为当前项。跳转途中读者自己滚动（滚轮、触摸、指针、翻页键）则在结束时按位置重判一次。页面上的所有目录（侧栏与抽屉里的）一起冻结、一起恢复，平滑滚动与减少动态下跳转目标均只切换一次当前项。
- **响应式**：rail 在 1023.98px 以下隐藏，正文内的折叠目录接替。
- **可访问性与键盘**：点击目录链接时，脚本 `pushState` 更新地址、滚动（允许动效时平滑）并把焦点移到目标标题（必要时加 `tabindex="-1"`；目标在关闭的 `details` 里时逐层展开），之后 Tab 从目标处继续；位于对话框（抽屉）里的目录先关闭对话框并清掉记下的返回目标，再聚焦标题，所以焦点留在标题上，不会被交回打开抽屉的按钮（指针与键盘两条路径均如此）。没有 JS 时就是普通锚点。
- **动效级别**：L1（颜色；✦ 淡入并从 0.4 倍弹到 1 倍，减少动态（系统或读者设置）时只淡入、不缩放）；平滑滚动受动效设置约束。
- **组合建议**：配 `[data-hs-anchors]`（自动生成标题 id，见 [editorial.md](editorial.md)），再用浮动导航读取 `hs:section`。

## 文档导航树

- **用途**：多页文档、课程、手册的层级导航：哪些页、分在哪一节、当前在哪一页。
- **何时用（何时不用）**：页面多于一屏能列下、需要分节折叠时用。只有几页时用 `.hs-nav` 或 `.hs-toc` 列整页链接（当前页写 `aria-current="page"`）。本页章节交给 `.hs-toc`，不要塞进导航树。不要用 `role="tree"`：这是一组链接，原生 `details` / `summary` 已经提供展开与键盘操作。

```html
<nav class="hs-doctree" aria-label="文档">
  <ul>
    <li><a href="../index.html">概览</a></li>
    <li>
      <details>
        <summary>指南</summary>
        <ul>
          <li><a href="../guide/install.html">安装</a></li>
          <li><a href="../guide/first-page.html">第一页</a></li>
        </ul>
      </details>
    </li>
    <li>
      <details open>
        <summary>组件</summary>
        <ul>
          <li><a href="../components/navigation.html">导航</a></li>
          <li>
            <details open>
              <summary>数据</summary>
              <ul>
                <li><a href="../components/table.html">表格</a></li>
                <li><a href="../components/chart.html" aria-current="page">图表</a></li>
              </ul>
            </details>
          </li>
        </ul>
      </details>
    </li>
  </ul>
</nav>
```

- **类名与属性**：
  - `nav.hs-doctree[aria-label]` > `ul` > `li` > `a`（一页）或 `details` > `summary`（一节）+ `ul`（节里的页与子节）。外观与 `.hs-toc` 共用一套规则：第一层 `ul` 带左侧细线，链接与 `summary` 的边线压在这条线上；每深一层左内边距加大（三层：`--space-4`、`--space-6`、`--space-6 + --space-4`）；各层字号一致（`--text-sm`）。
  - `summary`：中等字重，行尾一个 CSS 画的折角（收起朝右，展开朝下）；包含当前页的那一节标题用强文字色。
  - `a[aria-current="page"]`：与 `.hs-toc` 的当前项相同——强文字色、中等字重、强调色左边线与线上的 ✦。
  - 放进文档外壳时直接加侧栏类：`<nav class="hs-doctree hs-rail hs-rail--sticky" aria-label="文档">`，作为 `.hs-shell--docs` 的第一列。
- **状态**：脚本在加载时打开当前链接外面的每一层 `details`（不动其他分支）；导航树在可滚动的 sticky 侧栏里时，只滚动侧栏本身让当前链接可见，页面不动。之后的展开、收起完全由读者决定。没有 JS 时 `details` 保持 HTML 里写的状态，所以生成页面时最好直接给当前分支写 `open`（如上例），脚本只是补上漏写的。
- **响应式**：链接与节名自动换行（320px 实测不溢出）。在 `.hs-shell` 里作为侧栏时，1023.98px 以下与其他侧栏一样隐藏——加 `hs-rail--inline` 让它排在正文前，或把同一棵树放进 `dialog.hs-drawer`（`data-hs-open` 打开）。
- **可访问性与键盘**：全部原生：Tab 依次经过节名与链接，Enter / Space 展开或收起一节；当前页用 `aria-current="page"`，不只靠颜色。`nav` 写 `aria-label`，与页头 `.hs-nav` 区分。axe（WCAG 2.2 AA）在 1280 / 390 / 320px 夹具上无违规（Chromium 159）。
- **动效级别**：L1（颜色；折角旋转 `--duration-state`，减少动态时不过渡；✦ 同 `.hs-toc`）。
- **组合建议**：`.hs-shell--docs`：左列导航树、中间正文、≥1440px 时右列 `.hs-rail--toc` 放本页目录；页头 `.hs-nav` 放站点一级栏目；文末 `.hs-pager` 接上一页 / 下一页。

## 面包屑

- **用途**：显示当前页在层级中的位置。
- **何时用（何时不用）**：文档、课程、档案这类有层级的站点。单篇随笔不用。

```html
<nav class="hs-breadcrumb" aria-label="位置">
  <ol>
    <li><a href="../../index.html">文档</a></li>
    <li><a href="../index.html">指南</a></li>
    <li><span aria-current="page">安装</span></li>
  </ol>
</nav>
```

- **类名与属性**：`.hs-breadcrumb ol`（flex 换行）；`li + li::before` 生成 `/` 分隔符；`[aria-current="page"]` 用强文字色。
- **状态**：只有当前页。
- **响应式**：自动换行。
- **可访问性与键盘**：`<nav aria-label>` + 有序列表；当前页不链接自身。分隔符由 CSS 生成，不进入文本。
- **动效级别**：L1。
- **组合建议**：放在 `.hs-doc-head` 之前或其中第一行。

## 分页

- **用途**：在列表页、档案页之间翻页。
- **何时用（何时不用）**：条目分布在多页时。单篇文章的前后导航用 `.hs-pager`。

```html
<nav class="hs-pagination" aria-label="分页">
  <span aria-disabled="true">上一页</span>
  <ol>
    <li><a href="index.html" aria-current="page">1</a></li>
    <li><a href="page-2.html">2</a></li>
    <li><a href="page-3.html">3</a></li>
  </ol>
  <a href="page-2.html" rel="next">下一页</a>
</nav>
```

- **类名与属性**：`.hs-pagination`（居中 flex）；`a` 与 `span[aria-disabled]` 都是 2.5rem 的圆形目标；`a[aria-current="page"]` 填充强调色。
- **状态**：当前页 `aria-current="page"`；不可用的“上一页 / 下一页”写成 `span[aria-disabled="true"]`，不要写成没有 `href` 的链接。
- **响应式**：换行。页码多时只列首尾与邻近页。
- **可访问性与键盘**：目标尺寸 2.5rem（满足 2.5.8）；页码用 `tabular-nums`。
- **动效级别**：L1。
- **组合建议**：档案列表 + `.hs-table-count` 一类的总数说明。

## 上一篇 / 下一篇

- **用途**：文末继续阅读的两张链接卡。
- **何时用（何时不用）**：系列文章、课程、文档章节。与正文无关的“推荐阅读”不要伪装成下一篇。

```html
<nav class="hs-pager" aria-label="继续阅读">
  <a href="../lesson-2/index.html" rel="prev"><span class="hs-pager__dir">上一篇</span><span class="hs-pager__title">第 2 讲：梯度</span></a>
  <a href="../lesson-4/index.html" rel="next"><span class="hs-pager__dir">下一篇</span><span class="hs-pager__title">第 4 讲：动量</span></a>
</nav>
```

- **类名与属性**：`.hs-pager`（≥768px 两列）；`a[rel="next"]` 右对齐，单独出现时自动放到右列；`.hs-pager__dir`、`.hs-pager__title`。
- **状态**：悬停时边框变强调色。
- **响应式**：767.98px 以下单列。
- **可访问性与键盘**：方向写在可见文字里（“上一篇 / 下一篇”），不要在标题后追加箭头。
- **动效级别**：L1。
- **组合建议**：放在文章末尾、页脚之前。

## 标签页

- **用途**：同层、互斥、可即时切换的几块内容，例如同一段代码的多种语言、同一配置的多个平台。
- **何时用（何时不用）**：读者一次只需要其中一块时用。需要并排比较时不要用（改用表或 `.hs-split`）；顺序内容不要用（改用步骤）；站点导航不要用。打印时只输出当前面板。

```html
<div class="hs-tabs" data-hs="tabs" data-sync="lang">
  <div role="tablist" aria-label="示例语言">
    <button type="button" role="tab" id="tab-py" aria-controls="panel-py" aria-selected="true" data-value="python">Python</button>
    <button type="button" role="tab" id="tab-js" aria-controls="panel-js" aria-selected="false" data-value="js">JavaScript</button>
  </div>
  <div role="tabpanel" id="panel-py" aria-labelledby="tab-py" tabindex="0"><p>Python 版本……</p></div>
  <div role="tabpanel" id="panel-js" aria-labelledby="tab-js" tabindex="0"><p>JavaScript 版本……</p></div>
</div>
```

- **类名与属性**：
  - `.hs-tabs` + `data-hs="tabs"`（同一元素）。内部必须有 `[role="tablist"]` > `[role="tab"][aria-controls]`，面板 `[role="tabpanel"][id]`。
  - `data-sync="键"`（可选）：同键的所有标签组一起切换，并记住选择（`localStorage` 键 `html-style:tabs:键`）。每个 tab 用 `data-value` 作为同步值，缺省用文字。
  - 指示条：JS 就绪后（`data-hs-ready`）由 `[role="tablist"]::after` 画移动指示条，位置来自 JS 写入的 `--hs-ind-x` 与 `--hs-ind-w`；无 JS 时当前 tab 下画静态短线。
- **状态**：`aria-selected="true|false"`；非当前面板由 JS 设为 `hidden`。初始选中项取第一个 `aria-selected="true"`，否则第一个 tab。**HTML 里不要给面板写 `hidden`**，否则无 JS 读者看不到它们。
- **响应式**：tablist 横向溢出时可滚动（隐藏滚动条）。
- **可访问性与键盘**：单个 tab stop（roving tabindex）；←/→ 循环移动并立即激活，Home/End 到首尾；Tab 离开 tablist 进入当前面板。面板内没有可聚焦元素时保留 `tabindex="0"`。
- **动效级别**：L2（指示条用 `--duration-spring` 与 `--ease-spring` 平移和缩放）。减少动态（系统或页头）时指示条直接跳到当前 tab，不再平移。
- **组合建议**：代码多语言示例（见 [technical.md](technical.md)），平台差异的配置段。需要全部打印时改用连续的小节或手风琴。

## 手风琴

- **用途**：多个可独立折叠的区段：FAQ、补充推导、长清单。
- **何时用（何时不用）**：读者多半只看其中几段时用。主论证、读懂结论所需的内容不要折叠。

```html
<div class="hs-accordion">
  <details name="faq">
    <summary>为什么温度不改变排序？</summary>
    <div class="hs-accordion__body"><p>因为……</p></div>
  </details>
  <details name="faq">
    <summary>T = 0 时怎么办？</summary>
    <div class="hs-accordion__body"><p>……</p></div>
  </details>
</div>
```

- **类名与属性**：`.hs-accordion`（上边线）> `details`（下边线）> `summary`（44px 最小高度，CSS 画的折角箭头）+ `.hs-accordion__body`。同一组 `details` 写相同的 `name` 即为互斥（原生行为），默认不互斥。
- **状态**：`details[open]`；箭头旋转 225°。
- **响应式**：无特殊处理。
- **可访问性与键盘**：原生 `summary`：Enter / Space 切换。查找页内文字（find-in-page）与指向折叠内容的锚点会自动展开（核心脚本处理 `beforematch` 与 `hashchange`）。打印前所有 `details` 被展开，打印后恢复。
- **动效级别**：L2。支持 `::details-content` 与 `interpolate-size` 的浏览器上高度过渡 `--duration-state`；不支持时瞬时展开。减少动态（系统或页头）时高度与箭头都不再过渡，原地展开、收起。
- **组合建议**：FAQ、推导细节、长代码的完整版本。

## 阅读进度

- **用途**：长文的位置提示。
- **何时用（何时不用）**：长文、教程。短页、文档参考页不需要。

```html
<!-- 放在 .hs-header 的最后 -->
<div class="hs-progress" data-hs="progress" aria-hidden="true"></div>
```

- **类名与属性**：`.hs-progress` 绝对定位在页头底边（2px 强调色线，`transform-origin` 在左）。支持 `animation-timeline: scroll()` 的浏览器由 CSS 驱动；不支持时 `data-hs="progress"` 用滚动监听写 `--hs-progress`（0–1）。
- **状态**：无。
- **响应式**：随页头。
- **可访问性与键盘**：纯装饰，`aria-hidden="true"`。
- **动效级别**：L0（跟随滚动，无时长）。
- **组合建议**：与目录一起使用时，进度线是装饰，目录才是位置信息。

## 回到顶部

- **用途**：长页面的快速返回。
- **何时用（何时不用）**：超过三屏的页面。已有浮动导航时不要再放（两者都固定在底部，手机上会互相挤占）。

```html
<button class="hs-back-to-top" type="button" data-hs="back-to-top" data-state="hidden" aria-label="回到顶部">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>
</button>
```

- **类名与属性**：`.hs-back-to-top`（fixed，右下，44px）；`data-state="hidden|visible"`。
- **状态**：滚动超过 1.5 个视口高度时 JS 设为 `visible`；`hidden` 时 `visibility: hidden` 且不可点击。初始写 `data-state="hidden"`，否则无 JS 时它一直显示（这也可以接受）。
- **响应式**：位置随 `--gutter`。
- **可访问性与键盘**：点击后滚到顶部（允许动效时平滑），焦点移到 `main h1`（或 `main`）；滚动途中目录不逐项闪过，到顶后一次清空当前项（见目录的“页内跳转”）。
- **动效级别**：L2（淡入并上移 `--travel-medium`；减少动态时位移为 0）。
- **组合建议**：放在 `</footer>` 之后、`</body>` 之前。

## 命令菜单（⌘K）

- **用途**：在当前页查找章节、图表、公式和常用操作（切换主题、减少动态、打印、复制链接）；页面带站内索引时也能跳到其他页面。
- **何时用（何时不用）**：长文、文档、课程都建议提供。它不是全文搜索：只索引当前页的标题与图注、作者提供的 JSON 条目，以及站内索引里作者列出的页面标题。

```html
<!-- 触发器：通常放在页头工具区（见页头片段；宽屏以下仅显示图标，务必保留 SVG） -->
<button class="hs-command-trigger" type="button" data-hs-command-open aria-keyshortcuts="Control+K Meta+K /">
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
  <span class="hs-command-trigger__label">查找</span><kbd>⌘K</kbd>
</button>

<!-- 可选：追加本页之外的条目（构建时生成） -->
<script type="application/json" data-hs-command-index>
[{ "title": "下载全部数据（CSV）", "group": "本页资源", "hint": "文件", "href": "data.csv", "keywords": "download csv" }]
</script>

<!-- 可选：站内页面索引（一份文件，每页用相对路径引入） -->
<script src="../site-index.js" defer></script>
```

```js
/* site-index.js（经典脚本；href 相对于这个文件所在的目录） */
window.HtmlStyleSiteIndex = {
  base: document.currentScript.src,
  entries: [
    { title: "教程：七步写完 BPE", href: "tutorial/index.html", hint: "教程", keywords: "bpe tokenizer" },
    { title: "第 3 步：合并一对", href: "tutorial/index.html#step-3", group: "教程章节", hint: "小节" }
  ]
};
```

- **类名与属性**：
  - 触发：任何 `[data-hs-command-open]`；快捷键 ⌘K / Ctrl+K 全局可用；`/` 只在页面存在 `[data-hs-command-open]`、焦点不在输入区、且没有打开的对话框时生效。`/` 是单字符快捷键，读者可以关闭它（WCAG 2.1.4）：命令菜单里的“关闭“/”快捷键”（关闭后变成“开启“/”快捷键”），或脚本 `HS.slashShortcut(false)` / `HS.slashShortcut(true)`（不带参数返回是否开启）；状态保存在 `localStorage` 键 `html-style:slash`（关闭时为 `off`），触发器上声明过 `/` 的 `aria-keyshortcuts` 随之增删；⌘K / Ctrl+K 不受影响。`HS.openCommand(触发元素)` 可从脚本打开。
  - 对话框：首次打开时自动生成 `dialog.hs-command`：`.hs-command__field` > `input.hs-command__input[role="combobox"]`；`div.hs-command__list[role="listbox"]`，里面每组一个 `ul.hs-command__section[role="group"]`，组名是组里第一个 `li.hs-command__group[role="presentation"]`，`ul` 用 `aria-labelledby` 指向它；结果项 `li.hs-command__item[role="option"]`（右侧提示 `.hs-command__hint`，匹配文字包在 `mark` 里）；列表之后是无结果时显示的 `p.hs-command__empty`，最后是 `.hs-command__foot`。这是 WAI-ARIA APG 的“分组列表框”结构：选项属于组、组属于列表框，`aria-activedescendant` 照常指向选项。作者自己写的 `dialog.hs-command[data-hs="command"]` 若用 `ul` 做列表框，脚本会换成同属性的 `div`。
  - 索引来源，按此顺序：`main` 里带 id 的 `h2`、`h3`（组“本页章节”）；带 id 的 `figure`、`table`、`.hs-equation`、`.hs-block`（组“图表与公式”）；所有 `script[type="application/json"][data-hs-command-index]` 的数组条目（字段 `title`、`group`、`hint`、`href`、`keywords`）；固定的“操作”组（主题、动效、背景动态、打印、复制本页链接、关闭 / 开启“/”快捷键）；`window.HtmlStyleSiteIndex` 的条目（组缺省为“其他页面”）。索引在每次打开菜单时建立一次，输入时只做筛选。
  - 站内索引的约定：一个经典脚本设置 `window.HtmlStyleSiteIndex = { base: document.currentScript.src, entries: [...] }`。`entries` 的字段 `title`（必填）、`href`（必填，相对于 `base`，也就是索引文件自己的位置，所以同一份文件可以被任意层级的页面引入）、`group`（可选，缺省“其他页面”）、`hint`（可选，右侧提示）、`keywords`（可选，字符串或字符串数组）。直接给一个数组时，`href` 相对于当前页面解析。每个 `href` 用 `new URL(href, base)` 解析；指向当前页面的条目（不论带不带 `#`，`index.html` 与目录视为同一页）不列出——本页的章节已经实时索引；只接受 `http:`、`https:`、`file:`；缺 `title` 或 `href` 的条目跳过。索引在每次打开菜单时读取，所以它的 `<script>` 放在 `hs-navigation.js` 之前或之后都可以。选中后整页跳转到解析出的地址。
  - 复制本页链接：先用异步剪贴板；被拒绝（权限、文档未聚焦）时改用临时选区 + `execCommand('copy')`；两者都失败时打开一个小对话框（`dialog#hs-copy-link.hs-modal`），焦点落在已选中的链接输入框里，提示按 ⌘C / Ctrl+C 复制，Esc 关闭后焦点回到原处。成功播报“已复制本页链接”，失败播报“无法访问剪贴板，链接已选中，请手动复制”。
  - 图、表、公式与推理块的标题：元素自己的 `aria-label` 优先；否则取它**直接子元素**里的 `figcaption`、`caption` 或 `.hs-block__head`（没有直接子元素时才取第一个后代，所以含多个面板的图取外层图注，而不是第一个面板的小标签）；都没有时用 id。标题按读者看到的样子拼出：flex / grid 子项之间、块级子元素之间与 `.hs-label` 之后补一个空格，CSS 生成的引号文字（例如 `.hs-block__name` 的括号）写进标题；按钮、`[hidden]`、`aria-hidden="true"`、`svg`、`.hs-source`、`.hs-noteref`、`.hs-code__actions` 不计入；最多 80 个字符。例如“定义 1（带温度的 softmax）”“图 2 熵随温度单调上升……”“bpe.py 第 13–15 行”。
- **匹配**：查询与标题都先“折叠”：Unicode NFKC（全角 / 半角字母数字与假名、合字、兼容汉字统一）、转小写、去掉空白、标点与格式字符。所以“html style”“HTMLstyle”找到“HTML-Style 指南”，“ＤＸ”与“dx”相同，“交互 实验”找到“交互实验”。只含拉丁字母与数字的查询还按**拼音首字母**匹配中文标题：“dx”找到“动效”，“jhsy”找到“交互实验”，“d3b”找到“第 3 步”；每个汉字的首字母由 `Intl.Collator('zh-Hans-CN-u-co-pinyin')` 与一组边界字符串比较得出，不带字典文件，离线可用。排序：整个标题相同 > 标题前缀 > 标题中的子串（越靠前越好）> 关键词或组名中的子串 > 首字母（整串、前缀、再子串）> 关键词的首字母 > 标题里按顺序出现的各个字母；同分保持索引顺序。高亮按折叠前的原文标出（例如查询“html style”时 `<mark>` 包住“HTML-Style”，首字母匹配时包住对应的汉字）。没有输入时列出本页全部条目与最多 12 个其他页面；输入后按分数取前 50 条。组按各组最好的结果排序，组内按分数，↑/↓ 顺着看到的顺序走。
- **状态**：当前结果 `aria-selected="true"`，输入框用 `aria-activedescendant` 指向它；落到一组的第一项时连组名一起滚入可见区。没有结果时列表框隐藏、输入框 `aria-expanded="false"`，列表下方的段落写“没有匹配“…”的章节或命令。试试更短的词，或按 Esc 清空。”结果数量在 400ms 后写入隐藏的状态区。
- **响应式**：宽度 `min(40rem, 100vw - 2rem)`，距顶 12vh。
- **可访问性与键盘**：焦点始终在输入框；↑/↓ 移动，Enter 打开，Esc 先清空再关闭；单击遮罩关闭（在输入框里拖选文字、松开在遮罩上不会关闭）。打开页内条目时会逐层展开所在的 `details`、更新地址、滚动（途中目录不闪）并聚焦目标；关闭后焦点回到触发器。输入法组字期间照常按当前拼音串筛选（例如组字中的“dx”已经列出“动效”），但 `isComposing` 期间的 Enter、方向键不响应，确认上屏后再选。Chrome 的无障碍树里呈现为 listbox → 带名称的 group → option；axe（WCAG 2.2 AA）对打开的菜单（有结果与无结果两种状态）无违规（Chromium 159，夹具页）。
- **动效级别**：L2（打开时淡入、上移 `--travel-small`、缩放 `--scale-enter`；减少动态（系统或读者设置）时位移与缩放归零，只剩淡入）。
- **组合建议**：给需要被找到的图、表、公式、定义块加 id；这些 id 同时服务交叉引用。

## 搜索框

- **用途**：带图标的圆角输入外壳，常用于表格筛选。
- **何时用（何时不用）**：配合 `data-hs="table"` 的表格筛选，或页面脚本自己实现的筛选。它本身不搜索任何东西；全文查找用命令菜单。

```html
<label class="hs-search">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
  <span class="hs-visually-hidden">按名称筛选</span>
  <input type="search" placeholder="按名称筛选" data-hs-table-filter>
</label>
```

- **类名与属性**：`.hs-search`（44px 高的胶囊，`:focus-within` 时强调色边框与系统焦点环）> `svg`（16px）+ `input`（无边框，占满剩余宽度）。表格筛选所需的 `data-hs-table-filter` 与 `data-hs-table-count` 见 [data.md](data.md)。
- **状态**：`:focus-within`。
- **响应式**：在 `.hs-table-tools` 里最多 22rem 宽。
- **可访问性与键盘**：必须有标签（这里是视觉隐藏的 `span`）；占位文字不能代替标签。表格筛选里 Esc 清空。
- **动效级别**：L1。
- **组合建议**：`.hs-table-tools` > `.hs-search` + `.hs-table-count`。

## 浮动导航

- **用途**：手机上没有侧栏时，在底部显示当前章节并提供查找入口。
- **何时用（何时不用）**：长文在窄屏上的位置提示。宽屏已有 sticky 目录时加 `data-mobile-only`。不要与 `.hs-back-to-top` 同时使用。

```html
<nav class="hs-floatnav" data-hs="floatnav" data-mobile-only aria-label="当前位置">
  <span class="hs-floatnav__current">目录</span>
  <button class="hs-icon-button" type="button" data-hs-command-open aria-label="查找章节">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>
  </button>
  <a class="hs-icon-button" href="#main" aria-label="回到开头">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>
  </a>
</nav>
```

- **类名与属性**：`.hs-floatnav`（fixed，底部居中的胶囊，带模糊背景与浮层阴影）> `.hs-floatnav__current`（单行省略）。`data-hs="floatnav"` 监听 `hs:section`，把当前章节标题写进 `.hs-floatnav__current`；没有当前章节时恢复初始文字。`data-mobile-only` 让它在 ≥1024px 隐藏。
- **状态**：只有文字变化。
- **响应式**：最大宽度 `100vw - 2 * var(--gutter)`。
- **可访问性与键盘**：页面必须同时有 `data-hs="toc"`，否则没有 `hs:section` 事件。当前章节文字会频繁变化，不要给它加 `aria-live`。
- **动效级别**：无。
- **组合建议**：sticky 目录（宽屏）+ 浮动导航（窄屏）+ 命令菜单。

## 跳过链接

- **用途**：键盘与读屏用户跳过页头直达正文。
- **何时用（何时不用）**：每一页都要有，并且是 `<body>` 里的第一个可聚焦元素。

```html
<a class="hs-skip" href="#main">跳到正文</a>
```

- **类名与属性**：`.hs-skip`（fixed，平时上移到视口外，`:focus-visible` 时滑入；`z-index: var(--z-skip)`）。目标是 `<main id="main">`。
- **状态**：`:focus-visible`。
- **响应式**：无。
- **可访问性与键盘**：第一个 Tab 就出现。
- **动效级别**：L2（`translate` 过渡 `--duration-state`；减少动态时直接出现，不滑入）。
- **组合建议**：与模板一致即可。

## 按钮、图标按钮与切换

- **用途**：执行动作（按钮）或切换一个二值状态（切换按钮）。链接负责导航，按钮负责动作，二者不混用。
- **何时用（何时不用）**：`.hs-button` 用于主要和次要动作；`.hs-icon-button` 用于工具栏和浮层里只有图标的动作；切换状态写 `aria-pressed`。真正的开 / 关设置用 [feedback.md](feedback.md) 的 `.hs-switch`；多选过滤用 `.hs-chip`。

```html
<div class="hs-cluster">
  <button class="hs-button" type="button">运行</button>
  <button class="hs-button hs-button--quiet" type="button">重置</button>
  <button class="hs-button hs-button--ghost hs-button--small" type="button">取消</button>
  <button class="hs-button hs-button--quiet" type="button" aria-pressed="false">显示网格</button>
  <button class="hs-button" type="button" aria-busy="true" disabled>保存中</button>
  <a class="hs-button hs-button--quiet" href="data.csv" download>下载 CSV</a>
  <button class="hs-icon-button" type="button" aria-label="放大">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>
  </button>
</div>
```

- **类名与属性**：
  - `.hs-button`：强调色胶囊，最小高度 44px（`--target-comfort`）。变体 `--quiet`（描边）、`--ghost`（透明，缩小水平内边距）、`--small`（2rem 高，`--text-xs`）。组件局部变量 `--hs-btn-bg`、`--hs-btn-fg`、`--hs-btn-border`，只能赋语义 token。
  - `.hs-icon-button`：2.5rem 圆形；图标尺寸 `--icon-md`。
  - `.hs-toggle`：页头切换按钮的修饰类，配合子元素 `[data-show]` 只显示与当前状态对应的图标（见页头）。
  - `.hs-press`（motion 层）：给自定义控件加同样的按压缩放。
- **状态**：悬停加深（`--color-accent-strong`）；按下 `scale: var(--scale-press)`；`:disabled` 或 `aria-disabled="true"` 半透明且不响应悬停；`aria-pressed="true"` 换成 `--color-accent-quiet` 底与强调色边框（图标按钮变强调色）；图标按钮 `:disabled` / `aria-disabled="true"` 同样半透明（`--opacity-disabled`）、`not-allowed` 光标、悬停不变色（例如轮播到头时的上一张 / 下一张）；`aria-busy="true"` 在文字前加旋转圈（`hs-spin`，一圈 `--duration-spin`；它是唯一的进度信号，减少动态时不停转，只把一圈放慢到四倍时长）。
- **响应式**：按钮不换行（`white-space: nowrap`），一组按钮用 `.hs-cluster` 包起来以便换行。
- **可访问性与键盘**：用原生 `<button type="button">`；图标按钮必须有 `aria-label`。切换按钮的标签保持不变，状态只写在 `aria-pressed` 上。忙碌时同时设 `disabled` 或 `aria-disabled`，防止重复提交。
- **动效级别**：L1（`--duration-fast` 的颜色过渡，`--duration-feedback` 的按压缩放；减少动态时 `--scale-press` 变为 1）。
- **组合建议**：一个区域最多一个实心主按钮，其余用 `--quiet` 或 `--ghost`。不要在按钮文字后追加“→”。

---

## 未实现 / 组合方式

| 需求 | 现状 | 组合方式 |
|---|---|---|
| 全站全文搜索 | 未实现；`window.HtmlStyleSiteIndex` 只提供作者列出的页面与小节标题，不搜正文 | 构建时把需要被找到的小节也写进站内索引（`title` + `href#id` + `keywords`）；全文检索需要页面之外的索引与脚本 |
| 下拉菜单 / menu button | 未实现 | 导航用 `<details>` 披露或抽屉；不要为站点导航使用 `role="menu"` |
| 上一节 / 下一节键盘快捷键 | 未实现 | 用命令菜单或目录；不要新增单字符快捷键 |
| 吸顶的小节标题 | 未实现 | 页面级 `position: sticky; top: var(--scroll-offset)`，并确认不遮挡获得焦点的元素 |
| 导航树自动标出当前页 | 未实现；`aria-current="page"` 由作者或生成脚本写 | 生成页面时按页面路径写入；同一份导航树片段要在多页共用时，在页面脚本里比较 `a.href` 与 `location.href` 后加上 |
| 窄屏下的文档导航树 | 侧栏在 1023.98px 以下隐藏，脚本不会把导航树复制进站点菜单 | 给导航树加 `hs-rail--inline`，或在页面里再放一份进 `dialog.hs-drawer` 并用 `data-hs-open` 打开 |

## 实现现状与注意事项

- **目录**：`.hs-toc` 的当前项样式认 `aria-current="true"`、`"location"`、`"page"`；scrollspy 只写 `"true"`，不碰作者写的 `"page"`。页内跳转（目录链接、命令菜单的本页条目、回到顶部）期间所有目录冻结，目的地立刻成为当前项，滚动结束后恢复；判定“结束”要求页面停在跳转的目的地（`scrollIntoView` 的落点，含 `scroll-padding-top` 与 `scroll-margin-top`），因为跳转开始时已在进行的滚动（读者自己的滚动、被跳转打断的平滑滚动）结束时也会派发自己的 `scrollend`，常常早于跳转本身（实测：打断一段平滑滚动时，`scrollend` 在页面才滚到 82px 处就到达）。目的地在跳转途中因布局变化而移动时，按最后一次滚动后 300ms 结束。读者在跳转途中自己滚动时，结束后按实际位置重判，这期间的变化就是读者滚过的各节。
- **窄屏站点菜单**：抽屉在第一次打开时才生成，链接在那一刻从 `.hs-nav` 复制；之后页面脚本再改 `.hs-nav`（增删链接、改 `aria-current`）不会同步到已生成的抽屉。菜单按钮只在 `.hs-header` 里有 `.hs-nav` 时生成；页面没有 `.hs-header__tools` 时脚本补一个。479.98px 以下隐藏页头环境开关的规则只在菜单按钮存在时生效（`:has(> .hs-nav-toggle)`），所以没有加载 `hs-navigation.js` 的页面仍保留页头里的环境开关。
- **没有脚本时的页头**：换行显示 `.hs-nav` 的规则同时要求 `@media (scripting: none)` 与 `:root:not(.hs-js)`。只用 `:root:not(.hs-js)` 会让开着脚本的读者看到页头先变高、再收起：实测在 4 倍、6 倍 CPU 降速下，tutorial、interaction-lab、stress 的首次绘制早于 `hs-js` 写入（例如 stress 4×：首绘 256ms，`hs-js` 372ms）。代价是：脚本开着但没有加载成功（路径写错）时，767.98px 以下没有站点链接，也没有菜单按钮。
- **命令菜单的匹配**：NFKC 不处理简繁（“動效”找不到“动效”）。拼音首字母只取 ICU 给每个汉字的一个读音：多音字按它的主读音（“长度”是 zd，不是 cd；“银行”是 yx，不是 yh）；不支持全拼与模糊音；ICU 拼音数据里没有读音的字（扩展区、新近收录的字，如 U+3400、U+20000、U+9FFF）一律算作 z。首字母的边界字符串优先用 ICU 拼音排序里自带的字母分界（U+FDD0 + 字母），不可用时改用各字母的第一个汉字；两套都先用 23 个常用字自检，自检不过或浏览器没有拼音排序时，不做首字母匹配，其余匹配照常。组字中的查询按当前输入框里的拼音串筛选（输入法若在音节间插入空格或撇号，会被当作标点去掉）。
- **站内索引**：`base` 取自 `document.currentScript.src`，所以索引必须是外部经典脚本；内联或导出成单文件时 `src` 为空，`href` 改为相对页面解析，路径通常就不对了。索引只在打开菜单时读取，结果不做跨页去重；同一页面被列多次就显示多次。
- **文档导航树**：脚本只在加载时打开当前分支一次；三层以内有缩进，更深的层级与第三层对齐。
- 打印时，`button:not(.hs-thumb)`、`.hs-rail`、`.hs-header`、`.hs-footer nav`、`.hs-back-to-top`、`.hs-floatnav`、`.hs-command`，以及所有 `dialog` 与 `[popover]`（开着的也一样）全部隐藏；站点抽屉与菜单按钮因此不会印出。被 JS 设为 `hidden` 的标签页面板不会打印。
- 已验证的范围：以上结论在无头 Chromium（Playwright）经 `scripts/run_browser.mjs` 与 `tests/audit.mjs --only dismiss` 验证；Safari / Firefox、读屏软件、真机触屏未覆盖。
