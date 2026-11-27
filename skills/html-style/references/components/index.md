# 组件索引

## 什么时候读这份文件

要找“有没有现成的组件做这件事、它叫什么、类名和 hook 是什么、哪个示例用过、文档在哪一节”时读。这是路由表：每行一句用途，细节（结构、状态、响应式、可访问性、动效级别）在各族文档里。表中“小节”一栏是该族文档里的标题原文，在文件中搜索即可定位（中文标题的锚点因渲染器而异，所以不给 `#` 链接）。

- 加载方式：所有页面引入 `assets/css/html-style.css` 与 `assets/js/html-style.js`（核心），再按需加模块 `hs-navigation.js`、`hs-reading.js`、`hs-motion.js`、`hs-data.js`、`hs-code.js`、`hs-media.js`、`hs-feedback.js`、`hs-spatial.js`（经典 `defer` 脚本）。交由 `scripts/build.mjs` 构建的源文件复制 `assets/templates/page.src.html`（用 `html-style:assets/...` 前缀）；直接静态打开的 HTML 复制 `assets/templates/page.html`。
- 挂载方式：`data-hs="名称"` 在页面就绪时按元素初始化一次，成功后带 `data-hs-ready`；同一元素可写多个名称（`data-hs="carousel lightbox"`）。页面脚本在 `document` 的 `hs:ready` 事件里调用 `HtmlStyle.*` API。
- “实例”列写示例页中真实用到它的页面：flagship（温度）、essay（把论文读成地图）、paper-notes（Adam）、tutorial（BPE）、review（html-style 自身的复盘）、motion-lab、interaction-lab（il）；压力测试页 `examples/stress/` 不计入。“无”表示已实现但还没有示例使用。
- 组合关系见 [Pattern 索引](../patterns.md)，页面构图见 [场景索引](../layouts.md)，状态、按键与焦点见 [交互系统](../interaction.md)，运动见 [动效系统](../motion.md)。文末列出项目需求里有、但**没有实现**的组件及其最接近的组合。

---

## 1. 页面与导航 · [navigation.md](navigation.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 页面骨架 Page template | `assets/templates/page.src.html`（构建源）、`assets/templates/page.html`（静态 HTML） | boot 脚本、页头、页脚、回到顶部俱全的空页 | 全部 | （模板文件，见 navigation.md「加载」） |
| 页头 Header · 品牌 Brand · 导航条 Navbar | `.hs-header` `.hs-brand` `.hs-nav` `.hs-header__tools` | sticky 页头、✦ 品牌、主导航（`aria-current="page"`，767.98px 以下自动收进站点菜单抽屉）、工具按钮 | 全部 | 页头、导航条与品牌 |
| 主题 / 动效 / 背景动态开关 Toggles | `[data-hs-theme-toggle]` `[data-hs-motion-toggle]` `[data-hs-ambient-toggle]` `.hs-toggle` | 跟随系统 → 浅 → 深；减少动态；暂停 L5 背景动态 | 全部（背景动态：motion-lab） | 页头、导航条与品牌 |
| 页脚 Footer | `.hs-footer` `.hs-footer__colophon` | 制作说明、本页数据、站点链接 | 全部 | 页脚 |
| 跳过链接 Skip link | `.hs-skip` | 第一个 Tab 跳到 `main` | 全部 | 跳过链接 |
| 阅读进度 Reading progress | `.hs-progress[data-hs="progress"]` | 页头底边的进度线（装饰） | 全部 | 阅读进度 |
| 页面外壳 Shell | `.hs-shell--longform`、`.hs-shell--docs` | 带持续导航栏的页面（L2 / L5） | longform：flagship、paper-notes、tutorial、两个 lab、review；docs：无 | [layout.md](../design/layout.md)「外壳：带持续导航的页面」 |
| 侧栏 Rail · 旁注盒 Aside | `.hs-rail`（`--sticky` `--toc` `--inline` `--inline-only`）、`.hs-aside` | 外壳里的目录栏；浅色补充说明盒 | rail：同上；aside：无 | 侧栏（rail）与旁注盒（aside） |
| 目录 TOC（sticky / 正文内） | `.hs-toc[data-hs="toc"]`、`details.hs-toc.hs-toc--inline` | scrollspy 唯一当前项；窄屏折叠目录 | flagship、paper-notes、tutorial、两个 lab、review | 目录（sticky 与正文内） |
| 文档导航树 Docs tree | `nav.hs-doctree` | 多页文档 / 课程的层级导航，加载时自动展开当前页分支 | 无 | 文档导航树 |
| 浮动导航 Floating nav | `.hs-floatnav[data-hs="floatnav"]` | 窄屏底部胶囊显示当前章节 | il | 浮动导航 |
| 回到顶部 Back to top | `.hs-back-to-top[data-hs="back-to-top"]` | 滚过 1.5 屏后出现，焦点回到 `h1` | 全部 | 回到顶部 |
| 面包屑 Breadcrumb | `nav.hs-breadcrumb` | 层级位置 | il | 面包屑 |
| 分页 Pagination | `nav.hs-pagination` | 列表页码 | il | 分页 |
| 上一篇 / 下一篇 Pager | `nav.hs-pager` + `a[rel]` | 文末继续阅读的两张链接卡 | essay、flagship、paper-notes、tutorial、review | 上一篇 / 下一篇 |
| 命令菜单 Command menu（⌘K） | `[data-hs-command-open]` → `dialog.hs-command`；`script[data-hs-command-index]`、`window.HtmlStyleSiteIndex`、`HS.slashShortcut` | 查找本页章节、图表、公式、常用操作及可选站内页面索引 | 全部（页头触发器） | 命令菜单（⌘K） |
| 搜索框 Search field | `.hs-search` | 带图标的输入外壳，配合表格筛选 | tutorial、il | 搜索框 |
| 标签页 Tabs | `.hs-tabs[data-hs="tabs"]`（`data-sync`） | 同层互斥面板，同键的组一起切换 | il、motion-lab | 标签页 |
| 手风琴 Accordion | `.hs-accordion > details`（`name` 互斥） | 可独立折叠的区段：FAQ、补充推导 | tutorial、两个 lab、review | 手风琴 |
| 按钮 Button · 图标按钮 Icon button · 切换按钮 Toggle button | `.hs-button`（`--quiet` `--ghost` `--small`）、`.hs-icon-button`、`[aria-pressed]` | 全站共用的动作与二值切换 | `.hs-icon-button`：全部（页头）；`.hs-button`：tutorial、两个 lab、review | 按钮、图标按钮与切换 |

