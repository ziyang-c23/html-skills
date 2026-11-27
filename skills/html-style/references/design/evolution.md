# 演进机制

## 什么时候读这份文件

现有组件、Pattern 或布局表达不了内容，准备做新东西；或者打算把页面里的写法沉淀到共享层、新增/改名/删除 token、发布版本时读。这里规定能力从实验到基础层的路径、每一步的验证要求和弃用方式。

---

## 1. 原则

1. **先证明，再抽象。** 新能力先在真实内容里解决一个具体问题；只有第二个不同场景证明它可以不改动地复用，或边界已经清楚且维护收益明确，才进入共享层。不为一次展示抽象出全局参数。
2. **从读者动作出发。** 提案先写清新能力让读者能做什么（比较、追踪、回放、操作……），以及为什么现有机制做不到。“看起来像某种页面”不是理由。
3. **共享层只增加语义。** 新的颜色、尺寸、时长先找现有语义 token；只有出现新的**角色**才新增 token。
4. **不破坏已有页面。** 改名与删除都要经过一个次版本的别名期；已经交付给用户的页面不会随共享层升级自动改动。

## 2. 五个层级

| 层级 | 放在哪里 | 进入条件 | 约束 |
|---|---|---|---|
| **Experiment 实验** | `tmp/<task>/`（被 git 忽略）；需要长期保留的放仓库根展示实验室（`examples/motion-lab/`、`examples/interaction-lab/`） | 表达价值或工程成本还需要比较 | 可以用任何手段探索，但交付前的页面仍须只用语义 token，并通过 §3.3 的检查 |
| **Page-local 页面局部** | 页面内 `<style>@layer page { … }</style>` 与页面末尾的经典脚本 | 某个页面需要、别处还没用到 | CSS 只用语义 token（`var(--color-*)`、`var(--space-*)`、`var(--text-*)`、`var(--radius-*)`、`var(--duration-*)`、`var(--ease-*)` …），不写原始颜色、px 字号或 ms 时长；媒体查询只用 480 / 768 / 1024 / 1200 / 1440；局部动效检查 `HtmlStyle.motion.allowed()` 或只用动效 token；数字来自随页面交付并运行过的脚本（参照仓库根 `examples/flagship/` 的 `compute.py` → `build.py` → `index.html`） |
| **Pattern 组合模式** | `assets/css/patterns/patterns.css`（`@layer patterns`）+ [patterns.md](../patterns.md) | 多个现有组件形成新的阅读或操作关系，并在两个不同内容类型中出现 | 只组合现有组件，不引入新的视觉原语 |
| **Component 组件** | `assets/css/components/<族>.css`（`@layer components`，族：navigation / editorial / research / technical / data / media / feedback / spatial）；行为写进对应的 `assets/js/hs-*.js`，用 `HtmlStyle.register('名称', init)` 注册，页面以 `data-hs="名称"` 挂载；记入 [components/index.md](../components/index.md) | 边界清楚、可重复实例化的内容或操作单元，至少两处真实使用 | 类名 `hs-<名称>`、`hs-<名称>__<部件>`、`hs-<名称>--<变体>`；状态写在原生属性或 ARIA 属性上，其余用 `data-state`；局部变量 `--hs-*` 只引用语义 token；多实例互不共享隐式全局状态；无 JS 时内容完整 |
| **Foundation / token 基础层** | `assets/css/tokens.css`（语义层；需要新原始值时同时加原语）+ 对应文档（[color.md](color.md)、[typography.md](typography.md)、[layout.md](layout.md)、[graphics-media.md](graphics-media.md)、[tokens.md](tokens.md)、[动效系统](../motion.md)） | 多个组件或场景需要同一个新的语义角色 | 按 §4 新增；每个值只写一次 |

晋升方向是 Experiment → Page-local → Pattern → Component → Foundation，可以跳级（例如一个实验直接证明需要新 token），但每一级的进入条件都要满足。也可以降级：共享能力只剩一处使用时，移回页面局部并按 §5 弃用。

## 3. 流程

### 3.1 提出

写一段说明（放在实验目录的 README 或 PR 描述里）：

- 读者动作：新能力让读者完成什么；
- 现状：试过哪些现有组件、Pattern、布局（L1–L10），它们缺什么；
- 内容类型：用在哪类内容上，打印、离线、减少动态时如何表达同一关系；
- 风险：动效、可访问性、性能、体积上的代价。

### 3.2 探索

