# 内容图谱：读者任务、证据结构与页面形态

本文件为 html-style 的构图决策提供第一性依据：读者在做什么，内容承担多大的证据负担，页面因此需要怎样的路径、组件与动态。视觉数值见 [tokens.css](../../skills/html-style/assets/css/tokens.css)，实现接口见 [组件索引](../../skills/html-style/references/components/index.md)，场景入口见 [场景索引](../../skills/html-style/references/layouts.md)。全文包括：五问、选模式判据、新模式与品牌边界，以及任务框架、逐类画像、研究内容的横切结构、类型矩阵，以及对系统的含义。

全部文献及其核对级别列于 §6。正文中的"设计推导"是本项目从文献与实践得出的规则，不代表原作者的结论。

## 0. 使用顺序

1. 用 §1.1 判定**一个主任务**和至多两个辅任务。主任务决定骨架（栏、导航、首屏、路径）；辅任务只得到旁路（边注、展开、附录、跳转），不改变骨架。
2. 用 §1.2 的九条轴定位内容。同一个名词可以落在不同位置：一次性的结论沟通接近长文，长期使用的监测报告接近文档。
3. 在 §2 找最近的画像，核对"首屏"与"失败"两栏；混合内容采用主任务所属画像的骨架。
4. 证据负担在中等以上时，套用 §3 的横切结构。
5. 按 §5.1 选布局，按 §5.3 选组件，按 §5.4 审核每一处动效与交互。交付前把画像中的"失败"当检查清单。

初稿的五问（认知动作、证据结构、路径、变化、材料）分别落在 §1.1、§3、§1.2 的 A/H 轴、§5.4，以及各画像的"证据"栏。

## 1. 框架

### 1.1 九种认知任务

按"怎么读"而非"读什么"决定版面，在印刷排版里早有先例。Willberg 与 Forssman 的《Lesetypografie》按阅读方式区分线性、信息型、区分型、查阅型、选择型、按意义分步、激活型与演绎型排版，各有不同策略：线性阅读要求"不打扰"，查阅型要帮读者找到特定条目。网页在此之上增加了检索、操作与时间。Munzner 按"目标是否已知 × 位置是否已知"把搜索分为 lookup、locate、browse、explore；Diátaxis 用"行动还是认知、习得还是应用"两问区分 tutorial、how-to、reference 与 explanation。据此归纳九种任务：

| 任务 | 读者状态 | 页面必须提供 | 主要依据 |
|---|---|---|---|
| 跟随论证 | 自愿线性投入，信任作者的顺序 | 稳定的阅读列与段落推进；旁支就近但不打断 | Willberg & Forssman；Gopen & Swan |
| 核验主张 | 怀疑，要回到依据 | 主张与证据相邻；条件、边界与出处可追 | Toulmin；Tufte |
| 查找事实 | 目标已知，位置未必已知 | 有信息量的标题、锚点、检索、稳定的条目顺序 | Munzner；NN/g |
| 复现过程 | 边读边做，在页面与工具间往返 | 编号步骤、前提、预期输出、出错后的恢复 | Carroll；Diátaxis |
| 比较选项 | 在同一维度上并置差异 | 同尺度、同口径；并置优于切换 | Tufte；Cleveland & McGill |
| 探索空间 | 目标未知，自己提问 | 概览→缩放与过滤→按需细节；可回到初始状态 | Shneiderman；Victor |
| 被说服或打动 | 投入度低，需要被引入 | 作者安排的节奏与场景；修辞手段可被察觉 | Segel & Heer；Hullman & Diakopoulos |
| 学习与保持 | 有意建立长期知识 | 分段、先修、例题、提取练习与反馈 | Mayer；Roediger & Karpicke |
| 判断变化并行动 | 关心"对我有何影响" | 日期与版本、影响范围、需要的动作 | Keep a Changelog；SemVer |

任务会随阅读阶段切换。Keshav 的三遍读法中，第一遍只读标题、摘要、引言、各级标题与结论，用来决定是否继续；第二遍细看图表；第三遍近乎重建整个工作。页面因此要让第一遍足够便宜，标题层级本身就应构成摘要。NN/g 的眼动研究把逐级扫视标题、只在相关处深入的 layer-cake 视为逐字阅读之外最有效的扫描方式；F 形扫描出现在文本缺少标题与强调、读者追求效率且投入低的时候。F 形说明版面没有提供结构，而不是读者有缺点。

### 1.2 九条区分轴

| 轴 | 两端 | 决定什么 | 设计推导 |
|---|---|---|---|
| A 访问 | 线性 ↔ 随机 | 目录、锚点、检索、持续导航 | 随机访问的段落要自含：小标题点明对象，关键条件就地重复 |
| B 表达 | 叙事 ↔ 参考 | 段落还是字段与表 | 因果与转折写段落；同维度事实入表；参考条目顺序固定 |
| C 密度 | 低 ↔ 高 | 行长、间距、栏数、图表量 | 提高密度先删装饰与重复标签，再收紧间距，不靠缩小字号 |
| D 证据负担 | 低 ↔ 高 | 引用、出处、不确定性、强度标签 | 负担越高，主张与证据的空间距离越短 |
| E 交互价值 | 无 ↔ 必需 | 是否需要状态、控件与模型 | 读者的问题空间大于作者能静态列举的例子时，交互才值得做 |
| F 时效 | 一次发表 ↔ 持续更新 | 日期、版本、更正记录、永久链接 | 持续更新的内容在首屏标明"何时、哪一版" |
| G 情境 | 桌面深读 ↔ 手机扫读 ↔ 打印 ↔ 演示 | 断点、打印样式、图的重排 | 每个动态对象都有可打印、无 JS 也可读的静态终态 |
| H 控制权 | 作者驱动 ↔ 读者驱动 | 顺序是否固定、何时开放探索 | Segel & Heer 的马提尼杯：先走作者的单一路径，再开放探索 |
| I 专长 | 新手 ↔ 专家 | 解释粒度、例题、默认展开 | 专长反转效应：帮助新手的整合指导会拖累专家，用渐进展开调节深度 |

关于 C 轴的行长，Bringhurst 认为单栏正文 45–75 字符令人满意、66 字符被普遍视为理想，多栏作品以 40–50 字符为宜。本系统的中文阅读列从约 32–38 字起步（见 [Typography](../../skills/html-style/references/design/typography.md)），边注通道按多栏标准收窄。

构图由轴的组合决定，名词决定不了。核心类型在 §4 矩阵中各有典型位置，具体页面可以偏离：Paper Notes 写给自己时接近参考（A 偏随机、B 偏参考），写给他人时接近讲解（B 偏叙事、H 偏作者驱动）。

### 1.3 首屏契约

首屏要让读者以最低成本决定读不读、从哪里读，它不等于 Hero。所有类型的首屏都回答五件事：**是什么、范围到哪**（包括不讨论什么）；**给谁、需要什么前提**（先修、环境版本、篇幅或耗时）；**回报**（主张、结论，或能学会、做成什么）；**状态**（日期、版本、测量还是推测、是否持续更新）；**入口**（主线起点和两三个最常用的跳转）。设计推导：叙事内容的首屏可以是标题加一张有意义的图；证据负担高的内容，首屏是"结论加证据入口"；参考内容的首屏是"检索加常用入口"。下列画像只写本类型额外要回答的问题。

## 2. 内容类型画像

16 个画像的字段固定，便于横向比较；各项等级见 §4，组件现状见 §5.3。路径记号：`→` 主线，`⇢` 可选旁路，`⟲` 回查，`[ ]` 读者操作。所有类型共享的组件（§5.3 核心层）只在对该类型特别关键时列入"组件"栏。

### 2.1 Blog / 长篇随笔

- **读者与任务**：自愿阅读的读者，理解作者如何看一个问题，并分清事实与判断。主：跟随论证；辅：被打动。
- **首屏**：谈什么问题；作者的问题意识；日期与篇幅。
- **路径**：`情境 → 主张 → 例证 ⇢ 边注 → 转折 → 回望`，严格线性。
- **密度与叙事**：低到中，叙事主导，结构只来自小标题与段距。线性阅读"不打扰"：稳定行长、均匀灰度、少强调。
- **证据**：承担信息的图像或示意、真实引语、行内引用；谈到数据或研究时给来源。
- **构图**：阅读列 + 边注通道，图按需突破到 wide 或 full 以改变节奏；章节留白表达转折；读者需要回查时才加目录。
- **动态**：宜标题一次性进入、图像揭示、边注展开；忌逐段淡入（文字等动画）、滚动劫持、正文视差。
- **手机/打印**：边注回落到所属段后；打印时边注转脚注，外链显示网址。
- **失败**：论点被拆成卡片网格；pull quote 重复正文；事实与判断语气不分；头图只有装饰。
- **组件**：Sidenote、Footnote、Figure breakout、Pull quote（仅限真实引语）。

### 2.2 Research Idea / 研究构想