## 2. 编辑与阅读 · [editorial.md](editorial.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 文首 Doc head | `.hs-doc-head` `.hs-kicker` `.hs-title`（`--display`）`.hs-dek` `dl.hs-meta` | 栏目、标题、导语、元信息（不用点分字符串） | 全部（`.hs-kicker`、`.hs-dek`）；`.hs-doc-head`：tutorial、review | 文首（栏目 / 标题 / 展示标题 / 导语 / 元信息） |
| 导语段 Lead · 衬线声部 Serif voice | `.hs-lead`（`--serif`）、`[data-voice="serif"]` | 第一段放大；整篇随笔改用衬线 | flagship、il（lead）；essay（serif） | 导语段与衬线声音 |
| 首字下沉 Drop cap | `.hs-dropcap` | 3 行 `initial-letter` | essay | 首字下沉 |
| 标题锚点 Heading anchors · 编号章节 Numbered sections | `[data-hs-anchors]` → `.hs-anchor`；`[data-numbered]` `[data-unnumbered]` | 自动 id 与 # 链接；1、1.1 计数 | 全部（anchors）；flagship、paper-notes（numbered） | 标题、锚点与编号章节 |
| 章节头 Section head | `.hs-section-head` `.hs-section-head__summary` | 标题 + 一句概要 | 无 | 章节头 |
| 引语 Quote · 摘句 Pull quote · 题词 Epigraph | `figure.hs-quote`、`.hs-pullquote`、`.hs-epigraph` | 块引语；只用真实引语的大号摘句；章首短引 | essay（摘句、题词） | 引语、摘句与题词 |
| 列表 Lists | `.hs-list-plain` `.hs-checklist` `.hs-deflist`（`--inline`） | 无符号列表、清单、定义列表 | tutorial（deflist） | 列表 |
| 分隔 Rule · 星号分节 Asterism | `hr`、`hr.hs-asterism` | 细线 / ✦ 分节 | essay | 分隔与星号分节 |
| 图与图注 Figure | `.hs-figure`（`--wide` `--full` `--margin`）`.hs-figure__frame` `.hs-label` `.hs-source` | 图号、说明、出处同在图注里 | essay、flagship、paper-notes、tutorial、review、il | 图、图注、编号与出处 |
| 多面板图 Panels | `.hs-panels` `.hs-panel` `.hs-panel__tag` | (a)(b)(c) 小图并列 | flagship、paper-notes | 多面板图 |
| 版面 Plate（纸面 / 发光板） | `.hs-plate`（`--lit` `--outline` `--flush` `--wide` `--full`）`.hs-plate__head` `__title` `__hint` | 纸面 = 静态证据；发光板 = 可操作的仪器 | flagship、paper-notes、tutorial、两个 lab、review | 版面（plate）：纸面、夜色、描边、无边距 |
| 边注 Sidenote · 页边说明 Margin note | `.hs-annotated` + `.hs-sidenote[data-n]` / `.hs-margin`、`.hs-noteref` | ≥1200px 进边栏通道，以下落到段后 | essay、flagship、paper-notes、tutorial、il | 边注、页边说明与 `.hs-annotated` |
| 脚注 Footnotes | `.hs-noteref` `.hs-footnotes` `.hs-backref` | 点击预览，无 JS 时跳转 | essay、paper-notes | 脚注 |
| 引用与参考文献 Citations · Bibliography | `.hs-cite`（`--author`）`.hs-bibliography` `.hs-ref__title` | 方括号编号，点击预览 | essay、flagship、paper-notes、tutorial、review（参考文献） | 引用与参考文献 |
| 提示框 Callout | `.hs-callout[data-kind]`（`--quiet`） | info / tip / success / warning / danger / key | flagship、paper-notes、tutorial、il、review | 提示框（callout） |
| 摘要 Abstract | `.hs-abstract` `.hs-abstract__label` | 语境—内容—结论一段 | paper-notes | 摘要 |
| 结论先行小结 Executive summary | `.hs-summary` | 首屏编号要点，常装论证主线 | flagship、paper-notes | 结论先行小结（executive summary） |
| 主张强度标签 Claim label | `.hs-claim[data-claim="fact\|measured\|cited\|inferred\|speculation"]` | 事实 / 实测 / 引述 / 推断 / 推测 | essay、flagship、paper-notes、tutorial、review、il | 主张强度标签 |
| 颜色键 Colour key（句中图例） | `.hs-key[data-series]` + `data-hs-target`（祖先 `data-hs="keys"`） | 句子里指向图中系列，悬停 / 聚焦联动 | essay（联动）；flagship、motion-lab（仅颜色点） | 颜色键（句中图例） |
| 术语与定义回看 Term · Definition preview | `dfn`、`.hs-term[data-hs-def]` | 点击预览定义块 | 无 | 术语与定义回看 |