- 做一个可独立运行的实验页：真实输入、可操作的状态、可读的输出，不用占位文字或编造的数据。
- 至少比较两种有实质差异的表达（例如“同时对照”和“时间切换”），而不是只换配色。
- 记录：实际访问过的来源、运行过的代码和输出、尚未验证的部分。数字必须来自运行过的脚本，示意性输入标为“示例”或“假设值”。

### 3.3 验证

每次晋升都要在真实页面上完成，并把实际执行的检查写进记录（只写执行过的）：

| 检查 | 要求 |
|---|---|
| 宽度 | 1440 / 1280 / 768 / 390 截图并人工查看；390 宽无横向溢出 |
| 主题 | 浅色与深色（系统偏好与 `data-theme`）；夜色岛屿内的元素单独看 |
| 动效 | 系统减少动态与 `data-motion="reduce"` 各一次；内容完整、无持续运动；暂停背景动态（`data-ambient="paused"`）生效 |
| 无 JS | 关闭脚本后正文、公式、表格、静态图都可见，没有隐藏的正文 |
| 键盘 | 只用键盘走完主要路径：焦点可见、不被页眉遮挡、Esc 关闭、焦点返回 |
| 可访问性 | axe（标签 `wcag2a`、`wcag2aa`、`wcag21aa`、`wcag22aa`），打开对话框或浮层后再扫一次；零违规，或逐条说明 |
| 打印 | 打印媒体模拟：浅色、无界面、折叠内容展开 |
| 运行时 | 零控制台错误；快速重复输入（打断动画）后状态正确 |
| 内容 | 长标题、中英混排、长 URL、宽表、长代码放进去不破版 |

**第二次真实使用**：在另一种内容类型的页面里不改共享代码地使用一次。只有一次使用的能力留在页面局部。

### 3.4 晋升

1. 把代码移到目标层级的文件，改用该层的命名与注册方式；页面局部样式中的值换成语义 token。
2. 更新索引文档（组件、Pattern、布局或本目录下的设计文档），写明真实类名、hook、属性与示例位置。
3. 在 `CHANGELOG.md` 记一条（见本文件 §6）。
4. 重新检查用到它的所有页面（§3.3）。

## 4. 新增 token

1. **先找现有语义 token。** [tokens.md](tokens.md) 列出了全部语义 token 与打印专用 token（数量见其“按类别计数”表）；同一角色不建第二个名字。
2. **命名**：`--<类别>-<角色>[-<变体>][-<状态>]`，用完整的词，描述用途而不是外观（写 `--color-text-muted`，不写 `--grey-600`）。沿用现有类别：`color`、`font`、`text`、`weight`、`leading`、`tracking`、`measure`、`space`、`gutter`、`lane`、`container`、`header`、`scroll`、`bp`、`radius`、`border`、`focus`、`shadow`、`opacity`、`z`、`graphic`、`icon`、`ratio`、`target`、`duration`、`ease`、`stagger`、`travel`、`parallax`、`scale`。打印专用 token 放在 `tokens.css` 末尾打印段的不限媒介 `:root` 块（现有 `--text-print`、`--text-print-note`、`--leading-print`、`--border-print`、`--border-print-note`，只在打印规则里引用）；只有需要随打印覆写的屏幕 token（如 `--header-height`）放在 `@media print` 块内。
3. **放在正确的层**：新原始值写进 `@tier primitive`（`--scheme-*`、`--palette-*`、`--hue-*`、`--data-*` 等），再在 `@tier semantic` 用语义名引用；组件与页面永远不直接引用原语。
4. **来源标签**：原语注释写明来源（基础 HCT 方案角色、HCT 色阶 `[ramp]` 或派生色 `[derive]`，方法写进 [color.md](color.md) §1）。
5. **颜色**：用 `light-dark()` 一次写出浅色与深色；不要用 `@property` 注册。计算它在两种主题下将要搭配的每一对颜色的 WCAG 对比度（正文 ≥4.5，控件边界与图形 ≥3），用在夜色表面时也算夜色底；数据色还要做色觉模拟检查。把结果补进 color.md 的表格。
6. **动效**：新的位移、缩放或错开 token 要同时加入 tokens.css 末尾两段减少动态覆写（归零）；时长 token 不覆写。`scripts/gen_token_catalog.py` 会核对：`--travel-*`、`--parallax-*`、`--scale-*`、`--stagger-*` 不在覆写里，或两段覆写不一致，都会报错。
7. **字号与间距**：流式值用 `clamp()`，把 390 / 1440 的计算结果写进 typography.md 或 layout.md。
8. **断点**：不新增断点；媒体查询只能是 480 / 768 / 1024 / 1200 / 1440（`max-width` 写 x.98）。
9. **检查**：运行 `python3 scripts/check.py`（`npm run check`）。它只读文件，按规则报错或警告：语义 token 只在 tokens.css 声明，禁止用 `@property` 注册 `--color-*`，共享 CSS 的局部变量只用 `--hs-*`，原语层不出现在 tokens.css 之外；CSS、页面 `<style>` 与 `style=` 里没有原始颜色、`ms`/`s` 时长、`cubic-bezier()`/`linear()` 缓动；媒体查询只用五个断点；px 字号报错、rem/`clamp()` 字面字号与 px 回退值报警告；`z-index` 字面值按层级报错或警告；另自动运行 `scripts/gen_token_catalog.py --check` 与 `scripts/contrast.py --verify references/design/color.md`，核对链接、生成页新鲜度与版本号一致性。规则全表在 `scripts/check.py` 开头的 `RULES`。
10. **更新目录**：运行 `python3 scripts/gen_token_catalog.py --write` 重新生成 [tokens.md](tokens.md) 的目录、覆写表、`--hs-*` 变量表与“未引用”清单；新 token 必须先在脚本的 `USAGE` 表里写一行用途，否则脚本报错。`--check` 只核对、不写文件。