- **读者与任务**：同行、合作者或未来的自己，判断问题是否值得做、能否被证伪。主：核验主张；辅：跟随论证。
- **首屏**：借用 DARPA 的 Heilmeier 问题清单：不用行话说清要做什么；现在怎么做、局限在哪；新在哪里、为何可能成功；成功后有何不同；风险是什么、怎样检验。
- **路径**：`问题 → 现状局限 → 假设 → 机制 → 可检验预测 → 判别实验 → 放弃条件 → 风险与下一步`。"什么结果会让我放弃"紧跟预测，不放附录。
- **密度与叙事**：中。段落论证动机与机制，假设、预测、实验用编号块（H1、P1、E1）并在正文中引用。
- **证据**：机制图（变量与因果方向）、定义假设的少量公式、初步证据（文献、预实验），一律带强度标签。
- **构图**：阅读列与机制图并列，或机制图 sticky、文字逐步展开；宽屏时假设与预测可在边注通道对照。
- **动态**：宜用初稿提出的反事实论证：读者改变一个假设，预测、图与条件句同步变化；忌把解析示意或模拟数值写得像测量结果。
- **手机/打印**：假设与条件出现在控件之前；打印默认参数下的图与参数值。
- **失败**：只有愿景，没有可证伪的预测；预实验写成结论；相关工作只罗列、不比较。
- **组件**：Argument spine、Hypothesis/Prediction block、Assumption list、Mechanism figure、Risk list、Counterfactual control。

### 2.3 Paper Notes / 论文笔记

- **读者与任务**：自己或同领域读者，要准确复述一篇工作改变了什么、依靠什么机制、证据多强、何时适用，并决定是否深读原文。主：核验主张；辅：查找。
- **首屏**：Keshav 第一遍读后应能回答的五个 C（类别、语境、正确性、贡献、清晰度），加上笔记者的总体判断、原文链接与版本。
- **路径**：`导读卡 → 问题 → 方法与机制 → 关键公式 → 实验设置 → 结果 → 消融 → 局限 ⇢ 笔记者评论`。读者常直接跳到结果或局限，所以每节标题都要自足。
- **密度与叙事**：中到高。段落解释机制，设置与结果结构化。
- **证据**：原文图（原比例原色，标"图源"）、重绘图（标"据原文重绘"）、与原文编号对应的公式、含基线、指标方向与 seed 数的结果表、带页码或图号的引用。
- **构图**：长文布局 + 目录通道；导读卡置顶；"论文说"与"我认为"在视觉上分开，评论进边注或独立的评论块。
- **动态**：宜方法流程分步揭示、原图局部放大、结果表筛选；忌给每篇论文套同一条流水线动画。
- **手机/打印**：原图可以放大，标签不缩到看不清；打印保留评论与原文的区分。
- **失败**：复述摘要而不解释机制；把作者声称当作已验证；丢掉数据集、预算等条件；评论与原文混写。
- **组件**：Summary card（5C）、Source-locator citation、Setup table、Results table、Ablation matrix、Commentary note、Claim-strength label。

### 2.4 Academic Article / 学术文章

- **读者与任务**：审稿人、同行与后来者，检验定义、推导、实验与结论，并能引用到具体位置。主：核验主张；辅：跟随论证、查找。
- **首屏**：标题、作者与单位、日期与版本；按 Mensh 与 Kording 的"语境—内容—结论"组织的摘要；贡献列表；代码与数据入口；引用方式。
- **路径**：`摘要 → 引言 → 定义与记号 → 方法或定理 → 实验 → 结果 → 讨论与局限 → 结论 ⇢ 附录与证明`。引言常用 Swales 的 CARS 结构（确立领域、指出空白、占据空白）。实际阅读多是三遍式跳读，页面要支持"摘要→图→结论→方法"的顺序。
- **密度与叙事**：高。Gopen 与 Swan 指出，读者期待句首承接已知信息、句末放置新信息；强调来自句法与结构，加粗堆砌替代不了。
- **证据**：编号公式；定义、定理与证明；编号图表，图注说明比较对象、条件与来源；可回链的参考文献；补充材料、数据与代码。
- **构图**：阅读列 + 边注通道（Tufte 式旁注、图注、小图）+ 可选目录通道；长公式在自身容器内横向滚动；图表突破到 wide；编号只给被引用的对象。
- **动态**：宜证明逐步展开（并可一次全部展开）、作为增补的交互图；忌任何只能通过交互看到的结论。
- **手机/打印**：打印重要性最高：展开全部折叠内容，图表不跨页断开，保留编号与交叉引用，链接显示 DOI。手机上公式局部滚动，定理块不深度嵌套。
- **失败**：记号散落、未集中定义；图注只有标题；结论强于证据；局限一笔带过；引用没有定位。
- **组件**：Abstract block、Contribution list、Notation table、Definition/Theorem/Proof block、编号 Equation 与交叉引用、Claim–evidence pair、Limits block、Reproducibility panel、Citation block。

### 2.5 Technical Tutorial / 技术教程

- **读者与任务**：学习者，在作者引导下做出一个能运行的最小结果，并理解为什么。Diátaxis 把 tutorial 放在"行动 × 习得"，区别于"行动 × 应用"的 how-to。主：复现过程；辅：学习。
- **首屏**：完成后能做出什么（终态截图或输出）；前置知识与环境版本；预计耗时。
- **路径**：`目标与终态 → 前置条件 → 最小可运行例子 → 逐步扩展（做 → 看到 → 解释）→ 常见错误 → 下一步`。读者从终端回到页面时，步骤编号是落脚点。
- **密度与叙事**：中。Carroll 的最小化教学主张：尽早动手，支持识别与恢复错误，删去与当前动作无关的铺陈。长篇的概念解释链接到 explanation，不插在步骤中间。
- **证据**：可复制且完整（或明确标出省略）的代码；与命令分开的输出；预期结果；错误信息与修复；版本信息。
- **构图**：阅读列 + wide 代码区，"步骤—代码—输出"成组；可选 sticky 步骤导航。
- **动态**：宜复制反馈、参数试验、执行回放、可运行示例；忌把静态高亮代码称为 playground，或用动画演示代替读者亲手运行。
- **手机/打印**：代码块可聚焦、可横滚，复制按钮可触达；打印完整代码，隐藏控件。
- **失败**：用"显然"省掉步骤；版本漂移使命令失效；输出与代码对不上；出错后没有恢复路径。
- **组件**：Learning objective、Prerequisite box、Step procedure、Terminal/Output block、Checkpoint、Troubleshooting（症状→原因→修复）、Version badge、Admonition。

### 2.6 Engineering Docs / 工程文档

- **读者与任务**：正在工作的使用者，要找到一个接口、配置或做法并正确使用。主：查找；辅：复现过程。
- **首屏**：这是什么、适用哪个版本；我要做的事在哪里（检索与常用任务）；快速开始。
- **路径**：`检索或导航 → 条目 → 签名与参数 → 示例 → 错误与边界 ⇢ 概念解释 ⇢ 相邻条目`。Bates 的"采浆果"模型指出，查询会在过程中不断修正、信息要从多处拾取，所以每页都要提供相邻条目与交叉链接。
- **密度与叙事**：高。按 Diátaxis 在架构上分开 how-to、reference 与 explanation：参考条目字段顺序固定，how-to 是编号步骤，只有 explanation 用连续段落。
- **证据**：API 签名；参数表（名称、类型、默认值、必填、约束、说明）；请求与响应示例；错误码；版本与弃用说明；架构图。
- **构图**：文档壳：全局导航 | 内容 | 本页目录，可加示例栏让说明与代码并排；sticky 头部不得遮住锚点目标与焦点。
- **动态**：宜检索、复制、语言或平台 Tabs、可试调用（标明是否真实请求）、展开完整配置；忌装饰性入场与拖慢查找的转场。
- **手机/打印**：导航折叠为可访问的入口；宽参数表改为每个参数一组的定义列表，或局部横滚；打印重要性低，离线单页导出有用。
- **失败**：Diátaxis 的四类内容混写；示例与当前版本不符；没有"最后验证于某版本"；只有自动生成的签名，没有用法与边界。
- **组件**：Docs nav tree、On-page TOC、Command search、API signature、Parameter table、Example pane、Tabs、Version badge、Deprecation notice、Error table、Admonition。

### 2.7 Course Notes / 课程笔记