## 3. 研究与学术 · [research.md](research.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 推理块 Reasoning block | `.hs-block[data-kind]` `.hs-block__head` `__kind` `__name` `__body` `__foot` | 17 种角色共用一套结构，可编号、可链接、进命令菜单 | flagship、paper-notes、review | 推理块语法：`.hs-block[data-kind]` |
| 研究问题 Research question · 问题集 | `data-kind="question"`、`ol.hs-rq-list` | 大号衬线问句；Q1、Q2 编号 | paper-notes（问题集） | 研究问题（question）与问题集（`.hs-rq-list`） |
| 动机 Motivation | `data-kind="motivation"` | 无框弱色标签 | 无 | 动机（motivation） |
| 假设 Hypothesis | `data-kind="hypothesis"` | 警示色虚线框表示未检验 | 无 | 假设（hypothesis） |
| 关键洞见 Insight | `data-kind="insight"` | 玫瑰色竖条 + 浅玫瑰底 | flagship、paper-notes | 关键洞见（insight） |
| 方法 Method | `data-kind="method"` | 白底细框 | flagship | 方法（method） |
| 定义 Definition · 假定 Assumption | `data-kind="definition"`、`"assumption"` | 白底细框；假定用信息色标签 | flagship、paper-notes（definition） | 定义（definition）与假定（assumption） |
| 定理 · 引理 · 推论 · 命题 Theorem family | `data-kind="theorem\|lemma\|corollary\|proposition"` | 白底 + 强调色竖条 | flagship（proposition） | 定理、引理、推论、命题（theorem / lemma / corollary / proposition） |
| 证明 Proof | `data-kind="proof"` | 无框左线，末尾 ∎ | flagship | 证明（proof） |
| 例题 Example · 反例 Counterexample | `data-kind="example"`、`"counterexample"` | 成功色 / 危险色浅底 | paper-notes | 例题（example）与反例（counterexample） |
| 局限 Limitation · 失效情形 Failure | `data-kind="limitation"`、`"failure"` | 警示色 / 危险色浅底 | flagship、paper-notes、review | 局限（limitation）与失效情形（failure） |
| 案例 Case | `data-kind="case"`、`.hs-case` | 白底；≥1024px 元信息 + 正文两栏 | review | 案例（case）与两栏案例 `.hs-case` |
| 字段槽 Slots | `dl.hs-slots` | 块内“预测 / 放弃条件”等 3–6 个字段 | essay、flagship、paper-notes | 字段槽 `.hs-slots` |
| 公式 Equation · 记号表 Notation table | `.hs-equation` `__num` `__note` `__body`、`table.hs-notation` | 编号可锚定、自身横滚的公式；集中定义符号 | flagship、paper-notes（记号表） | 公式、编号与记号表 |
| 推导 Derivation | `ol.hs-derivation` `__expr` `__why` | 每行表达式 + 理由 | flagship、paper-notes | 推导 |
| 算法 Algorithm（伪代码） | `figure.hs-algorithm` `__io`、`.kw` `.cm`、`li[data-indent]` | 带行号与输入输出的伪代码 | paper-notes | 算法（伪代码） |
| 实验设置卡 Setup card | `dl.hs-setup`（`dd[data-missing]`、`div[data-wide]`） | 实验条件集中成卡，缺项写“缺失” | flagship、paper-notes | 实验设置卡 |
| 结果表 · 消融表 · 差值 · 区间 | `table.hs-results`（`td[data-best]` `tr[data-base]` `tr[data-group-start]`）、`table.hs-ablation`（`td[data-changed]`）、`.hs-delta[data-sign]`、`.hs-ci` | 最优、基线、改动项、正负、区间 | flagship、paper-notes | 结果表、消融表、差值与区间 |
| 对照 Versus | `.hs-versus` `__row` `__head` | 两种方法在同一组维度上的文字对照 | 无 | 对照（`.hs-versus`） |
| 多面板科学图 Multi-panel figure | `.hs-panels`（editorial 族） | 共享尺度与图例的 (a)(b)(c) | flagship、paper-notes | 多面板科学图 |