## 5. 弃用

| 对象 | 做法 |
|---|---|
| Token | 在语义层保留旧名作为别名一个次版本：`--old-name: var(--new-name); /* deprecated vX.Y → --new-name */`；共享层内部立即改用新名；下一个次版本删除 |
| 类名 | 在同一条规则里同时写新旧选择器（`.hs-new, .hs-old { … }`）一个次版本，再删除旧选择器 |
| JS hook | 新旧名称都 `HtmlStyle.register(…)` 一个次版本；旧名初始化时用 `HtmlStyle.report()` 输出一次控制台警告 |
| 行为或结构 | 在 CHANGELOG 写迁移步骤与示例；更新所有入库示例后再删除 |

别名期内，文档只写新名，并在“已弃用”一节列出旧名与替代。删除前搜索整个仓库，确认没有残留引用。

## 6. 版本与 CHANGELOG

- 版本规则（`AGENTS.md`）：遵循语义化版本。日常修改不新建版本；对外发布时递增版本号并打 git 标签；破坏性改动提升主版本。版本号只写在 `SKILL.md` 元数据、`package.json`、`CHANGELOG.md` 与 `assets/js/html-style.js` 的 `HtmlStyle.version`，不写进页面正文与文档叙述。
- `CHANGELOG.md` 每个版本一节，标题含版本号与日期，格式与已有条目一致。条目按“新增 / 变更 / 弃用 / 移除 / 修复”分组，每条写出具体的 token、类名或 hook，以及迁移方法；只写实际执行过的验证。
- 弃用必须出现在 CHANGELOG 中，并注明预计删除的版本。

## 7. 检查清单

- [ ] 写明读者动作，以及现有机制为什么不够
- [ ] 实验页使用真实内容，比较过至少两种表达
- [ ] 数字来自随页面交付并运行过的脚本；示例输入已标注
- [ ] 只用语义 token；无原始颜色、px 字号、ms 时长；断点只用五个固定值
- [ ] 无 JS 时内容完整；JS 只增强
- [ ] 减少动态：位移归零、内容可见、没有持续运动；自动运动可暂停
- [ ] 键盘路径完整，焦点可见且返回正确
- [ ] axe 零违规或逐条说明；对比度按颜色对算过
- [ ] 1440 / 1280 / 768 / 390 截图已人工查看，浅色与深色都看过；390 无横向溢出
- [ ] 打印模拟可读
- [ ] 已有第二次不同场景的真实使用（晋升到 Pattern 及以上时）
- [ ] 新 token 有来源标签、两种主题的取值、对比度和用途说明
- [ ] 索引文档与 tokens.md 已更新
- [ ] CHANGELOG 已记录，含弃用与迁移

## 8. 校验范围与设计边界

1. 静态颜色对对比度已纳入 `check.py`（自动调用 `scripts/contrast.py --verify references/design/color.md`），半透明层与发光板光晕的像素级对比度以及 [typography.md](typography.md) §3 的流式字阶示例值在改动相关 token 后仍需按浏览器结果同步。
2. `--i`、`--x`、`--y` 是文档写明的作者/运行时输入变量，`check.py` 放行这三个无前缀变量；`@property --color-*` 已由 `check.py` 自动拒绝。
3. 尚未产生实际弃用先例（当前无别名期或 `removed` 记录）。