- **读者与任务**：学习者（常是自己），要建立概念体系、复算例题、独立完成变式，日后还能复习。主：学习与保持；辅：查找。
- **首屏**：本讲目标；先修内容及链接；在整门课中的位置。
- **路径**：`目标 → 先修回顾 → 动机问题 → 定义 → 例题 → 推导与性质 → 变式练习 ⟲ 定义 → 小结 → 提取练习`；整门课另设先修关系入口。
- **密度与叙事**：中。学习单元（定义、例题、练习）结构化，单元内部写段落。Mayer 的分段与预训练原则：按学习者的节奏分段，关键概念先行介绍。专长反转意味着例题对初学者要完整，对熟练者要可跳过。
- **证据**：定义；推导；步骤完整的例题；概念图与算法步进图；练习与解答；术语表。
- **构图**：阅读列 + 目录通道 + 边注（术语回顾、"回到定义"）；例题与练习的块样式一致，解答默认折叠。
- **动态**：宜读者控制的步进、先预测后揭示，以及不计分、即时反馈的提取练习。测试效应（Roediger & Karpicke）与 Dunlosky 等的学习策略综述都支持练习测试与分散练习；Quantum Country 把间隔重复直接嵌进课文。忌自动播放的过程动画，也忌用答题特效代替解释。
- **手机/打印**：手机按"图 → 题干 → 控件 → 结果"排列；打印时解答移到章末。
- **失败**：只有定义没有例题；例题跳步；练习与讲解脱节；章节之间符号不一致。
- **组件**：Learning objectives、Prerequisite links、Definition block、Worked example、Exercise + Solution、Retrieval check、Concept map、Glossary、Recap、跨章共享的 Notation table。

### 2.8 Data Report / 数据报告

- **读者与任务**：决策者与分析者，先知道数据支持什么结论、有多确定，再按需核对。主：判断并行动；辅：核验、比较。
- **首屏**：结论（答案先行）；数据来源、时间范围、样本量与分母；确定程度；相对基线或上期的变化。
- **路径**：`结论与关键指标 → 口径与来源 → 关键图 → 解释与机制 → 分组与稳健性 → 局限 → 明细与方法`。决策者自上而下，停在任意一层；分析者自下而上核对。
- **密度与叙事**：中到高。Tufte 在《Beautiful Evidence》中的分析设计原则可作检查表：显示比较；显示因果与机制；呈现多变量；整合文字、数字与图像；完整记录证据的来源与尺度。
- **证据**：同尺度、带注释的图；small multiples；数值右对齐、带单位与分母的表；不确定性；方法说明；数据下载。
- **构图**：结论先行。KPI 带只放决定判断的量（值、单位、分母、比较基线），紧接关键图；注释直接写在图上；明细在后。
- **动态**：宜筛选、排序与刷选（分母随之更新并说明）、分阶段的图表过渡。忌用动画做分析比较：Robertson 等发现趋势动画在分析任务中最不有效，静态轨迹与 small multiples 都更快，后者更准；动画只在演示中最快、受欢迎，但错误也多。关键结论不放进 tooltip：据转载，NYT 的 Archie Tse 在 Malofiej 24 提出，做了 tooltip 或 rollover 就该假定没人看到。
- **手机/打印**：KPI 叠排；横向图改为纵向 small multiples；表局部滚动。报告常被转成 PDF，所以打印默认视图，并附来源与日期。
- **失败**：堆指标卡而无结论；口径与分母不可见；截断坐标轴夸大差异；颜色是唯一编码；百分比与百分点混用；缺少不确定性。
- **组件**：Answer-first summary、KPI strip、Chart with annotation layer、Small multiples、Comparison matrix、Sortable data table、Method & denominator note、Uncertainty display、Data download。

### 2.9 Project Review / 项目复盘

- **读者与任务**：团队与接手者，把目标、过程、证据与决策连起来，得出可执行的改进。主：判断并行动；辅：核验。
- **首屏**：预期与实际；最重要的几条结论；谁需要做什么。
- **路径**：`预期 vs 实际 → 关键节点 → 原因分析 → 决策回顾 → 教训 → 行动项`，以"预期、实际、差异原因、改进"四问为骨架。
- **密度与叙事**：中。原因与决策理由写成连续段落，拆成要点会丢掉因果；指标与成本用表。采用 Google SRE 的无责复盘（blameless postmortem）：分析促成因素，不归咎个人。
- **证据**：目标—结果对照表；时间线；关键数据图；决策记录，参照 Nygard 的 ADR（背景、决定、状态、后果），并补记当时的备选项；原始材料链接。
- **构图**：报告式。顶部放对照与结论；时间线兼作导航，选中阶段即定位到正文；决策记录的块样式统一。
- **动态**：宜时间线定位、before/after 对照，以及初稿提出的证据回放；忌用动画速度暗示实际耗时，或为讲故事美化失败。
- **手机/打印**：时间线改为纵向；打印时展开为表，供存档。
- **失败**：有时间、无原因的流水账；归咎个人；教训没有负责人与检验方式；事后合理化，只记最终方案，不记当时的不确定性。
- **组件**：Goal-vs-outcome table、Navigable timeline、Decision record、Evidence links、Action items（负责人、状态、检验方式）、Before/after compare。

### 2.10 Explorable Explanation / 可探索解释

- **读者与任务**：好奇的读者，建立对一个系统的直觉，或检验论证换一组假设后是否仍然成立。主：探索；辅：核验。Victor (2011) 提出三种手段：reactive document 让读者改动作者的假设并看到后果，explorable example 把抽象具体化，contextual information 让读者就地查证。他在 2024 年的附记里强调，本意是"论断由可探索计算模型支撑、事实、假设与计算都可见可改"的书面论证，不只是带交互图的教学文章。
- **首屏**：要理解的系统；能改什么（参数、单位、范围）；作者的默认设定与主结论。
- **路径**：`可静态阅读的论证 → 嵌入的可调例子 [调整] → 后果 → 作者提出下一个问题 → …`。Victor 描述了四层读者：扫读、照读、调整作者的情景、构造自己的情景。
- **密度与叙事**：中，叙事主导。Victor 明言把读者丢进沙盒、让其自行摸索不算解释，作者必须承担对话的一端。
- **证据**：可操作的模型；同一状态的多重表征（图、数、文字）；模型假设；来源。
- **构图**：阅读列 + 行内可调数值 + wide 图；控件紧邻结果；默认状态就是主论证状态。
- **动态**：宜即时、连续的参数反馈与多视图联动；忌没有引导的控件堆，也忌让交互成为读懂主结论的唯一途径。
- **手机/打印**：拖动数值的操作要有按钮或输入替代（WCAG 2.5.7）；打印默认状态与参数表。
- **失败**：参数变了，文字结论不变（文字与模型不同源）；隐藏模型假设；回不到默认状态。
- **组件**：Reactive variable、Parameter control（含单位）、Linked views、Model assumptions block、Reset to default、Annotation layer、Contextual lookup。

### 2.11 Scrollytelling Data Story / 滚动叙事数据故事

- **读者与任务**：一般读者，被引导看到数据中的一个故事。主：被说服；辅：探索。Segel 与 Heer (2010) 把叙事可视化放在作者驱动与读者驱动之间，归纳出三种结构：马提尼杯、交互幻灯片、逐层深入。
- **首屏**：一句话说清问题；为什么与我有关；一个进入故事的视觉。
- **路径**：`开场问题 → [滚动] 状态 1 与说明 → 状态 2 → … → 结论 → 开放探索 → 方法与数据`。
- **密度与叙事**：低到中，每一步只引出一个观察。
- **证据**：一张贯穿全文、有多个状态的主图；注释；方法与来源。Hullman 与 Diakopoulos (2011) 把来源与方法的呈现归入"出处修辞"，把默认视图归入程序修辞中的"锚定"手法；省略与默认都是编辑选择。
- **构图**：sticky 舞台 + 步骤文本（现有 `.sticky-story`）；结尾转为常规的探索视图与方法节。
- **动态**：宜用离散步骤切换状态；进度确实映射时间或数量时，才用连续 scrub。状态之间保持对象身份并分阶段过渡，Heer 与 Robertson 的实验显示，设计得当的动画过渡能显著改善图形感知。忌滚动劫持、一次改变多个编码维度、关键信息只出现在过渡的中间帧。现有证据有限：据 Hohman 等 (2020) 的综述，McKenna 等发现读者偏好滚动或分步导航胜过静态文章，两者的参与度无显著差异；Zhi 等发现分步布局的理解成绩优于纵向滚动。两项研究都只在桌面端进行。
- **手机/打印**：取消过高的 sticky，图与当前步骤上下相邻，或改为分步；打印与无 JS 时输出每一步的静态图（故事板）。
- **失败**：视觉华丽而没有比较；默认视图诱导错误结论；缺少方法说明。
- **组件**：Sticky stage + steps、Step state machine、Annotation layer、Object-constant transition、Method & data note、Exploration view、Storyboard fallback。

### 2.12 Interactive Simulation / Lab · 交互模拟与实验台

- **读者与任务**：学生、研究者或工程师，通过操作模型来测量、比较、建立直觉（即初稿的 Browser Instrument）。主：探索；辅：学习、比较。
- **首屏**：模拟什么系统、做了哪些简化；能改什么、测什么、单位是什么；从哪个预设开始。
- **路径**：`预设 → [调参并运行] → 读数与图 → [保存快照] → 并排比较 → 说明与边界`。Victor 在《Up and Down the Ladder of Abstraction》中示范了在具体实例、时间步与参数扫描之间上下移动。
- **密度与叙事**：中到高，控件与读数为主，叙事退到说明面板。
- **证据**：模型方程；参数表（范围、单位、默认值）；实时图与读数；可导出的数据或快照；模型局限。
- **构图**：工作台：控件 | 舞台 | 读数与说明，同一视口内可见；预设与重置显眼；设快照对比区。
- **动态**：宜播放、暂停、单步，参数扫描，快照对比；忌无法暂停的自动循环、用夸张的物理感伪装精度、只能拖动而不能输入数值。
- **手机/打印**：控件收进可展开面板，舞台优先；打印当前参数与结果快照。
- **失败**：不说明模型简化；读数没有单位；改参数后，旧动画或计时器残留；回不到作者的初始条件。
- **组件**：Workbench layout、Parameter control、Readout、Playback controls、Preset selector、Snapshot compare、Model assumptions block、Data export。