## 4. 技术与工程 · [technical.md](technical.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 代码块 Code block | `figure.hs-code`（`data-lines` `data-start` `data-mark` `data-wrap` `data-max` `data-lang`）`.hs-code__head` | 文件名、语言、行号、标记行、差异、软换行、限高 | essay、flagship、paper-notes、tutorial | 代码块 |
| 复制按钮 Copy button | `button.hs-copy[data-hs-copy]`、源上的 `data-copy` | 复制后原位显示“已复制”，失败时选中文本 | essay、flagship、paper-notes、tutorial、motion-lab、review | 复制按钮 |
| 行内代码 · 按键 Inline code · Keys | `code`、`kbd`、`samp` | 浅底等宽 / 键帽 | 全部 | 行内代码与按键 |
| 语法记号 Syntax tokens | `.tok-k` `-s` `-c` `-n` `-f` `-t` `-o` `-p` `-v` `-a` `-err` | 由 `hs-code.js` 生成或手写，每个记号 ≥5.4:1 | 代码块所在页面（生成） | 语法记号类 |
| 终端 Terminal | `figure.hs-terminal`、`.hs-prompt` `.hs-cmd` `.hs-out` `.hs-err` `.hs-ok` | 夜色的机器输出，复制只取 `$ ` 行 | flagship、paper-notes、tutorial、review | 终端 |
| 执行输出 Output | `.hs-output` `.hs-output__label` | 紧跟代码块的运行结果 | tutorial | 执行输出 |
| 文件树 File tree | `.hs-tree`、`[data-type="dir"]` `[data-state="new\|changed"]` `.hs-tree__note` | 带连线的目录结构 | flagship、paper-notes、tutorial、review | 文件树 |
| API 参考 API entry | `.hs-api` `.hs-api__sig` `.hs-api__badges` | 签名 + 徽章 + 参数表 | tutorial | API 参考 |
| 参数表 Parameter table | `table.hs-params` `.hs-type` `.hs-default` `.hs-required` | 名称、类型、默认值、必填 | tutorial | 参数表 |
| 步骤 Steps · 检查点 Checkpoint | `ol.hs-steps`（`li[data-state="done"]` `li[aria-current="step"]`）、`.hs-checkpoint` | 边读边做的编号步骤；“此时应该看到……” | tutorial、review | 步骤与检查点 |
| 调试示例 Debug example | `.hs-debug` `section[data-part="symptom\|cause\|fix"]` | 症状 → 原因 → 修复 | tutorial | 调试示例：症状 → 原因 → 修复 |
| 图元 Diagram primitives | `.hs-diagram`、`.dg-node`（`--accent` `--muted` `--data`）`.dg-edge`（`--accent` `--dashed` `--flow`）`.dg-arrow` `.dg-group` | 手写或构建期生成的架构图、流程图、工作流 | motion-lab | 图元：架构图、流程图、工作流（`.dg-*`） |
| 配置说明 Config（组合） | 标签页 + 代码块 + 参数表 | 同一配置的多平台写法 | il（标签页同步） | 配置说明（组合） |
| 技术说明 Technical note | `.hs-callout[data-kind="info"]` | 实现细节、版本差异 | flagship、paper-notes、tutorial、il、review | 技术说明 |

## 5. 数据与报告 · [data.md](data.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| KPI 带 KPI strip · KPI 卡 | `.hs-kpis`（`--hs-kpi-count`）`.hs-kpi`（`[data-emphasis]`、`--card`） | 结论之后的少数关键量：值、单位、分母 | flagship、review | KPI 带与 KPI 卡 |
| 指标网格 Metric grid（组合） | `.hs-grid` + `.hs-kpi--card` | 仪表盘里的多行指标 | 无 | 指标网格（组合） |
| 占比条 Stat bar | `.hs-statbar` `__row` `__track` `__fill`（`--hs-value`） | 行内比例条 | review | 占比条 |
| 仪表 · 进度 Meter · Progress | `meter.hs-meter`、`progress.hs-meter` | 原生元素换皮 | review | 仪表与进度 |
| 数据表 Data table | `.hs-table-wrap`（`[data-max]`）`table.hs-table`（`--dense` `--plate` `--freeze`）`.hs-num` `[data-align="decimal"]` | 横滚、粘性表头、冻结首列、数值右对齐与小数点对齐 | flagship、paper-notes、tutorial、两个 lab、review | 数据表 |
| 表格排序与筛选 Sort · Filter | `data-hs="table"`、`th[data-sort]`、`[data-hs-table-filter]` `[data-hs-table-count]` `[data-hs-table-scope]` `[data-hs-table-url]` `::highlight(hs-match)` | 列头排序、整行筛选、匹配高亮、计数、空状态、查询同步网址 | tutorial、il、review | 数据表 |
| 比较矩阵 Comparison matrix | `table.hs-matrix` `.hs-yes` `.hs-no` `.hs-partial` | 是 / 否 / 部分 | flagship | 比较矩阵 |
| 时间线 Timeline | `ol.hs-timeline`（`--dated`）`li[data-major]` `li[aria-current]` | 纵向事件列，日期可占左栏 | flagship、review | 时间线 |
| 图表 Chart | `.hs-chart` `__canvas`（`--scroll`）`__readout`、`HS.chart(el, spec)` | 线、面积、区间、误差条、柱（分组 / 堆叠）、散点、热力；键盘读数；自动数据表 | motion-lab | 图表容器与 `HS.chart` |
| SVG 图表词汇 Chart vocabulary | `.ch-grid` `.ch-axis` `.ch-line` `.ch-err` `.ch-bar` `.ch-dot` `.ch-s1…5` `.ch-context` `.ch-rule` `.ch-annot` … | 手写或构建期 SVG 与 `HS.chart` 共用的类 | flagship、paper-notes、tutorial（构建期 SVG）；motion-lab、review | SVG 图表词汇（`.ch-*`） |
| 图例与色阶 Legend · Ramps | `.hs-legend` `.hs-swatch`（`--line` `--dot`）`.hs-legend--seq` `.hs-legend__ramp`（`--div`） | 分类、顺序、发散色阶 | il | 图例与色阶 |
| 热力图 Heatmap | `HS.chart({ type: 'heatmap' })`、`.hm-cell` `.hm-1…7` `.hm-none` | 7 级顺序色阶 | review（`.hm-cell` SVG）；`HS.chart`：无 | 热力图 |
| 散点 Scatter | `HS.chart({ type: 'scatter' })`、`.ch-dot` | — | 无 | 散点 |
| 数据标注 Annotation | `.ch-annot` `.ch-annot-text` `.ch-marker` `.ch-rule`、HTML `.hs-annot` | 注释直接写在图上 | flagship、paper-notes、tutorial、motion-lab（SVG）、review | 数据标注 |
| 洞见句 Insight sentence | `.hs-insight` `__figure` `__text` `__basis` | 一个数字锚定一句结论 | review | 洞见句 |
| 仪表盘面板 Dashboard panels | `.hs-dash` `.hs-dash__panel[data-span]` | 12 列不等跨度的面板 | review | 仪表盘面板 |
| 参数模型 Explorable model | `HS.explorable(el, { compute, render })`、`[data-hs-out]` `[data-hs-model]` `[data-hs-preset]` `[data-hs-reset]` `[data-hs-roll]` `.hs-var[data-hs-scrub]` | 一个模型驱动读数、KPI、正文数字与图 | flagship、tutorial、review、il | 参数模型：`HS.explorable` 与 `data-hs-out` |
| 滑杆填充 Range fill | `.hs-range` `--hs-fill`、`HS.rangeFill(input)` | 加载 `hs-data.js` 自动同步所有 `.hs-range` 轨道填充 | （脚本 API） | 滑杆填充：`HS.rangeFill` |
| KPI 适配 · 小数点对齐 | `HS.fitKpis(scope)`、`HS.alignDecimals(scope)` | KPI 数值过长自动缩放字号与宽轨；表格 `[data-align="decimal"]` 对齐小数点 | （脚本 API） | KPI 带与 KPI 卡 · 数据表 |
| 数字格式 Number format | `HS.format(value, spec)` | `int`、`pct`、`pct1…9`、`0.00`、`sci` | （脚本 API） | 数字格式：`HS.format(value, spec)` |

## 6. 媒体 · [media.md](media.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 封面 Cover | `.hs-cover`（`--split` `--type` `--image`）`.hs-cover__text` `.hs-cover__media` | 用最有代表性的对象开场 | flagship、两个 lab（split） | 封面 |
| 媒体容器 Media frame | `.hs-media`（`data-ratio` `data-fit` `--hs-ratio` `data-hs="media"`）`.hs-media__badge` `.hs-media__play` | 固定比例，裁切或完整显示；海报 + 播放 → 原生视频 | motion-lab | 媒体容器 |
| 图集与主图 Gallery | `.hs-gallery` `figure[data-feature]` `.hs-thumb` | 自动列数，首图可占 2×2 | il | 图集与主图 |
| 瀑布流 Masonry | `.hs-masonry`（`--hs-columns`） | 顺序无关的图片集合 | review | 瀑布流 |
| 轮播 Carousel | `.hs-carousel[data-hs="carousel"]` `__track` `__nav` `__status`、`[data-hs-prev]` `[data-hs-next]` | 滚动吸附 + 按钮 + “n / N”，从不自动播放 | il、review | 轮播 |
| 满版图 Full-bleed media | `figure.hs-fullmedia.hs-lane-full` | 最高 86vh，图注两侧留 `--gutter` | review | 满版图 |
| 图像时间线 Image timeline | `ol.hs-vtimeline` | 横向滚动的阶段图 | 无 | 图像时间线 |
| 海报 Poster | `.hs-poster` `__big` `__caption` | 巨号数字 / 词 + 衬线说明 | review | 海报 |
| 前后对比 Before / after | `.hs-compare-media[data-hs="compare"]` `__top` `__divider` `__tag` | 原生滑杆驱动的分界线 | il、review | 前后对比 |
| 图上热点 Hotspots | `.hs-hotspots[data-hs="hotspots"]`、`.hs-hotspot`（`--x` `--y`）、`ol.hs-hotspot-list` | 编号点与列表一一对应 | il | 图上热点（图像注释） |
| 视频 Video | `.hs-media > video[controls]` + `track`，或海报版 `.hs-media[data-hs="media"]` + `script[type="text/vtt"]` | 本地文件、海报帧、字幕（支持离线内联 WebVTT） | motion-lab（海报版） | 视频 |
| 音频 Audio | `figure.hs-audio` `__head` `__title` `__meta` `__transcript` | 本地原生播放器 + 文字稿 | 无 | 音频 |
| 放大查看 Lightbox | 作用域 `data-hs="lightbox"` 内的 `.hs-thumb` / `[data-hs-lightbox]` → `dialog.hs-lightbox` | 全屏查看、切换、缩放、滑动 | flagship、il、motion-lab、review | 放大查看（lightbox） |