### 2.13 Visual Essay / Portfolio / Showcase · 视觉随笔、作品集与展示

- **读者与任务**：观者与潜在合作者，要感受作品，理解意图、作者本人的角色与制作方式。主：被打动；辅：查找具体作品。印刷上的前身是 Willberg 与 Forssman 所说的激活型排版（像杂志一样引人进入）与演绎型排版（以设计诠释文本，但不装饰性地违背语言）。
- **首屏**：谁的什么作品或主题；一件代表作的真实呈现；浏览方式。
- **路径**：视觉随笔 `开场图像 → 文图交替 → 高潮 → 收束`（作者驱动）；作品集 `索引 → 作品 → 过程、角色与结果 → 下一件`（读者驱动）。
- **密度与叙事**：低，媒体主导。展签参照 Serrell 的解释性展签方法：一个核心观念统领全展，标题、导言、分区与说明展签分层。
- **证据**：保持原比例原色的媒体；展签（标题、作者、年份、媒介、尺寸或时长、本人角色、背景）；过程图；前后对比。
- **构图**：可变尺度的展览网格，全幅与留白交替；品牌外壳（页底、文字、导航）稳定，作品本身不染品牌色。
- **动态**：宜媒体放大、对比滑块、可用键盘与按钮的主动切换、克制的章节转场；忌接管滚轮的横向滚动、自动轮播、比作品更抢眼的效果。
- **手机/打印**：逐项浏览，可触摸滑动，同时提供按钮；作品集 PDF 需要专门版式。
- **失败**：作品被裁成统一比例的卡片；没有说明本人角色；缺少替代文本与版权信息。
- **组件**：Exhibit layout、Full-bleed media、Exhibit label、Lightbox、Before/after compare、Gallery navigation、Credits note。

### 2.14 Dataset / Model Card · 数据集卡与模型卡

- **读者与任务**：潜在使用者与审查者，判断数据集或模型是否适合自己的用途、风险在哪里。主：查找；辅：核验。Gebru 等的 Datasheets for Datasets 按动机、构成、收集过程、预处理与标注、用途、分发、维护组织问题；Mitchell 等的 Model Cards 包括模型详情、预期用途、影响因素、指标、评估数据、训练数据、定量分析、伦理考量、注意事项与建议，并要求按群体分组报告结果。
- **首屏**：一句话说明、版本、日期、许可；适用与不适用的用途；关键指标及其评估条件。
- **路径**：随机访问，字段顺序固定：`概要 → 预期用途与范围外用途 → 构成或训练数据 → 分组评估 → 局限与风险 → 维护与版本 → 引用`。
- **密度与叙事**：高，以字段为主；"局限与伦理考量"必须写成段落。
- **证据**：字段表；带区间的分组评估表；数据分布图；许可与来源；版本历史；引用格式。
- **构图**：规格表：固定顺序的定义列表与表 + 本页目录；范围外用途的警示在首屏可见。
- **动态**：几乎不需要动效；交互限于分组筛选、字段展开、复制引用。
- **手机/打印**：改为纵向定义列表；打印供审查存档。
- **失败**：只报总体指标；局限写得空泛；版本与评估数据对不上；许可不清。
- **组件**：Spec sheet、Intended-use block、Disaggregated evaluation table、Uncertainty display、License & provenance block、Version history、Citation block。

### 2.15 Changelog / Release Notes · 变更日志与发布说明

- **读者与任务**：现有用户，判断这次变化是否影响自己、需要做什么。主：判断并行动；辅：查找。Keep a Changelog 主张日志写给人而不是机器、最新版本在前、每个版本有日期，并按 Added、Changed、Deprecated、Removed、Fixed、Security 分组；SemVer 用主、次、修订号表达兼容性。
- **首屏**：最新版本与日期；有无破坏性变更与迁移步骤；如何升级。
- **路径**：`最新版本 → 破坏性变更与迁移 → 新增与修复 → 更早版本 ⇢ 按版本区间或类别筛选`。
- **密度与叙事**：高，条目式；迁移说明需要步骤与示例。
- **证据**：版本号；日期；分类条目；before/after 迁移示例；相关 issue 或提交链接；弃用时间表。
- **构图**：编年列表，每个版本是可永久链接的锚点；条目按类别分组；破坏性变更用语义化提示，不把每条变化包成大卡片。
- **动态**：最有价值的交互是"从版本 A 升到 B 的全部变化"这样的区间筛选，其次是类别筛选与复制迁移代码；动效近乎为零。
- **手机/打印**：纵向列表即可；打印重要性低。
- **失败**：直接倒出提交记录；缺日期；破坏性变更埋在中间。
- **组件**：Release entry、Change category group、Breaking-change callout、Migration steps、Diff block、Version range filter、Deprecation timeline。

### 2.16 Timeline / Archive · 时间线与档案（含实验日志、研究档案）

- **读者与任务**：研究者、团队或公众，追溯事件的顺序、因果与原始记录，或在大量条目中找到相关项。主：探索与查找；辅：核验。
- **首屏**：时间范围与收录范围；收录标准与来源；浏览方式（时间轴、分面、检索）。
- **路径**：`全时段概览 → 缩放与筛选（时期、类型、人物）→ 条目 → 原始材料 ⟲ 时间轴原位置`，即 Shneiderman 的"先概览，再缩放与过滤，然后按需细节"。
- **密度与叙事**：中到高。条目结构化（日期、类型、摘要、来源），时期导读写段落。分面筛选源于知识组织中的分面分类（Ranganathan 的 Colon Classification）：对象按相互独立的维度组合检索。
- **证据**：带精度标记的日期（日、月、年、约数）；事件条目；原始文档与数据链接；分面元数据。
- **构图**：Brehmer 等 (2017) 的时间线设计空间可当作选择表：表示（线性、放射、网格、螺旋、任意）× 尺度（时序、相对、对数、序列、序列加间隔时长）× 布局（统一、分面、分段、分面加分段）。档案默认线性、时序、分面；只关心先后的实验日志用序列尺度。时间轴 + 详情窗格，选中条目时不离开时间轴。
- **动态**：宜缩放时间尺度、刷选区间、选中定位；实验日志用证据回放，让观测、动作与结果对齐同一个时间游标。忌用动画速度暗示实际时长，忌无限画布没有"当前位置"。
- **手机/打印**：纵向时间轴，分面收起；每个条目有永久链接；打印输出按时间排序的表。
- **失败**：日期精度混淆；条目没有来源；全部做成等大卡片，丢失时间间隔；筛选之后不知道自己身处哪个时期。
- **组件**：Chronicle axis、Facet filter、Entry（日期精度、类型、来源）、Detail pane、Permalink、Range brush、Evidence replay cursor。

### 2.17 其他形态的归属

初稿列出的其余形态并入最近的画像，下表只记录额外需求。

| 形态 | 最近画像 | 额外需求 |
|---|---|---|
| 数字杂志、newsletter | Blog + Showcase | 栏目入口与单篇分开；每期构图可变 |
| 文献综述、研究档案 | Academic + Archive | 主论述与可检索条目并存；来源紧邻判断；不用节点海代替综述文字 |
| Benchmark、消融报告 | Data Report + Paper Notes | 同预算、同尺度；基线固定；显示区间 |
| 架构展示、源码漫游、调试指南 | Tutorial + Explorable | 图 → 节点解释 → 对应代码；执行路径回放 |
| API Explorer、playground | Engineering Docs + Lab | 输入校验；真实请求与本地模拟明确区分 |
| Dashboard、实时数据 | Data Report + Lab | 多视图协调（Heer & Shneiderman 的 coordinate）；可暂停更新；数据时间戳 |
| 地理叙事、地图探索 | Scrollytelling + Archive | pan/zoom、时间切片；底图与数据色分工 |
| 交互海报、字体实验、生成艺术 | Showcase + Lab | 单焦点构图；可保存随机种子；可暂停 |
| 产品展示、Pitch | Visual Essay + Data Report | 问题 → 情境 → 机制 → 证据；不默认 Hero + 卡片 |
| Roadmap | Changelog | 未来条目标明确定程度（计划、承诺、探索） |
| 空间叙事、3D、点云 | Lab + Showcase | 局部视窗；视角重置；注释不随模型旋转 |
| 知识系统、无限画布 | Archive + Explorable | 概览 → 聚类 → 条目；当前位置与返回路径 |
| AI 生成内容、自适应解释 | Explorable + Changelog | 输入、生成结果与依据分开；版本对比；生成标注 |
| 参与式数据文章 | Scrollytelling + Lab | 先参与、再解释、再与有来源的群体数据比较；本地演示与真实提交分开 |
| 声音化叙事（实验） | Scrollytelling | 声音由读者启动；视觉时间轴可以独立理解 |