## 7. 控件与反馈 · [feedback.md](feedback.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 字段 Field · 输入框 Input · 下拉 Select · 多行 Textarea | `.hs-field` `__label` `__hint` `__error` `__success`、`.hs-input` `.hs-select` `.hs-textarea` | 标签、提示、错误成组；44px 控件 | tutorial、两个 lab、review | 字段、输入框、下拉框与多行文本 |
| 复选 Checkbox · 单选 Radio | `label.hs-check > input` | 原生控件 + 强调色 | tutorial、il | 复选与单选 |
| 开关 Switch | `input.hs-switch[role="switch"]`、`.hs-switch-row` | 立即生效的开 / 关 | 两个 lab | 开关 |
| 滑杆 Slider | `.hs-slider` `.hs-range`（`--hs-fill`）`output` `.hs-range__ticks` | 连续数值 + 实时读数 | flagship、tutorial、两个 lab | 滑杆（实时数值与刻度） |
| 数字步进器 Number stepper | `.hs-stepper[data-hs="stepper"] > input.hs-input[type="number"]` | 精确整数，脚本自动生成 44px − / + 按钮 | il | 数字步进器 |
| 分段控件 Segmented control | `.hs-segmented > label > input[type="radio"] + span` | 2–5 个互斥选项 | essay、两个 lab | 分段控件 |
| 芯片 Chip · 筛选 Filter chips | `.hs-chip[aria-pressed]` `.hs-chip__count`、`[data-hs="filter"]` `[data-hs-filter-count]` | 可切换标签；多选“或”筛选与单组分面计数 | 芯片：flagship、paper-notes、tutorial、两个 lab、review；筛选：il | 芯片与筛选 |
| 徽章 Badge | `.hs-badge[data-tone]` | 版本、状态、模块名 | paper-notes、tutorial、il、review | 徽章 |
| 提示文字 Tooltip | `[data-hs-tooltip]` + `data-hs="tooltips"` → `.hs-tooltip` | 一句话补充（悬停 / 聚焦） | il | 提示文字（tooltip） |
| 浮层 Popover | `.hs-popover[popover]` `__title` `__close` | 非模态说明面板（`popovertarget` 自动 CSS 锚点定位）；阅读预览用它 | 两个 lab | 浮层（popover） |
| 模态对话框 Modal dialog | `dialog.hs-modal` + `[data-hs-open]` `[data-hs-close]`（`data-light-dismiss`） | 必须先处理的任务 | il | 模态对话框 |
| 抽屉 Drawer | `dialog.hs-drawer`（`data-side="start"`） | 侧边面板，点外部关闭 | il | 抽屉 |
| 通知 Toast · 撤销 Undo | `HS.toast()`（`data-tone="info\|success\|warning\|danger"`、`HS.toast.limit`、`HS.toast.dismissAll()`）、`[data-hs-toast]`、`HS.undoable()` → `.hs-toaster` `.hs-toast` | 结果反馈，不抢焦点，最多 3 条；先执行再给撤销 | motion-lab（通知）、il（撤销） | 通知与撤销 |
| 横幅 Banner | `.hs-banner[data-tone]` `.hs-banner__action` | 页面级状态 | il | 横幅 |
| 行内警示 Alert | `.hs-alert[data-tone]` `.hs-alert__title` | 需要读者处理的问题 | il | 行内警示 |
| 骨架屏 Skeleton | `.hs-skeleton > span[data-block]` | 加载占位，减少动态或全局暂停时不闪 | il | 骨架屏 |
| 状态面板 State panel | `.hs-state[data-state="empty\|loading\|error\|success"]` | 说明发生了什么、下一步做什么 | il | 状态面板 |
| 进度步骤 Progress steps | `ol.hs-progress-steps`（`li[data-state="done"]` `li[aria-current="step"]`） | 向导进度条，容器 ≥36rem 横排、更窄竖排 | il | 进度步骤 |
| 可排序列表 Reorder list | `ol.hs-reorder[data-hs="reorder"]` `.hs-reorder__handle` `[data-move]` | 拖动、键盘抓取、上移 / 下移按钮 | il | 可排序列表 |
| 表单校验 Form validation | `form[data-hs="validate"]` `.hs-form-summary` `.hs-form-success` `[data-hs-form-status]` / `.hs-form-status` `data-hs-demo` | 原生约束 + 字段错误 + 汇总 + 状态 | 两个 lab | 表单校验与错误汇总 |