## 3. 研究与技术内容的横切结构

### 3.1 论证链：问题 → 机制 → 证据 → 边界

研究内容的骨架是一条可以逐环检验的链，而不是固定的章节名。Toulmin (1958) 把论证拆为主张、依据（data）、推理保证（warrant）、支撑（backing）、限定（qualifier）与反驳条件（rebuttal），它们可以直接映射成页面对象：

| 链环 | Toulmin 对应 | 页面对象 | 检验问题 |
|---|---|---|---|
| 问题 | 模型之外：主张所回应的问题 | Problem statement：现象、重要性、现有方法的局限 | 读者能否一句话复述问题？ |
| 机制 | warrant 与 backing | Mechanism figure、推导 | 机制能否被单独检验，例如通过消融？ |
| 证据 | data | Claim–evidence pair：主张旁的图、表或引用 | 证据与主张是否同口径、同条件？ |
| 边界 | qualifier 与 rebuttal | Limits block：成立条件、失败案例、未测范围 | 读者是否知道何时不该相信它？ |

设计推导：

1. **链在结构上可见**。首屏给出链摘要，每环一句并可跳转；正文标题沿链展开。
2. **主张与证据双向链接**。每个主张至少指向一个证据对象，每张图表说明自己支持哪个主张。Sandve 等 (2013) 的可复现规则第 9 条就是"把文字陈述与背后的结果连接起来"。
3. **边界就地书写**。限定条件是主张的一部分，放在主张旁边；"局限"一节只做汇总。
4. **效果与机制分开陈述**。Lipton 与 Steinhardt (2018) 指出的问题之一，是没有识别经验收益的真实来源（例如收益其实来自超参数调优）；消融与对照是区分两者的工具。

### 3.2 定义、记号与假设

Olah 与 Carter (2017) 把"糟糕的抽象与记号"列为研究债的一种，并说抽象与记号是研究的用户界面。可执行的做法：

- 首次出现即在正文中定义，另设 Notation table（符号、含义、类型/维度/单位、取值范围、首次定义处的链接）。正文中的符号可以聚焦回看定义，但回看只是辅助。
- 假设编号（A1…An），推导步骤与边界节引用编号。这也是反事实交互的静态基础：改变一个假设时，能追到受影响的结论。
- 同一变量在公式、图、代码中保持同一名称与视觉身份（颜色加线型或标签，颜色不作唯一通道）；代码变量与数学符号的对应写进记号表。Hohman 等 (2020) 列举的"彩色公式"即用悬停把公式项与文字对应起来。
- 一个符号只有一种含义；跨章节的课程维护一张共享记号表。
- 打印时记号表完整输出，悬停与聚焦态不作为信息的唯一来源。

落地：html-style 把它做成可锚定的定义块（`.hs-block[data-kind="definition"]`）与记号表（`.hs-notation`），见 [components/research.md](../../skills/html-style/references/components/research.md)；论文笔记示例使用了两者。

### 3.3 实验设置、对照与消融

Setup table 至少包含：任务与数据（版本、划分、预处理）；指标、方向（↑/↓）与计算方式；基线及其来源（自行复现还是引用数字）；预算（算力、时间、调参次数）；随机性（seed 数、试验次数 n）；环境（库版本、硬件）；统计方法（区间类型、检验）。

- Henderson 等 (2018) 显示，深度强化学习的结论会随随机种子与实现细节显著变化；Agarwal 等 (2021) 主张在运行次数少时报告区间估计（如分层 bootstrap 置信区间、IQM、性能剖面），而不只报点估计。结果表因此要显示 n 与区间，图要显示逐 seed 的点或区间带。
- 对照要说明改变了什么、保持了什么；不同预算的结果不在同一张图中无标注地比较。
- Ablation matrix：行是去掉或替换的组件，列是指标，单元格为均值与区间；完整模型固定在首行，另设相对完整模型的差值列。
- 教学示意、解析生成的数据与真实测量，在使用处分别标明（沿用 [设计原则](../../skills/html-style/references/design/philosophy.md)）。

### 3.4 主张强度标签

| 标签 | 含义 | 必须附带 |
|---|---|---|
| 事实 / 定义 | 定义性陈述，或有可靠来源的既定事实 | 定义位置或来源（含定位） |
| 测量 | 在给定条件下由本文或本数据得到的结果 | 条件、n、区间、证据对象链接 |
| 推断 | 由证据经推理得出，尚未直接测量 | 所依据的证据与推理理由 |
| 推测 | 假设、猜想、未检验的解释 | 怎样检验它 |

"引述"（他人声称、本文未核实）与上述等级正交，属于出处信息；Paper Notes 尤其要区分"论文声称"与"笔记者核实"。先例有二：Lipton 与 Steinhardt 列出的第一个问题就是没有区分解释与推测；IPCC AR5 的不确定性指南（Mastrandrea 等 2010）把基于证据与共识的定性"信心"和定量"可能性"分开，并为可能性用语绑定概率区间（如"很可能"对应 90–100%），说明校准过的词汇可以成为写作规范。

设计推导：标签用文字，而不只用颜色；词汇在全站固定；只在状态不显然或会影响判断时标注，但首屏结论与摘要必须标注，因为它们最常被单独引用；推测使用可区分的块样式（如虚线边界）；"测量"标签本身链接到证据。

### 3.5 不确定性展示

- 写明区间是什么（SD、SE、95% CI、bootstrap 区间、可信区间）以及 n。Belia 等 (2005) 发现研究者普遍误读置信区间与标准误误差条。
- 均值柱加误差条会造成"柱内偏差"（把柱内的值看成更可能）和"在误差内或外"的二元解读；Correll 与 Gleicher (2014) 建议推断任务改用渐变图或小提琴图。
- 用可数的结果表达概率。Kay 等 (2016) 的分位点图把分布转成离散的点，专为小屏设计；Hullman、Resnick 与 Adar (2015) 的假想结果图（HOPs）逐帧显示抽样结果，在判断多个变量之间的关系（如排序是否可靠）时优于误差条与小提琴图。HOPs 是少数有实证支持的"以动画编码信息"的做法，但必须能暂停，并提供静态替代。
- 文字中点估计与区间一起写，不把不确定性放进脚注。省略不确定性本身也是修辞选择（Hullman & Diakopoulos 2011）。

### 3.6 引用与出处

- 引用紧跟主张，并给出定位（页码、图表号、章节、时间戳）。
- 区分一手与二手来源，转引注明"据某处转引"；本文对 Archie Tse 规则的引用即属此类。
- 图有三种出处状态：原图（"图源"）、重绘（"据…重绘"）、改编（"改编自…，改动了…"）。Distill 的复用声明要求他源图片在图注中注明 "Figure from …"。
- 数据出处包括来源、获取日期、版本或快照、变换步骤；W3C PROV 把出处建模为实体、活动与代理之间的关系，可作字段参考。
- 参考文献回链到引用处；外链附访问日期，重要外链保留归档。Hohman 等 (2020) 指出，web 技术的变化可能在几年内让交互文章失效，Parametric Press 为每篇文章提供 WARC 归档。

### 3.7 可复现性：代码、数据与环境

- Sandve 等 (2013) 的十条规则（记录每个结果如何产生、归档外部程序的确切版本、为含随机性的分析记录种子、保存图背后的原始数据、连接文字陈述与结果等）可以直接转成 Reproducibility panel 的字段：代码仓库与提交哈希、数据 DOI 或版本、环境锁定文件、运行命令、硬件与耗时、种子。机器学习场景参考 Pineau 等 (2021) 报告的 NeurIPS 可复现性检查清单；数据发布参考 FAIR 原则（可发现、可访问、可互操作、可重用；Wilkinson 等 2016）。
- 区分"页面内可复算"（解析模型、轻量计算，如现有的 `signal.js`）与"需要外部资源才能复现"，并分别标注。
- 代码嵌入叙事可以追溯到 Knuth 的文学化编程 (1984)。但 Rule 等 (2018) 对计算笔记本的研究显示，探索与解释之间存在张力：发布的页面应是整理后的解释，不是探索记录的直接导出。

### 3.8 版本化

- 每页显示首次发布与最后修订日期；文档与 API 用语义化版本，文章用日期版本。
- 设"更新与更正"一节，列出实质性修改；Distill 的文章附有更正记录与完整差异链接。
- 标题锚点不随措辞改变；被引用的公式与图编号在修订后保留，否则说明新旧对应。
- 文档页注明"最后验证于某版本"；弃用说明附时间表与替代方案。
- 交互内容记录依赖版本；单文件导出（`scripts/export.py`）兼作归档快照。

## 4. 类型矩阵

图（示意图、照片、原文图等非数据图形）、公式、代码、数据可视化、动效、交互按 0–3 计：0 不需要，1 偶尔，2 常用，3 核心。动效一栏不含所有页面都有的操作反馈。打印重要性分低、中、高。矩阵是典型位置，不是规定。

| 类型 | 密度 | 路径 | 图 | 公式 | 代码 | 数据可视化 | 动效 | 交互 | 打印 |
|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| Blog | 低–中 | 线性 | 2 | 0 | 0–1 | 1 | 1 | 1 | 中 |
| Research Idea | 中 | 线性（链式） | 3 | 2 | 0–1 | 1 | 1 | 1–2 | 中 |
| Paper Notes | 中–高 | 主线 + 跳读 | 3 | 2–3 | 1 | 2 | 1 | 1 | 中 |
| Academic Article | 高 | 主线 + 跳读 | 3 | 3 | 1–2 | 2–3 | 0–1 | 1 | 高 |
| Technical Tutorial | 中 | 步骤 | 2 | 1 | 3 | 1 | 1 | 2 | 中 |
| Engineering Docs | 高 | 查阅 | 1–2 | 0–1 | 3 | 0–1 | 0 | 2 | 低 |
| Course Notes | 中 | 线性 + 回查 | 3 | 2–3 | 1–2 | 1–2 | 1–2 | 2 | 高 |
| Data Report | 中–高 | 结论 → 核对 | 2 | 1 | 0–1 | 3 | 1 | 2 | 中–高 |
| Project Review | 中 | 结论 → 时间 | 2 | 0 | 0–1 | 2 | 1 | 1–2 | 中 |
| Explorable Explanation | 中 | 引导 → 开放 | 3 | 2 | 1 | 2 | 2 | 3 | 低 |
| Scrollytelling | 低–中 | 作者引导 → 开放 | 3 | 0–1 | 0 | 3 | 3 | 2 | 低 |
| Simulation / Lab | 中–高 | 探索 | 3 | 2 | 1–2 | 3 | 2–3 | 3 | 低 |
| Visual Essay / Showcase | 低 | 线性或浏览 | 3 | 0 | 0 | 0–1 | 2 | 1–2 | 低 |
| Dataset / Model Card | 高 | 查阅 | 1 | 0–1 | 1 | 2 | 0 | 1 | 中 |
| Changelog | 高 | 查阅（新 → 旧） | 0 | 0 | 2 | 0 | 0 | 1–2 | 低 |
| Timeline / Archive | 中–高 | 概览 → 筛选 → 细节 | 2 | 0 | 0–1 | 2 | 1 | 2–3 | 中 |

矩阵显示三条规律：

1. **动效等级与打印重要性大致反向**。打印重要性高的 Academic 与 Course Notes 要求所有动态内容都有静态终态；动效等级高的 Scrollytelling 与 Lab 需要专门设计的静态替代（故事板、参数快照）。
2. **高密度类型都依赖稳定的字段与标题顺序**，而非视觉装饰（Docs、Card、Changelog、Academic），这是"查找"任务的共性。
3. **公式与代码等级同时偏高的类型**（Academic、Course Notes、Lab、Tutorial）共享"定义—实现—结果同源"的需求，是跨类型抽象组件最合适的位置。

## 5. 对 html-style 的含义

### 5.1 一个栅格，多种构图

Müller-Brockmann 说网格系统是"辅助而非保证"，要经过练习才能用好；Gerstner 的《Designing Programmes》主张"不为问题提供解答，而为解答设计程序"。落到本系统：统一的是栅格度量、字体角色、颜色、线条与动效气质，页面结构则由一组命名通道的配置决定。

建议在共享栅格中命名五条通道：`rail`（导航或目录）、`text`（阅读列）、`margin`（边注与小图）、`wide`（突破阅读列的图）、`full`（全幅）。实现上可用 CSS Grid 的命名网格线，让组件声明自己落在哪条通道；窄屏时各通道按 DOM 顺序合并为单列。布局就是通道配置：

| 布局 | 通道与行为 | 主要服务 | 为什么需要 | html-style 中的实现 |
|---|---|---|---|---|
| L1 Essay | text + margin，图可进 wide/full | Blog、Research Idea、视觉随笔的文字段 | 线性论证需要稳定行长，旁支要就近又不打断 | `.hs-article` + `.hs-annotated` 侧注 |
| L2 Long-form | rail + text + margin + wide | Academic、Paper Notes、Course Notes | 长文需要随机访问与位置感 | `.hs-shell--longform` + `.hs-rail--sticky` |
| L3 Sticky stage | 步骤文本 + sticky 舞台 | Scrollytelling、机制讲解 | 同一对象要经历多个阶段 | `.hs-scrolly` |
| L4 Procedure | text + wide 代码与输出，步骤导航 | Tutorial、how-to | 读者在页面与工具间往返，需要稳定的步骤锚点 | `ol.hs-steps` + `.hs-code` / `.hs-terminal` + `.hs-checkpoint` |
| L5 Docs shell | 导航 rail + text + 本页目录 rail，可加示例栏 | Engineering Docs、API 参考 | 高密度查阅需要持续导航 | `.hs-shell--docs` + `.hs-rail--toc` |
| L6 Workbench | 控件、舞台、读数三区，同一视口 | Lab、大型可探索图 | 操作与结果必须同时可见 | `.hs-workbench` |
| L7 Briefing | 结论与 KPI 横带 → text + wide 图 → 明细表 | Data Report、Project Review | 决策读者先要答案再核对 | `.hs-briefing` + `.hs-kpis` |
| L8 Spec sheet | text + 固定字段的定义列表与表 + 本页目录 | Dataset/Model Card、API 条目 | 字段顺序稳定是查阅的前提 | `dl.hs-spec` |
| L9 Exhibit | full/wide 的可变尺度媒体 + 展签 | Showcase、作品集 | 作品的比例与尺度本身就是内容 | `.hs-exhibit`（`data-span` / `data-offset`） |
| L10 Chronicle | 时间轴 + 分面 + 详情窗格 | Archive、Changelog、Project Review | 顺序与间隔本身是信息 | `.hs-chronicle` + `ol.hs-timeline` |

### 5.2 需要增补的 Pattern

现有 [Pattern 索引](../../skills/html-style/references/patterns.md) 已覆盖连续论证 + 插页、问题—机制—证据、旁注与深读、媒体—文字互证、参数—结果共视、执行轨迹回放、Sticky 解释、代码与可运行结果、直接操控、数据视图 + 明细、时间轴 + 细节、生成式视觉、展览与演示。按本图谱建议增补：

| Pattern | 服务的任务 | 组合 | 主要类型 |
|---|---|---|---|
| Argument spine | 核验 | 链摘要 + 沿链展开的标题 + 每环跳转 | Research Idea、Paper Notes、Academic |
| Claim–evidence pair | 核验 | 主张句与证据对象双向链接 + 强度标签 + 就地限定 | 全部研究类、Data Report |
| Definition on demand | 跟随论证、学习 | 首现定义 + 符号回看 + 记号表 | Academic、Course Notes、Paper Notes |
| Setup → result → ablation | 核验、比较 | 设置表、结果表、消融矩阵共用一套条件与 id | Paper Notes、Academic、Benchmark |
| Answer-first briefing | 判断并行动 | 结论 + KPI + 关键图 → 证据节 → 明细 | Data Report、Project Review |
| Martini glass | 被说服 → 探索 | 作者叙事 → 开放探索视图 → 方法 | Scrollytelling、Explorable |
| Predict then reveal | 学习 | 读者先预测（画线或选择），再显示数据并解释差异 | Course Notes、数据故事 |
| Worked example → variant | 学习与保持 | 例题 → 变式练习 → 提取练习 ⟲ 定义 | Course Notes、Tutorial |
| Decision record | 判断并行动 | 背景、备选、决定、后果、状态 | Project Review、Research Idea、Docs |
| Change → impact → action | 判断并行动 | 变更条目 → 影响范围 → 迁移步骤与示例 | Changelog |
| Layered reading | 跟随论证与探索之间 | 扫读层（标题与结论）、照读层（正文）、调整层（作者的可调例子）、自建层（开放模型） | Explorable、Academic |
| Storyboard fallback | 全部动态内容 | 每个动态状态输出一张静态图与说明，供打印、无 JS 与减少动态时阅读 | Scrollytelling、Lab、Explorable |

初稿提出的反事实论证、证据回放、参与式数据文章、浏览器仪器、声音化叙事与可追溯档案仍留在 Experiment 层；按 [演进机制](../../skills/html-style/references/design/evolution.md)，在第二个不同场景证明可复用后再晋升。

### 5.3 组件：共享与专属

组件按读者任务分层，而不是按内容名称分层。服务跟随论证、核验与查找的单元几乎所有类型都需要。