## 8. 空间与实验 · [spatial.md](spatial.md)

| 组件 | 类 / hook | 用途 | 实例 | 小节 |
|---|---|---|---|---|
| 视窗 Viewport | `.hs-viewport`（`data-surface="paper"`）`__stage` `__controls` `__readout` `__hint`、`.hs-map-legend` | 舞台 + 叠加的控件、读数、提示、图例 | il、review | 视窗语法 |
| 三维查看器 3D viewer | `.hs-viewport[data-hs="viewer3d"]`（`data-generator` `data-count`）、`HS.viewer3d(el, { points, edges })` | canvas 点云 / 线框，拖动或方向键旋转 | il | 三维查看器（`HS.viewer3d`） |
| 画布 Canvas（自绘） | `.hs-viewport__stage > canvas` + `HS.color` / `HS.motion` | 页面自绘的粒子、场、模拟 | 无共享实例 | 画布（自绘 canvas） |
| 无限画布 Pan-zoom canvas | `.hs-viewport.hs-infinite[data-hs="panzoom"]`、`.hs-world` `.hs-world__card`、`[data-pz]` | 拖动平移、双指与 ⌘ / Ctrl + 滚轮缩放 | il | 无限画布（平移缩放） |
| 关系图 Graph explorer | `.hs-viewport[data-hs="graph"]` + `script[data-graph]`、`[data-graph-detail]` | 确定性力导向布局，键盘沿边移动，附邻接列表 | il | 关系图探索器 |
| 模拟视图 Simulation · 回放 Playback | `.hs-sim`、`.hs-transport[data-hs="playback"]`、`[data-hs-play]` `[data-hs-step]` `[data-hs-scrub]` `[data-hs-speed]` | 播放 / 暂停 / 单步 / 拖动 / 变速，派发 `hs:frame` | motion-lab、review | 模拟视图（播放控制） |
| 交互场景 CSS 3D · 倾斜 Tilt | `.hs-scene3d` `.hs-scene3d__object`（`--hs-rx`）、`.hs-tilt[data-hs="tilt"]` | 克制的三维示意与指针倾斜 | motion-lab | 交互场景：CSS 三维与倾斜 |

## 9. 布局、动效与组合

| 需要 | 去哪里 |
|---|---|
| 通道（text / wide / full / margin）、外壳、L1–L10 构图类（`.hs-article`、`.hs-annotated`、`.hs-band`、`.hs-scrolly`、`.hs-workbench`、`.hs-briefing`、`.hs-spec`、`.hs-exhibit`、`.hs-chronicle`）与布局原语（`.hs-stack`、`.hs-cluster`、`.hs-grid`、`.hs-split`、`.hs-switcher`、`.hs-center`） | [layout.md](../design/layout.md)；按内容选配置见 [场景索引](../layouts.md) |
| 动效工具类（`.hs-reveal`、`.hs-draw`、`.hs-text-reveal`、`.hs-ambient`、`.hs-press` …）与 JS（`HS.animate`、`HS.tween`、`HS.roll`、`HS.flip`、`HS.transition`） | [动效系统](../motion.md) |
| 论证主线、主张卡、证据追踪、原文与解读、先预测后揭示、例题与练习、决策记录、分层阅读、静态分镜、可探索模型 | [Pattern 索引](../patterns.md)（`assets/css/patterns/patterns.css`） |
| 工具类（`.hs-visually-hidden`、`.hs-only-print`、`.hs-muted`、`.hs-small`、`.hs-nowrap`、`.hs-mt-*` …） | `assets/css/utilities.css` |

---

## 需求中有、但没有实现的组件

来源：各族文档的「未实现 / 组合方式」，“有意不做”的是经过判断不提供的行为。

| 需求 | 现状 | 最接近的组合 | 文档 |
|---|---|---|---|
| 全站全文搜索 | 未实现：`window.HtmlStyleSiteIndex` 只索引作者列出的页面与小节标题，不搜正文 | 构建时把重要小节也写入 `window.HtmlStyleSiteIndex`（`title` + `href#id` + `keywords`） | navigation.md |
| 下拉菜单 / menu button | 未实现 | 导航用 `details` 披露或抽屉；不要用 `role="menu"` 做站点导航 | navigation.md |
| 上一节 / 下一节快捷键、吸顶小节标题 | 未实现 | 命令菜单与目录；吸顶标题用页面层 `position: sticky; top: var(--scroll-offset)` | navigation.md |
| 导航树自动标出当前页、窄屏下的文档导航树 | 未实现：`aria-current="page"` 由作者/脚本写；侧栏 <1024px 隐藏 | 生成页时写 `aria-current="page"`；窄屏加 `hs-rail--inline` 或放进 `dialog.hs-drawer` | navigation.md |
| 悬停即显示的脚注 / 定义 | 有意不做（只响应点击） | 点击预览；必要信息写进正文 | editorial.md |
| 图、表、公式、参考文献的自动编号与交叉引用 | 未实现：编号手写 | 构建脚本生成编号与引用文字，id 保持稳定 | editorial.md、research.md |
| 打印时边注转页脚脚注 | 部分：打印为行内小字 | 需要严格脚注时用 `.hs-footnotes` | editorial.md |
| 一段里的多条边注分别对齐 | 未实现 | 把段落拆成多个 `.hs-annotated` | editorial.md |
| 版本更正记录 | 无专属组件 | `section` + `ol.hs-timeline.hs-timeline--dated` | editorial.md |
| 运行时 LaTeX 渲染 | 未实现，不引入网络库 | 源文件写 `data-tex` 由 `scripts/build.mjs` 本地转为 MathML Core，或手写 MathML | research.md |
| 记号悬停回看、证明逐步展开 | 未实现 | `.hs-term[data-hs-def]` 链接到定义或记号表行；每一步一个 `details` | research.md |
| 不确定性编码（分位点图、HOPs）、可复现性面板 | 未实现 / 无专属类 | `.ch-dot` 手写分位点；回放控制器 + 静态分镜；`dl.hs-setup` 写仓库、提交、环境、命令、种子 | research.md |
| 浏览器内可运行的代码（playground） | 未实现 | `HS.explorable` 做参数化计算模型；不要把静态代码标成可运行 | technical.md |
| 更多语言的高亮（Rust、Go、SQL…） | 未实现，显示为纯文本 | 构建期输出 `tok-*` 记号的 HTML | technical.md |
| 代码与说明并排（example pane） | 无专属类 | `.hs-split`（≥768px 两列） | technical.md |
| 执行轨迹回放 | 无专属组件 | `data-hs="playback"` + 页面脚本按帧切换 `.hs-line[data-mark]` | technical.md |
| 自动布局的流程图 / 架构图 | 未实现 | 构建期计算坐标后输出 `.dg-*` SVG；或关系图探索器 | technical.md |
| 版本徽章、弃用标记、错误码表 | 无专属类 | `.hs-badge[data-tone]` + `.hs-callout[data-kind="warning"]`；`.hs-table` + `.hs-params` 的列约定 | technical.md |
| 地理可视化 / 交互地图 | 未实现：没有投影、底图、瓦片 | 构建期投影成静态 SVG → 放进无限画布 → `.hs-map-legend` + `.hs-legend--seq` → `.hs-hotspots` → 按地区排序的 `.hs-table` 作等价物 | data.md、spatial.md |
| 刷选、坐标轴缩放、时间轴刷选 | 未实现 | 两个滑杆或分段控件 + `HS.explorable` 重画 | data.md、spatial.md |
| 箱线图、小提琴图 | 无专属类型 | 区间带 `band: true`，误差条 `errorbars: true`；分布用分位点 | data.md |
| 实时数据流 | 未实现（离线页面无网络） | 页面脚本自行 `chart.update()` 并显示数据时间戳 | data.md |
| 数据下载 | 无专属组件 | `a.hs-button.hs-button--quiet[download]` 指向随页的 CSV / JSON | data.md |
| 页面内放大镜 | 未实现 | 灯箱；或把大图放进无限画布 | media.md |
| 自动轮播 / 自动播放幻灯片 | 有意不做 | 读者主动切换的轮播；演示用回放控制器，默认暂停 | media.md |
| 展签（标题、年份、媒介、本人角色） | 无专属类 | `figcaption` 里的 `dl.hs-meta`，或 `.hs-spec` | media.md |
| 360° 全景、视频章节标记 | 不在本系统范围 | — | media.md |
| 自定义组合框 / 自动完成、多选下拉 | 未实现 | 原生 `input` + `datalist`；一组 `.hs-check` 或芯片 | feedback.md |
| 日期选择器、文件上传 | 无专属样式 | 原生 `input[type="date\|file"]`（离线页面只能本地读取文件） | feedback.md |
| 确认对话框（alertdialog） | 无专属类 | `dialog.hs-modal[role="alertdialog"][aria-describedby]`，初始焦点放最不具破坏性的按钮；优先撤销 | feedback.md |
| 可点击跳转的向导步骤 | 进度步骤只有样式 | 在 `.hs-progress-steps__label` 里写链接，换步由页面脚本处理 | feedback.md |
| 3D 模型加载（glTF、OBJ、PLY、STL）、WebGL、三维拾取与注释 | 未实现 | 构建期转成点数组 → `HS.viewer3d(el, { points })`；注释写在图注或旁边的列表里 | spatial.md |
| 关系图的平移缩放 | 未实现（按舞台尺寸布局，不能平移缩放） | 节点多时先聚类，或构建期布局的 SVG + 无限画布 | spatial.md |
| 快照对比（实验台） | 无专属组件 | 页面脚本把当前参数与读数追加为 `.hs-table` 的一行，或复制当前 SVG 到 `.hs-panels` | spatial.md |