- **核心层（所有类型）**：Prose column、Heading scaffold（有信息量的层级，支撑 layer-cake 扫读）、Metadata header（日期、版本、篇幅、状态）、Figure + caption + source note、Figure breakout、Data table、Sidenote / Footnote、Inline citation + Bibliography、Callout（说明、警示、关键结论等语义）、Disclosure、Code block、Equation、TOC 与锚点、Lightbox、Status message、Claim-strength label，以及每个组件的打印与静态终态。Claim-strength label 放进核心层，是因为 Blog、Data Report、Project Review 同样要区分事实与判断；它默认不强制显示。
- **研究族**：Summary card、Definition block、Notation table、Assumption list、Theorem/Proof、Hypothesis/Prediction、Claim–evidence pair、Setup table、Ablation matrix、Uncertainty display、Limits block、Reproducibility panel、Provenance block、Figure annotation layer。
- **操作族（教程、文档、实验台）**：Prerequisite box、Step procedure、Checkpoint、Terminal/Output、Troubleshooting、Parameter table、API signature、Example pane、Tabs、Version badge、Deprecation notice、Parameter control、Readout、Playback controls、Preset/Reset。
- **数据族（报告、故事、实验台、档案）**：KPI strip、Chart with annotation layer、Small multiples、Comparison matrix、Sortable/filterable table、Facet filter、Method & denominator note、Data download。
- **类型专属**：Worked example、Exercise + Solution、Retrieval check、Concept map（课程）；Decision record、Goal-vs-outcome table、Action items（复盘）；Exhibit label、Gallery navigation（展示）；Spec sheet、Disaggregated evaluation table（数据集与模型卡）；Release entry、Migration steps、Version range filter（变更日志）；Chronicle axis、Detail pane（档案）；Reactive variable（可探索解释）；Snapshot compare（实验台）。

以上清单中，html-style 已实现：边注与 margin 通道、行内引用与参考文献、主张强度标签、定义块与记号表、实验设置卡与消融表、步骤与检查点，以及打印规则（打印前展开 `details`、外链显示网址、边注内联）。不确定性的专门编码（分位点图、HOPs）尚未实现，见 [components/index.md](../../skills/html-style/references/components/index.md) 的“需求中有、但没有实现的组件”。语义上，脚注与参考文献可使用 DPUB-ARIA 角色（如 `doc-noteref`、`doc-footnote`、`doc-biblioref`、`doc-bibliography`）。族共享层的晋升同样遵循演进机制。

### 5.4 动效与交互：帮助理解还是分心

总判据来自 Tversky、Morrison 与 Bétrancourt (2002) 的两条原则。一致性原则：外部表征的结构与内容应对应期望形成的内部表征，动画的"随时间变化"要对应概念中真实的变化。感知原则：表征必须能被准确地感知和理解，即足够慢、足够清楚。他们认为动画常常败在后者，并建议让学习者控制速度、暂停与回看。Höffler 与 Leutner (2007) 的元分析发现，教学动画整体上优于静态图；当动画是表征性而非装饰性的，或学习内容是程序性与运动技能时，优势更大。

| 用途 | 帮助理解的条件 | 有害的情形 | 依据 |
|---|---|---|---|
| 状态变化与过程（算法步进、物理过程、操作步骤） | 变化本身就是要理解的内容；可暂停、单步、回看 | 过快；多处同时变化；只能完整观看 | Tversky 等；Mayer；Höffler & Leutner |
| 视图间过渡（排序、筛选、换图型） | 分阶段，保持对象身份，终态可读 | 一次插值多个属性；过渡中途才完整 | Heer & Robertson |
| 趋势比较 | 演示与讲述 | 分析任务中比静态轨迹与 small multiples 更慢、更易错 | Robertson 等 |
| 不确定性 | 抽样动画，配暂停与静态替代 | 无法停下来读取 | Hullman 等 2015 |
| 滚动叙事 | 离散步骤，每步一个观察 | 劫持滚动；手机上过高的 sticky | Segel & Heer；Hohman 等 |
| 参数交互 | 问题空间大于作者能静态列举的例子；默认视图即主结论 | 没有问题的控件；主结论只能经交互得到 | Victor；Hohman 等 |
| 按需细节 | 补充信息（定义、精确数值） | 必要信息只在 tooltip 或悬停中 | Shneiderman；Tse（转引） |
| 氛围与装饰 | 章节开场、品牌氛围；可暂停，减少动态时静止 | 持续在正文背后运动 | WCAG 2.2.2 |

可访问性底线（WCAG 2.2）：自动开始、持续超过 5 秒、且与其他内容并列的运动必须可以暂停、停止或隐藏（2.2.2）；交互触发的动画应能关闭（2.3.3，AAA，作为目标）；拖动操作要有不需拖动的单指针替代（2.5.7）；内容在 320 CSS px 宽度下无需二维滚动即可阅读，数据表、图等必须保持二维布局的内容除外（1.4.10）；sticky 头部不得完全遮住获得焦点的元素（2.4.11）。

交互还有制作成本。Hohman 等 (2020) 提醒，不是所有内容都需要交互，最坏的情况是交互分散注意力或无人使用；Distill 编辑部在 2021 年宣布暂停时指出，这类文章的主要瓶颈是制作工作量，以及科学与设计专长的罕见组合。html-style 因此把交互预算留给 E 轴最高的段落，其余部分用静态的好图解决。

### 5.5 五条最重要的设计含义

1. **主任务决定骨架，类型名不决定**。Skill 先判定主任务与九轴位置，再选布局。同名内容可以落到不同布局；混合内容由主任务定骨架，辅任务走旁路。
2. **用命名通道的栅格加布局配置，代替页面模板**。品牌一致性来自度量、字体角色、颜色、线条与动效气质；结构差异来自激活哪些通道、图在哪里突破、导航是否持续。
3. **把研究论证链做成组件，而不只是写作建议**。主张与证据双向链接、强度标签、就地限定、设置表与消融矩阵、记号表，让"问题→机制→证据→边界"与"事实和推断分离"变得可以检查。
4. **静态终态优先**。默认视图承载主结论；打印、无 JS、减少动态时内容完整；动效只表达本身就是信息的变化，分析性比较用并置而不用动画。
5. **边注通道是缺失的关键基础件**。Blog、Academic、Paper Notes、Course Notes 都需要"就近而不打断"的旁支：宽屏进 margin 通道，窄屏回落到段后，打印转为脚注。

此外，画像中的"首屏"与"失败"两栏可以转成 Skill 的检查清单与静态 lint，例如：图注是否有来源；数值是否有单位与分母；首屏结论是否带强度标签；是否存在只在 tooltip 中出现的内容；减少动态与打印时是否有回退。

### 5.6 开放问题

1. **任务判定**：Agent 应自行推断主任务，还是向用户确认？混合内容的判定规则需要用真实稿件检验。
2. **强度标签**：四级是否足够，"引述"是否单列，标注密度怎样控制，需要试写两三篇真实研究笔记后评估。
3. **作用域**：课程级的共享记号表与参考文献，如何与单文件导出共存？
4. **公式管线**：现有 MathML 满足示例；大量 LaTeX 来源时引入本地预渲染的条件已列于 [工程研究](engineering-research.md)，尚未实现。
5. **手机上的宽图与宽表**：转置、局部横滚、分步聚焦，哪种更好？Hohman 等指出手机端叙事布局的证据不足，需要本项目自己做小型可用性检查。
6. **打印与 PDF**：学术与课程内容是否需要专门的分页版式（页眉页脚、交叉引用页码、`break-inside` 规则）？
7. **长期可读**：单文件导出加默认状态快照是否足够，还是需要 WARC 式归档？
8. **效果评估**：交互文章的有效性缺乏充分实证（Hohman 等 2020）。html-style 是否应在示例中加入理解检查，以评估自己的 Pattern？
9. **自动检查的边界**：哪些失败模式可以静态 lint，哪些必须靠浏览器渲染或人工阅读判断？

### 5.7 选模式的判据与品牌边界（沿用初稿）

- 论点需要前置解释时保持连续段落；并列候选、维度相同时用表。
- 信息依赖空间邻接时用图，依赖时间顺序时用回放，依赖参数变化时用可操纵模型。
- 横向探索适合彼此没有先后关系的作品与对象；因果论证保持纵向路径。
- 全屏体验只在主视觉本身承担主要信息时成立；密集查找与长文阅读需要稳定导航和可扫视的内容。
- 高密度不等于小字号：先减少重复装饰、合并标签、让表和图承担比较，再调整间距。
- 新内容同时改变"用户动作、信息关系、空间组织"中两项以上时，才探索新 Pattern；只改变色彩或圆角，通常不需要。

统一的是粉紫页底、白色阅读面、紫色操作反馈、字体角色、圆角/细线/焦点语言与动效气质；可变的是通道配置、栏数、首屏构图、媒体尺度、密度、导航持续性与交互深度。数据颜色由语义决定，作品图片保持本色：属于同一品牌，不等于每张图都染成紫色。

## 6. 参考文献与核对级别

**核**：2026-11-23 打开原文、官方页面、出版方资料，或检索到的原文摘录，核对了正文所引的内容。**书**：依据公认的书目信息引用，未重新打开原文。**转**：只经二手来源核对。

**排版、平面与展陈**

- Bringhurst, R. *The Elements of Typographic Style*（初版 1992），§2.1.2 "Choose a comfortable measure"。核（经 webtypography.net 对该节的转录）
- Gerstner, K. *Programme entwerfen / Designing Programmes*. Niggli, 1964。核
- Müller-Brockmann, J. *Grid Systems in Graphic Design / Raster Systeme für die visuelle Gestaltung*. Niggli, 1981。核（出版方介绍）
- Serrell, B. *Exhibit Labels: An Interpretive Approach*. AltaMira Press, 1996。书
- Willberg, H. P., & Forssman, F. *Lesetypografie*. Verlag Hermann Schmidt, 1997。核（目录扫描）

**信息设计、可视化与交互出版**

- Brehmer, M., Lee, B., Bach, B., Riche, N. H., & Munzner, T. Timelines Revisited: A Design Space and Considerations for Expressive Storytelling. *IEEE TVCG* 23(9), 2017, 2151–2164。核
- Cleveland, W. S., & McGill, R. Graphical Perception: Theory, Experimentation, and Application to the Development of Graphical Methods. *JASA* 79(387), 1984, 531–554。书
- Correll, M., & Gleicher, M. Error Bars Considered Harmful: Exploring Alternate Encodings for Mean and Error. *IEEE TVCG* 20(12), 2014, 2142–2151。核
- Distill Editorial Team. Distill Hiatus. *Distill*, 2021, doi:10.23915/distill.00031。核
- Heer, J., & Robertson, G. Animated Transitions in Statistical Data Graphics. *IEEE TVCG* 13(6), 2007, 1240–1247。核
- Heer, J., & Shneiderman, B. Interactive Dynamics for Visual Analysis. *CACM* 55(4), 2012, 45–54。核
- Hohman, F., Conlen, M., Heer, J., & Chau, D. H. Communicating with Interactive Articles. *Distill*, 2020, doi:10.23915/distill.00028。核（读取正文约前三分之二，包括五种 affordance 与创作挑战两节；其中对 McKenna 等、Zhi 等研究与 Quantum Country 的描述按该文转述）
- Hullman, J., & Diakopoulos, N. Visualization Rhetoric: Framing Effects in Narrative Visualization. *IEEE TVCG* 17(12), 2011, 2231–2240。核
- Hullman, J., Resnick, P., & Adar, E. Hypothetical Outcome Plots Outperform Error Bars and Violin Plots for Inferences about Reliability of Variable Ordering. *PLOS ONE* 10(11), 2015, e0142444。核
- Kay, M., Kola, T., Hullman, J. R., & Munson, S. A. When (ish) is My Bus? User-centered Visualizations of Uncertainty in Everyday, Mobile Predictive Systems. *CHI 2016*, 5092–5103。核
- Munzner, T. *Visualization Analysis and Design*. A K Peters/CRC Press, 2014，第 3 章。核（作者讲义）
- Nielsen Norman Group. Pernice, K. F-Shaped Pattern of Reading on the Web: Misunderstood, But Still Relevant (Even on Mobile), 2017；Text Scanning Patterns: Eyetracking Evidence。核
- Robertson, G., Fernandez, R., Fisher, D., Lee, B., & Stasko, J. Effectiveness of Animation in Trend Visualization. *IEEE TVCG* 14(6), 2008, 1325–1332。核
- Segel, E., & Heer, J. Narrative Visualization: Telling Stories with Data. *IEEE TVCG* 16(6), 2010, 1139–1148。核
- Shneiderman, B. The Eyes Have It: A Task by Data Type Taxonomy for Information Visualizations. *Proc. IEEE Symposium on Visual Languages*, 1996, 336–343。核
- Tse, A. Malofiej 24（2016）演讲中的视觉叙事规则。转（Datawrapper Academy 与 Dominikus Baur 的转载；未见原始幻灯片）
- Tufte, E. R. *Beautiful Evidence*. Graphics Press, 2006（分析设计原则；边注版式见其系列著作）。书
- Tversky, B., Morrison, J. B., & Bétrancourt, M. Animation: Can It Facilitate? *IJHCS* 57(4), 2002, 247–262。核
- Victor, B. Explorable Explanations, 2011（含 2024 年附记）。核；Up and Down the Ladder of Abstraction, 2011。书

**科学写作、论证与研究实践**

- Agarwal, R., Schwarzer, M., Castro, P. S., Courville, A., & Bellemare, M. G. Deep Reinforcement Learning at the Edge of the Statistical Precipice. *NeurIPS 2021*。书
- Belia, S., Fidler, F., Williams, J., & Cumming, G. Researchers Misunderstand Confidence Intervals and Standard Error Bars. *Psychological Methods* 10(4), 2005, 389–396。书
- DARPA. The Heilmeier Catechism。核
- Gebru, T., et al. Datasheets for Datasets. *CACM* 64(12), 2021, 86–92。核（七个章节名中三个依据书目记忆）
- Gopen, G. D., & Swan, J. A. The Science of Scientific Writing. *American Scientist* 78(6), 1990, 550–558。书
- Henderson, P., Islam, R., Bachman, P., Pineau, J., Precup, D., & Meger, D. Deep Reinforcement Learning that Matters. *AAAI 2018*。书
- Keshav, S. How to Read a Paper. *ACM SIGCOMM CCR* 37(3), 2007, 83–84。核
- Knuth, D. E. Literate Programming. *The Computer Journal* 27(2), 1984, 97–111。书
- Lipton, Z. C., & Steinhardt, J. Troubling Trends in Machine Learning Scholarship. arXiv:1807.03341, 2018；*ACM Queue*, 2019。核
- Mastrandrea, M. D., et al. Guidance Note for Lead Authors of the IPCC Fifth Assessment Report on Consistent Treatment of Uncertainties. IPCC, 2010。核
- Mensh, B., & Kording, K. Ten Simple Rules for Structuring Papers. *PLOS Computational Biology* 13(9), 2017, e1005619。书
- Mitchell, M., et al. Model Cards for Model Reporting. *FAT\* 2019*。核
- Olah, C., & Carter, S. Research Debt. *Distill*, 2017, doi:10.23915/distill.00005。核
- Pineau, J., et al. Improving Reproducibility in Machine Learning Research (A Report from the NeurIPS 2019 Reproducibility Program). *JMLR* 22(164), 2021。书
- Rule, A., Tabard, A., & Hollan, J. D. Exploration and Explanation in Computational Notebooks. *CHI 2018*。书
- Sandve, G. K., Nekrutenko, A., Taylor, J., & Hovig, E. Ten Simple Rules for Reproducible Computational Research. *PLOS Computational Biology* 9(10), 2013, e1003285。核
- Swales, J. M. *Genre Analysis: English in Academic and Research Settings*. Cambridge University Press, 1990。书
- Toulmin, S. *The Uses of Argument*. Cambridge University Press, 1958。书
- Wilkinson, M. D., et al. The FAIR Guiding Principles for Scientific Data Management and Stewardship. *Scientific Data* 3, 2016, 160018。书

**学习科学**

- Carroll, J. M. *The Nurnberg Funnel: Designing Minimalist Instruction for Practical Computer Skill*. MIT Press, 1990。书
- Dunlosky, J., Rawson, K. A., Marsh, E. J., Nathan, M. J., & Willingham, D. T. Improving Students' Learning With Effective Learning Techniques. *Psychological Science in the Public Interest* 14(1), 2013, 4–58。书
- Höffler, T. N., & Leutner, D. Instructional Animation versus Static Pictures: A Meta-analysis. *Learning and Instruction* 17(6), 2007, 722–738。核
- Kalyuga, S., Ayres, P., Chandler, P., & Sweller, J. The Expertise Reversal Effect. *Educational Psychologist* 38(1), 2003, 23–31。书
- Mayer, R. E. *Multimedia Learning*, 2nd ed. Cambridge University Press, 2009。核（出版方前言与目录）
- Roediger, H. L., & Karpicke, J. D. Test-Enhanced Learning: Taking Memory Tests Improves Long-Term Retention. *Psychological Science* 17(3), 2006, 249–255。书

**文档、知识组织、工程实践与标准**

- Bates, M. J. The Design of Browsing and Berrypicking Techniques for the Online Search Interface. *Online Review* 13(5), 1989, 407–424。书
- Beyer, B., Jones, C., Petoff, J., & Murphy, N. R. (eds.) *Site Reliability Engineering*. O'Reilly, 2016，"Postmortem Culture: Learning from Failure" 一章。书
- Keep a Changelog（keepachangelog.com）。书
- Nygard, M. Documenting Architecture Decisions, 2011。书
- Procida, D. Diátaxis（diataxis.fr，含 "The compass"）。核
- Ranganathan, S. R. *Colon Classification*, 1933。书
- Semantic Versioning 2.0.0（semver.org）。书
- W3C. PROV-DM: The PROV Data Model, 2013。书
- W3C. Web Content Accessibility Guidelines (WCAG) 2.2。核
- W3C. Digital Publishing WAI-ARIA Module (DPUB-ARIA)。书
