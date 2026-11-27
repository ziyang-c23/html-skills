#!/usr/bin/env python3
"""Generate the catalogue sections of references/design/tokens.md from assets/css/tokens.css.

    python3 scripts/gen_token_catalog.py            # print a summary (counts, problems)
    python3 scripts/gen_token_catalog.py --write    # rewrite the generated blocks in tokens.md
    python3 scripts/gen_token_catalog.py --check    # exit 1 if tokens.md is stale or a token lacks a usage line

Standard library only; reads tokens.css, assets/css/**, assets/js/*.js, assets/templates/*.html.
What is generated (between `<!-- gen:NAME -->` / `<!-- /gen:NAME -->` markers in tokens.md):
  tiers        tier table with counts (primitive / semantic / print-only / overrides)
  catalogue    count per category + one table per category; colours resolved for light and dark
               (light-dark(), color-mix(in oklab …), oklch(), var() chains — the browser's own rules)
  overrides    the reduced-motion override list (both blocks must agree) and the print block
  hs-vars      component-local custom properties found in the shared CSS/JS, grouped, with default,
               writers and readers taken from the code
  unreferenced semantic tokens that no shared CSS/JS/template references
Values come from the code; the usage text (USAGE, HS_VARS) is written here and must cover every
token / --hs-* variable, otherwise the script fails — so a new token cannot be added silently.
"""
import math, os, re, sys, glob
from collections import OrderedDict, defaultdict


def find_repo():
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        if os.path.exists(os.path.join(d, 'assets', 'css', 'tokens.css')) and os.path.isdir(os.path.join(d, 'references', 'design')):
            return d
        d = os.path.dirname(d)
    sys.exit('cannot find the skill root (assets/css/tokens.css) above ' + __file__)


REPO = find_repo()
TOKENS = os.path.join(REPO, 'assets', 'css', 'tokens.css')
DOC = os.path.join(REPO, 'references', 'design', 'tokens.md')

# ---------------------------------------------------------------------------------------------
# Usage lines — one per token. Keep them about the ROLE; reference facts are generated.
USAGE = {
    # surfaces
    '--color-canvas': '页面底（`html`、`body`）与页眉；表头和冻结列在没有 `--hs-surface` 时的底',
    '--color-surface': '纸面：板、摘要、研究块、设置卡、表单控件、命令菜单',
    '--color-surface-raised': '浮层：popover、modal、drawer；拖动中的重排项、画布卡片、关系图节点',
    '--color-surface-tint': '轻抬升区（窄屏侧注、`.hs-aside`、行内目录、`.hs-output`）；夜色表面（发光板、视口、终端）的底',
    '--color-surface-well': '凹陷：行内代码、代码标题栏、进度轨道、开关与分段控件底、媒体占位',
    '--color-surface-band': '表头与分组带',
    '--color-surface-inverse': '反色表面：提示框、通知、跳转链接',
    '--color-scrim': '模态遮罩：对话框、抽屉、灯箱、命令菜单的 `::backdrop`',
    # text
    '--color-text': '正文 ink',
    '--color-text-strong': '标题、`strong`、表头、读数、图表直接标注',
    '--color-text-muted': '图注、元数据、侧注、坐标标签、来源行、占位符',
    '--color-text-faint': '只作装饰性文字：排序箭头、分隔符、引用括号、代码行号；浅色下 <4.5:1（见 color.md §10）',
    '--color-text-inverse': '反色表面上的文字；深色格内标签与 halo（`HtmlStyle.chart`）',
    '--color-text-on-accent': '实心强调色上的文字：主按钮、当前页码、热点编号、完成的步骤号',
    # accent & rose
    '--color-accent': '品牌强调：链接、焦点环、主按钮、当前指示、数据焦点系列',
    '--color-accent-strong': '悬停/按下：主按钮底、quiet 按钮文字；引理与推论块',
    '--color-accent-container': '不定进度条的光带；深读层 `[data-layer="deep"]` 的竖线',
    '--color-on-accent-container': 'accent-container 上的文字',
    '--color-accent-quiet': '选中/当前的安静底：选中行、按下的 chip 与按钮、徽标、横幅、命令当前项、示意图焦点节点',
    '--color-on-accent-quiet': 'accent-quiet 上的文字',
    '--color-accent-wash': '悬停状态层（7% 半透明）：表格行、quiet/ghost 按钮、导航链接、tabs',
    '--color-accent-wash-strong': '当前项光晕（13% 半透明）：时间轴当前点、当前步骤、滑杆拇指焦点',
    '--color-accent-surface': '强调底（accent 7% 混入画布）：默认 callout、`.hs-equation:target`、结果表基线行',
    '--color-rose': '第二色相：key callout、洞见研究块；代码类型名经 `--color-code-type` 使用',
    '--color-rose-container': '玫瑰容器',
    '--color-on-rose-container': '玫瑰容器上的文字',
    # links, lines, focus, selection
    '--color-link': '链接文字（= accent）；`.hs-cite`',
    '--color-link-hover': '链接悬停文字（= accent-strong）',
    '--color-link-underline': '链接静止下划线',
    '--color-link-visited': '已访问链接',
    '--color-line': '装饰线：分隔线、引用竖线、浮层边框、时间轴竖线、打印线框',
    '--color-line-subtle': '纸面内发丝线：表格行线、KPI 分隔、面板与代码块边框；图表网格经 `--color-chart-grid`',
    '--color-line-strong': '≥3:1 的控件边框（输入框、开关、chip、quiet 按钮）、表头下边线、示意图节点与连线',
    '--color-focus': '焦点环（= accent）：`:focus-visible`、表单控件、滑杆、分段控件、图内焦点环',
    '--color-selection': '`::selection` 底色',
    '--color-mark': '`<mark>` 底色',
    # status
    '--color-info': '说明 callout、引用类主张、info 徽标与 alert、假设块；代码函数名经 `--color-code-function`',
    '--color-success': '完成、实测类主张、检查点、对比矩阵 ●；代码字符串经 `--color-code-string`',
    '--color-warning': '警示、推测类主张、局限与假说块、缺失字段；代码数字经 `--color-code-number`',
    '--color-danger': '错误、反例与失败块、校验错误、删除',
    '--color-info-surface': 'info 底（8% 混入画布）：callout、徽标、alert',
    '--color-success-surface': 'success 底（8%）：callout、徽标、成功状态、例子块、检查点',
    '--color-warning-surface': 'warning 底（9%）：callout、徽标、横幅、alert、局限块',
    '--color-danger-surface': 'danger 底（8%）：callout、出错的输入框、alert、错误状态、反例与失败块',
    '--color-info-line': 'info 装饰边框（55% 混入画布）：引用类主张描边、info alert',
    '--color-success-line': 'success 装饰边框（55%）：实测类主张、成功状态、`.hs-output`',
    '--color-warning-line': 'warning 装饰边框（55%）：推测类主张、横幅、alert、假说块',
    '--color-danger-line': 'danger 装饰边框（55%）：alert、错误状态',
    # data
    '--color-data-1': '类别色 1：藕紫 312°（`.ch-s1`、`.hs-key`、关系图组 1）',
    '--color-data-2': '类别色 2：青绿 180°（`.ch-s2`、关系图组 2）',
    '--color-data-3': '类别色 3：琥珀 60°（`.ch-s3`、关系图组 3）',
    '--color-data-4': '类别色 4：蓝 250°（`.ch-s4`、关系图组 4）',
    '--color-data-5': '类别色 5：玫瑰 354°（`.ch-s5`）',
    '--color-data-focus': '唯一突出的系列：`--hs-series` 的默认值',
    '--color-data-context': '语境灰系列 `.ch-context`；必须直接标注',
    '--color-seq-1': '顺序色阶 1（最低；只作面积）：`.hm-1`',
    '--color-seq-2': '顺序色阶 2（只作面积）：`.hm-2`',
    '--color-seq-3': '顺序色阶 3（只作面积）：`.hm-3`；三维点云',
    '--color-seq-4': '顺序色阶 4（对纸面 ≥3:1 的起点）：`.hm-4`；三维点云',
    '--color-seq-5': '顺序色阶 5：`.hm-5`；三维点云',
    '--color-seq-6': '顺序色阶 6：`.hm-6`；三维点云',
    '--color-seq-7': '顺序色阶 7（最高）：`.hm-7`；三维点云',
    '--color-div-n3': '发散负端 3（玫瑰，最深）',
    '--color-div-n2': '发散负端 2',
    '--color-div-n1': '发散负端 1',
    '--color-div-0': '发散中点（浅灰，不是白）',
    '--color-div-p1': '发散正端 1（冷蓝）',
    '--color-div-p2': '发散正端 2',
    '--color-div-p3': '发散正端 3（最深）',
    '--color-data-hc-1': '高对比数据组 1（= text）',
    '--color-data-hc-2': '高对比数据组 2（= accent）',
    '--color-data-hc-3': '高对比数据组 3（= success）',
    '--color-data-hc-4': '高对比数据组 4（= warning）',
    '--color-data-hc-5': '高对比数据组 5（= info）',
    '--color-chart-grid': '图表网格 `.ch-grid`（= line-subtle）',
    '--color-chart-axis': '图表坐标轴 `.ch-axis`（= line-strong）',
    '--color-chart-label': '刻度与轴文字 `.ch-tick`（= text-muted）',
    # code
    '--color-code-surface': '代码块底 `.hs-code`（= surface）',
    '--color-code-text': '代码正文',
    '--color-code-comment': '注释 `.tok-c`；伪代码注释',
    '--color-code-keyword': '关键字 `.tok-k`；伪代码关键字',
    '--color-code-string': '字符串 `.tok-s`',
    '--color-code-number': '数字 `.tok-n`',
    '--color-code-function': '函数 `.tok-f`',
    '--color-code-type': '类型与属性 `.tok-t`、`.tok-a`；参数表类型',
    '--color-code-line-number': '行号（装饰）',
    '--color-code-highlight': '高亮行 `.hs-line[data-mark]`',
    '--color-code-inserted': '插入行 `.hs-line[data-diff="+"]`',
    '--color-code-deleted': '删除行 `.hs-line[data-diff="-"]`',
    # fonts
    '--font-sans': '叙述声部：正文、标题、界面、图表文字',
    '--font-display': '标题与展示字（= sans）',
    '--font-serif': '沉思声部：导语、引文、摘要、`[data-voice="serif"]` 随笔',
    '--font-mono': '机器声部：只用于代码',
    '--font-math': 'MathML、记号表',
    # type scale
    '--text-2xs': '最小注释字号；热图格内数字的下限',
    '--text-xs': '仪器标签、表头、元数据标签、来源行、徽标、提示框',
    '--text-sm': '图注、侧注、脚注、表格、界面控件、`small`',
    '--text-base': '正文',
    '--text-lg': 'h4、导语、引段、板标题',
    '--text-xl': 'h3、拉引用、研究问题、结论句',
    '--text-2xl': 'h2、洞见数字',
    '--text-3xl': 'h1、`.hs-title`',
    '--text-display': '封面标题 `.hs-title--display`',
    '--text-mega': '巨型章节数字 `.hs-poster__big`',
    '--weight-light': '大号数字：章节号、海报数字',
    '--weight-regular': '正文；单位与元数据标签',
    '--weight-medium': '界面文字、表头、展示标题、当前项',
    '--weight-semibold': '标题、`strong`、`dfn`、标签',
    '--weight-bold': '少量强调符号（✓、!）',
    '--weight-black': '特粗',
    '--leading-display': '展示标题',
    '--leading-heading': 'h1–h6 基础行高（h1 另设 1.12）',
    '--leading-snug': '14px 辅助文字（≈20px）',
    '--leading-body': '正文（17px 时 ≈30px = 1L）',
    '--leading-code': '代码块',
    '--tracking-display': '展示标题（中文改为 -0.01em）',
    '--tracking-heading': 'h1–h6（h1 另设 -0.02em）',
    '--tracking-cjk-heading': '中文 h2–h4：`:is(h2, h3, h4):lang(zh)`',
    '--tracking-label': '标签字距',
    '--tracking-caps': '全大写字距；不用于眉题',
    '--measure': '拉丁正文行长（≈80 字符）',
    '--measure-cjk': '中文正文行长（≈40 字）',
    '--measure-narrow': '窄栏：`data-measure="narrow"`、滚动叙事步骤',
    '--measure-caption': '图注最大宽度',
    # space
    '--space-0': '零',
    '--space-1': '4px：极小间隙',
    '--space-2': '8px：控件内部',
    '--space-3': '12px：图注与图、单元格',
    '--space-4': '16px：标题之后、卡片内边距',
    '--space-5': '20px = ⅔L：段距',
    '--space-6': '30px = 1L：基本单位',
    '--space-7': '40px：元数据项、时间轴缩进',
    '--space-8': '60px = 2L：h3 之前',
    '--space-9': '90px = 3L：h2 之前、分隔符上下',
    '--space-10': '120px = 4L：字体封面顶部',
    '--space-11': '180px = 6L',
    '--space-flow': '流式容器中相邻块的默认间距',
    '--space-block': '图、代码、表、板等块的前后间距（流式）',
    '--space-section': '章节与色带上下（流式）',
    '--gutter': '页面两侧留白（流式）',
    '--lane-rail': '外壳导航栏宽',
    '--lane-margin': '边栏通道宽（≥1200px）',
    '--lane-gap': '外壳列距；text 与边栏之间',
    '--lane-bleed': '≥1200px 时 wide 通道的单侧外扩',
    '--container-max': '外壳、页眉与页脚最大宽',
    '--header-height': '页眉高度，sticky 偏移的基准（打印时为 0）',
    '--scroll-offset': '锚点与焦点滚动的顶部留白（`html` 的 `scroll-padding-top`）',
    '--bp-sm': '断点 480（只作文档与 JS 参考，媒体查询写字面值）',
    '--bp-md': '断点 768',
    '--bp-lg': '断点 1024',
    '--bp-xl': '断点 1200',
    '--bp-2xl': '断点 1440',
    '--radius-xs': '焦点环、行内代码、kbd、mark、复选框',
    '--radius-sm': '侧注、提示框、tab、重排把手',
    '--radius-md': '输入框、callout、表格包裹、命令项、读数',
    '--radius-lg': '卡片、代码块、图片、摘要、窄屏的板',
    '--radius-xl': '板、对话框、视口、命令菜单',
    '--radius-2xl': '海报 `.hs-poster`',
    '--radius-full': '胶囊按钮、chip、徽标、进度条',
    '--border-hairline': '1px 发丝线宽：常规细边框、表格线、冻结列分隔线',
    '--border-strong': '粗线宽',
    '--border-accent': '4px 强调竖条（callout、定理、洞见）',
    '--focus-width': '焦点环线宽',
    '--focus-offset': '焦点环偏移',
    '--shadow-ink': '阴影墨色；表格横向滚动阴影',
    '--shadow-raised': '轻浮起：回到顶部、热点、分段控件选中项、滑杆拇指',
    '--shadow-overlay': '浮层：popover、通知、提示框、浮动导航',
    '--shadow-modal': '模态：对话框、抽屉、命令菜单',
    '--opacity-disabled': '禁用控件',
    '--opacity-texture': '纹理强度上限（发光板点阵）',
    '--z-below': '装饰底层：发光板点阵 `::before`',
    '--z-raised': '局部抬起：粘性表头与冻结列、视口叠加控件、滚动叙事舞台',
    '--z-sticky': '回到顶部、浮动导航',
    '--z-header': '页眉',
    '--z-overlay': 'popover、提示框',
    '--z-modal': '模态层',
    '--z-toast': '通知区',
    '--z-skip': '跳转链接',
    '--graphic-stroke': '示意图节点与连线',
    '--graphic-stroke-bold': '强调连线、激活节点',
    '--icon-sm': '16px 图标',
    '--icon-md': '20px 图标：图标按钮、页眉切换、回到顶部',
    '--icon-lg': '24px 图标',
    '--icon-stroke': '图标线宽约定（SVG 属性里写字面值 1.75）',
    '--ratio-wide': '16:9（`.hs-media` 默认）',
    '--ratio-classic': '3:2',
    '--ratio-square': '1:1',
    '--ratio-portrait': '4:5',
    '--ratio-cinema': '21:9（图片封面）',
    '--target-min': '最小目标 24px（WCAG 2.5.8）；表单控件最小高',
    '--target-comfort': '主要与触控目标 44px',
    # motion
    '--duration-feedback': 'L1 按压、勾选、复制',
    '--duration-fast': 'L1 悬停；L2 退出',
    '--duration-state': 'L2 展开、tabs、popover、通知进入',
    '--duration-scene': 'L3 视图切换、灯箱、重排；滚动揭示',
    '--duration-narrative': 'L4 一段叙事或数据步',
    '--duration-story': 'L4 单次连续序列上限',
    '--duration-ambient': 'L5 环境循环周期',
    '--duration-loop': 'L5 小循环的最短周期：直播点、示意图流动线',
    '--duration-spin': '忙碌指示转一圈（功能性，不是环境动效）',
    '--duration-shimmer': '骨架屏微光扫过一次',
    '--duration-follow': 'L0 指针跟随的平滑（倾斜卡片）',
    '--duration-spring-fast': '开关拇指（ζ0.9）',
    '--duration-spring': 'tabs 指示条、抽屉、倾斜回位',
    '--duration-spring-slow': '大面板',
    '--duration-spring-expressive': '场景级强调',
    '--ease-standard': '默认：起止都在屏内的变化、颜色与透明度',
    '--ease-enter': '进入视图；`HtmlStyle.tween` 的 `\'out\'` 缓动',
    '--ease-exit': '永久离开',
    '--ease-in-out': '需要追踪的对象：数据、重排、view-transition group；`HtmlStyle.tween` 的默认缓动',
    '--ease-linear': '恒速：`HtmlStyle.tween` 的 `\'linear\'` 缓动；滚动时间线、进度',
    '--ease-spring': '空间变化（只用于 transform）',
    '--ease-spring-expressive': '场景级空间强调（只用于 transform）',
    '--stagger-dense': '列表、表格逐项错开',
    '--stagger-step': '展示短语逐段错开',
    '--stagger-window': '错开总窗口上限',
    '--stagger-lead': '文字揭示第一个短语前的停顿',
    '--travel-nudge': '2px 微移：提示框进出',
    '--travel-small': '8px：浮层、通知、对话框进出；环境漂移幅度',
    '--travel-medium': '16px：次要内容揭示、回到顶部',
    '--travel-scene': '32px：场景出入',
    '--parallax-distance': '视差上限（只用于装饰层）',
    '--scale-press': '按压缩放',
    '--scale-enter': '对话框进入的起始缩放',
    '--scale-hover': '缩略图悬停放大',
    '--scale-grow': '播放按钮悬停放大',
    '--scale-pop': '按住的开关/滑杆拇指、激活的热点',
    # paper tokens (declared for every medium; used only by print rules)
    '--text-print': 'A4 正文字号',
    '--text-print-note': '打印时侧注与表格字号',
    '--leading-print': '打印正文行高',
    '--border-print': '打印时板、终端、代码块、研究块等的线框',
    '--border-print-note': '打印时内联侧注的左线',
    # added with the code / figure / brand / glyph / SVG text sizes and the layout and stroke tokens
    '--text-code': '代码块、终端、输出、文件树、API 签名与算法伪代码里的等宽正文',
    '--text-code-sm': '代码块文件名栏、终端标题栏与命令菜单快捷键等等宽小字',
    '--text-figure': '`.hs-kpi` 数值（28 → 40px）',
    '--text-cover': '`.hs-cover--split` 封面标题（44 → 84px）',
    '--text-brand': '页头 `.hs-brand` 字标',
    '--text-brand-sm': '窄屏页头的 `.hs-brand` 字标',
    '--text-glyph': '单个控制符号：对比滑杆 ⟷、重排把手 ⠿',
    '--text-glyph-sm': '小号标记符号：目录当前项 ✦、章节分隔 ✦',
    '--text-svg': 'SVG 图表与示意图里的刻度、标注文字（固定 12px，按 SVG 缩放）',
    '--text-svg-lg': 'SVG 节点标签与大号标注（固定 14px，按 SVG 缩放）',
    '--lane-bleed-sm': '768–1199px 时宽通道两侧各外扩的距离',
    '--lane-toc': 'docs 外壳 ≥1440px 时本页目录栏的宽度',
    '--measure-docs': 'longform 与 docs 外壳的正文通道宽（44em）',
    '--border-rule': 'KPI 带顶线、图表基线、决策记录上缘等 1.5px 强调线',
    '--ratio-golden': '`.hs-split` 两栏比例',
    '--weight-shift': '`.hs-weight-shift` 悬停 / 聚焦时的字重',
    '--graphic-stroke-hair': '图表网格、坐标轴与注释线',
    '--graphic-stroke-line': '图表数据线',
}

CATEGORIES = [  # (heading, regex) — first match wins; colour groups resolve light/dark values
    ('画布与表面', r'--color-(canvas|surface(-raised|-tint|-well|-band|-inverse)?|scrim)$'),
    ('文字', r'--color-text'),
    ('强调与玫瑰', r'--color-(accent|on-accent|rose|on-rose)'),
    ('链接、线条、焦点、选区', r'--color-(link|line|focus|selection|mark)'),
    ('状态', r'--color-(info|success|warning|danger)'),
    ('数据与图表', r'--color-(data|seq|div|chart)'),
    ('代码', r'--color-code'),
    ('字体', r'--font-'), ('字号', r'--text-'), ('字重', r'--weight-'), ('行高', r'--leading-'),
    ('字距', r'--tracking-'), ('行长', r'--measure'),
    ('间距', r'--space-|--gutter$'), ('通道与页框', r'--lane-|--container-|--header-|--scroll-'), ('断点', r'--bp-'),
    ('圆角', r'--radius-'), ('线与焦点', r'--border-|--focus-'), ('阴影', r'--shadow-'), ('不透明度', r'--opacity-'),
    ('层级', r'--z-'), ('图形与媒体', r'--graphic-|--icon-|--ratio-|--target-'),
    ('时长', r'--duration-'), ('缓动', r'--ease-'), ('错开', r'--stagger-'), ('位移与缩放', r'--travel-|--parallax-|--scale-'),
]

# Component-local custom properties (rule 3 of tokens.css). Group + one-line role, written here;
# default / writers / readers are read from the code.
HS_GROUPS = OrderedDict([
    ('context', '上下文变量'),
    ('layout', '布局参数（页面可设）'),
    ('param', '组件参数（页面可设，有默认值）'),
    ('internal', '组件内部变量（由变体选择器设置）'),
    ('runtime', '运行时变量（脚本写入，页面不要设）'),
])
HS_VARS = {
    '--hs-surface': ('context', '当前所在表面的底色。纸面板、发光板、callout、研究块、摘要、设置卡、对话框等容器把它设为自己的底色；粘性表头与冻结列用它铺底，未设置时取画布色'),
    '--hs-edge': ('layout', '`.hs-article` 两侧最小留白（外壳内为 0）'),
    '--hs-measure': ('layout', '文本通道宽：`.hs-article`（默认 36em、中文 40em、`data-measure="narrow"`、longform/docs 外壳 44em）与 `.hs-center`'),
    '--hs-bleed-l': ('layout', 'wide 通道左侧外扩（≥768 为 3rem，≥1200 为 `--lane-bleed`）'),
    '--hs-bleed-r': ('layout', 'wide 通道右侧外扩（≥1200 为 0，`data-margin="off"` 时为 `--lane-bleed`）'),
    '--hs-margin': ('layout', '边栏通道宽（≥1200 为 `--lane-margin`）'),
    '--hs-margin-gap': ('layout', 'text 与边栏之间的间距（≥1200 为 `--lane-gap`）'),
    '--hs-rail-w': ('layout', '外壳导航栏宽'),
    '--hs-gap': ('layout', '原语的间距：`.hs-cluster` 默认 `--space-3`、`.hs-stack` `--space-5`、`.hs-switcher` 与 `.hs-grid` `--space-6`、`.hs-split` `--space-8`'),
    '--hs-min': ('layout', '`.hs-grid` 单格最小宽'),
    '--hs-threshold': ('layout', '`.hs-switcher` 由横排切为竖排的容器宽度阈值'),
    '--hs-split-a': ('layout', '`.hs-split` 左列比例（`--golden` 为 1.618fr）'),
    '--hs-split-b': ('layout', '`.hs-split` 右列比例（`--reverse` 为 1.618fr）'),
    '--hs-kpi-count': ('param', '`.hs-kpis` 在 ≥768px 的列数'),
    '--hs-spine-w': ('param', '`.hs-spine` 角色标签列宽（默认 `6.5rem`）'),
    '--hs-table-min': ('param', '表格最小宽，超出时在 `.hs-table-wrap` 内横向滚动'),
    '--hs-chart-min': ('param', '`.hs-chart__canvas--scroll` 里 SVG 的最小绘制宽度（默认 0）；窄于它时图在自己的框里横滚，打印时失效'),
    '--hs-table-max': ('param', '`.hs-table-wrap[data-max]` 的最大高度'),
    '--hs-code-max': ('param', '限高代码块的最大高度'),
    '--hs-columns': ('param', '`.hs-masonry` 列数'),
    '--hs-gallery-min': ('param', '`.hs-gallery` 单格最小宽'),
    '--hs-panel-min': ('param', '`.hs-panels` 单格最小宽'),
    '--hs-viewport-h': ('param', '`.hs-viewport` 最小高度'),
    '--hs-ratio': ('param', '`.hs-media` 宽高比（`data-ratio` 选择 `--ratio-*`）'),
    '--hs-bar-color': ('param', '`.hs-statbar__fill` 颜色'),
    '--hs-value': ('param', '`.hs-statbar__fill` 的比例（0–1）'),
    '--hs-count-w': ('param', '数字滚动 `.hs-count` 的最小宽，防止位数变化时抖动'),
    '--hs-rx': ('param', '`.hs-scene3d__object` 的 X 轴倾角'),
    '--hs-fs': ('param', 'SVG 文字的设计字号，乘以 `--hs-k` 后在任何宽度保持该字号；示意图节点文字与 `.dg-label` 的回退值为 `--text-svg-lg`（14px），`.hm-label` 不低于 `--text-2xs`'),
    '--hs-series': ('param', '数据标记颜色；`.ch-s1`…`.ch-s5`、`.ch-context` 选择类别色'),
    '--hs-wght': ('param', '`.hs-weight-shift` 悬停或聚焦时的目标字重'),
    '--hs-btn-bg': ('internal', '`.hs-button` 底色（各变体与状态改写）'),
    '--hs-btn-fg': ('internal', '`.hs-button` 文字色'),
    '--hs-btn-border': ('internal', '`.hs-button` 边框色'),
    '--hs-c': ('internal', '`.hs-callout` 的状态色（竖条、标题）'),
    '--hs-c-bg': ('internal', '`.hs-callout` 的底色'),
    '--hs-b': ('internal', '`.hs-block` 研究块的类型色'),
    '--hs-b-surface': ('internal', '`.hs-block` 研究块的底色'),
    '--hs-claim-ink': ('internal', '`.hs-claim` 主张标签的文字色'),
    '--hs-claim-line': ('internal', '`.hs-claim` 主张标签的描边色'),
    '--hs-key': ('internal', '句内图例 `.hs-key` 的系列色（`data-series` 选择）'),
    '--hs-shade-start': ('internal', '表格左侧滚动阴影强度（`<number>`，由滚动时间线驱动）'),
    '--hs-shade-end': ('internal', '表格右侧滚动阴影强度（同上）'),
    '--hs-k': ('runtime', 'SVG 文字缩放系数 = viewBox 宽 ÷ 渲染宽（`HtmlStyle.fitText`，限制在 0.5–2.6）'),
    '--hs-kpi-size': ('runtime', '极端长度 KPI 数值的自适应字号（`HtmlStyle.fitKpis` 写入，不低于 12px）'),
    '--hs-fill': ('runtime', '`.hs-range` 轨道已填充比例（`HtmlStyle.rangeFill`；回放进度条同样写入）'),
    '--hs-split': ('runtime', '`.hs-compare-media` 分界位置'),
    '--hs-ind-x': ('runtime', 'tabs 指示条位置'),
    '--hs-ind-w': ('runtime', 'tabs 指示条宽度'),
    '--hs-progress': ('runtime', '阅读进度条比例'),
    '--hs-line-start': ('runtime', '代码行号起点（`data-start`）'),
    '--hs-pan-x': ('runtime', '平移缩放画布的横向平移'),
    '--hs-pan-y': ('runtime', '平移缩放画布的纵向平移'),
    '--hs-zoom': ('runtime', '平移缩放画布的缩放'),
    '--hs-tilt': ('runtime', '倾斜卡片的角度'),
    '--hs-tilt-axis': ('runtime', '倾斜卡片的旋转轴'),
    '--hs-figure-max': ('param', '`.hs-figure__frame[data-fit="natural"]` 的最大宽度（高而窄的原图限宽；默认 100%）'),
    '--hs-stepper-digits': ('param', '数字步进器输入框按位数定宽（默认 5 位，`calc(位数 × 1ch + 两侧内边距)`）'),
    '--hs-step-mark': ('internal', '`.hs-progress-steps > li` 的序号标记列宽，也是序号圆的直径'),
    '--hs-toast-surface': ('internal', '`.hs-toast[data-tone]` 按语气取的底色（info / success / warning / danger）'),
    '--hs-toast-line': ('internal', '`.hs-toast[data-tone]` 按语气取的内描边色'),
    '--hs-toast-ink': ('internal', '`.hs-toast[data-tone]` 图标的语气色'),
    '--hs-toast-glyph': ('internal', '`.hs-toast[data-tone]` 图标字形，每种语气形状不同，不只靠颜色区分'),
}
UNPREFIXED = {  # component variables without the --hs- prefix (violate rule 3; listed as a gap)
    '--i': '错开序号（`hs-motion.js` 写入，`motion.css` 读取）',
    '--x': '热点横坐标（页面在 `.hs-hotspot` 上写，`media.css` 读取）',
    '--y': '热点纵坐标（同上）',
}

# ---------------------------------------------------------------------------------------------
def blank_comments(s):
    return re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), s, flags=re.S)


def parse_tokens():
    raw = open(TOKENS, encoding='utf8').read()
    src = blank_comments(raw)
    tiers = [(raw.count('\n', 0, m.start()) + 1, m.group(1)) for m in re.finditer(r'@tier (\w+)', raw)]
    out, stack, start = [], [], 0
    for i, ch in enumerate(src):
        if ch == '{':
            stack.append(re.sub(r'\s+', ' ', src[start:i]).strip()); start = i + 1
        elif ch in ';}':
            m = re.match(r'(\s*)(--[\w-]+)\s*:(.*)$', src[start:i], flags=re.S)
            if m:
                line = src.count('\n', 0, start + len(m.group(1))) + 1
                tier = None
                for tl, tn in tiers:
                    if tl <= line:
                        tier = tn
                ctx = ' » '.join(s for s in stack if not s.startswith('@layer'))
                out.append({'name': m.group(2), 'value': re.sub(r'\s+', ' ', m.group(3)).strip(),
                            'line': line, 'tier': tier, 'ctx': ctx})
            if ch == '}' and stack:
                stack.pop()
            start = i + 1
    return out


# ---- colour resolution (sRGB-encoded floats, alpha) --------------------------------------------
def _lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def _enc(c):
    c = min(max(c, 0.0), 1.0)
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def _to_oklab(rgb):
    r, g, b = (_lin(x) for x in rgb[:3])
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)
def _from_oklab(lab):
    L, a, b = lab
    l_, m_, s_ = L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return tuple(_enc(x) for x in (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                                   -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                                   -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))
def _split(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        depth += (ch == '(') - (ch == ')')
        if ch == ',' and depth == 0:
            out.append(cur.strip()); cur = ''
        else:
            cur += ch
    return out + [cur.strip()]


def resolve(expr, scheme, defs):
    e = expr.strip()
    if e.startswith('#'):
        h = e[1:]
        h = ''.join(c * 2 for c in h) if len(h) in (3, 4) else h
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + ((int(h[6:8], 16) / 255) if len(h) == 8 else 1.0,)
    if e == 'transparent':
        return (0.0, 0.0, 0.0, 0.0)
    m = re.fullmatch(r'var\((--[\w-]+)\)', e)
    if m:
        return resolve(defs[m.group(1)], scheme, defs)
    if e.startswith('light-dark('):
        a, b = _split(e[11:-1])
        return resolve(a if scheme == 'light' else b, scheme, defs)
    if e.startswith('color-mix('):
        args = _split(e[10:-1])
        if args[0] != 'in oklab':
            raise ValueError(e)
        def part(p):
            mm = re.fullmatch(r'(.*?)\s+([\d.]+)%', p)
            return (mm.group(1), float(mm.group(2)) / 100) if mm else (p, None)
        (c1, p1), (c2, p2) = part(args[1]), part(args[2])
        if p1 is None and p2 is None: p1 = p2 = 0.5
        elif p1 is None: p1 = 1 - p2
        elif p2 is None: p2 = 1 - p1
        tot = p1 + p2; mult = min(tot, 1.0); p1, p2 = p1 / tot, p2 / tot
        A, B = resolve(c1, scheme, defs), resolve(c2, scheme, defs)
        alpha = A[3] * p1 + B[3] * p2
        if alpha == 0:
            return (0.0, 0.0, 0.0, 0.0)
        la, lb = _to_oklab(A), _to_oklab(B)
        return _from_oklab(tuple((x * A[3] * p1 + y * B[3] * p2) / alpha for x, y in zip(la, lb))) + (alpha * mult,)
    m = re.fullmatch(r'oklch\(([\d.]+)%\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+))?\)', e)
    if m:
        L, C, H = float(m.group(1)) / 100, float(m.group(2)), math.radians(float(m.group(3)))
        return _from_oklab((L, C * math.cos(H), C * math.sin(H))) + (float(m.group(4) or 1),)
    raise ValueError('not a colour: ' + expr)


def hexa(c):
    s = '#%02x%02x%02x' % tuple(round(min(max(x, 0), 1) * 255) for x in c[:3])
    return s if c[3] >= 0.999 else f'{s} α{c[3]:.2f}'


# ---- references in the shared layer --------------------------------------------------------------
def shared_sources():
    files = [f for f in sorted(glob.glob(os.path.join(REPO, 'assets/css/**/*.css'), recursive=True)) if os.path.abspath(f) != os.path.abspath(TOKENS)]
    files += sorted(glob.glob(os.path.join(REPO, 'assets/js/*.js'))) + sorted(glob.glob(os.path.join(REPO, 'assets/templates/*.html')))
    out = []
    for p in files:
        src = open(p, encoding='utf8').read()
        if p.endswith('.css'):
            src = blank_comments(src)
        elif p.endswith('.js'):
            src = blank_comments(src)
            src = '\n'.join(re.sub(r'(^|[\s;{}(])//.*$', r'\1', l) for l in src.split('\n'))
        out.append((os.path.relpath(p, REPO), src))
    return out


def css_rules(src):
    """Yield (selector, property, value) for every declaration (selector = innermost non-@ prelude;
    declarations inside @keyframes are labelled with the keyframes rule)."""
    stack, start = [], 0
    for i, ch in enumerate(src):
        if ch == '{':
            stack.append(re.sub(r'\s+', ' ', src[start:i]).strip()); start = i + 1
        elif ch in ';}':
            m = re.match(r'\s*([-\w]+)\s*:(.*)$', src[start:i], flags=re.S)
            if m and stack:
                kf = next((s for s in stack if s.startswith('@keyframes')), None)
                sel = kf or next((s for s in reversed(stack) if not s.startswith('@')), stack[-1])
                yield sel, m.group(1), re.sub(r'\s+', ' ', m.group(2)).strip()
            if ch == '}' and stack:
                stack.pop()
            start = i + 1


def hs_inventory(sources):
    """--hs-* / unprefixed component variables: declared-in (selector), readers, fallback, JS writers."""
    inv = defaultdict(lambda: {'declared': [], 'read': set(), 'read_sel': [], 'fallback': set(), 'js': set(), 'initial': None})
    for rel, src in sources:
        if rel.endswith('.css'):
            for m in re.finditer(r'@property\s+(--[\w-]+)\s*\{([^}]*)\}', src):
                im = re.search(r'initial-value:\s*([^;]+)', m.group(2))
                inv[m.group(1)]['initial'] = im.group(1).strip() if im else ''
            for sel, prop, val in css_rules(src):
                if prop.startswith('--'):
                    inv[prop]['declared'].append((sel, val, rel))
                for ref in re.findall(r'var\(\s*(--[\w-]+)', val):
                    inv[ref]['read_sel'].append(sel)
            for m in re.finditer(r'var\(\s*(--[\w-]+)\s*(?:,\s*((?:[^()]|\([^()]*\))*))?\)', src):
                inv[m.group(1)]['read'].add(rel)
                if m.group(2):
                    inv[m.group(1)]['fallback'].add(m.group(2).strip())
        elif rel.endswith('.js'):
            for m in re.finditer(r"setProperty\(\s*'(--[\w-]+)'", src):
                inv[m.group(1)]['js'].add(os.path.basename(rel))
            for m in re.finditer(r"'(--hs-[\w-]+)'\s*\)", src):
                inv[m.group(1)]['js'].add(os.path.basename(rel))
    return inv


def base_declaration(decls):
    """The component's own declaration: prefer a plain single-class selector (`.hs-button`)."""
    for sel, val, rel in decls:
        if re.fullmatch(r'\.[\w-]+', sel):
            return val
    return decls[0][1] if decls else None


# ---------------------------------------------------------------------------------------------
def esc(s):
    return s.replace('|', '\\|')


def short_sel(sel):
    """`.hs-block:is([data-kind="a"], [data-kind="b"])` → `.hs-block:is(…)` (the doc lists roles, not every kind)."""
    return re.sub(r':is\((?:[^()]|\([^()]*\))*\)', ':is(…)', sel)


def short_value(name, val):
    if val.startswith('linear(') and val.count(',') > 3:
        return f'linear(…{len(_split(val[7:-1]))} 个停点…)'
    if name.startswith('--font-') and ',' in val:
        return val.split(',')[0].strip() + ' …'
    return val


def build():
    decls = parse_tokens()
    first = OrderedDict()
    for d in decls:
        first.setdefault(d['name'], d)
    defs = {n: d['value'] for n, d in first.items()}
    primitive = [n for n, d in first.items() if d['tier'] == 'primitive']
    semantic = [n for n, d in first.items() if d['tier'] == 'semantic']
    print_only = [n for n, d in first.items() if d['tier'] != 'semantic' and d['tier'] != 'primitive' and ('print' in d['ctx'] or n.endswith(('-print', '-print-note')))]
    other = [n for n, d in first.items() if n not in primitive and n not in semantic and n not in print_only]
    problems = []
    if other:
        problems.append(f'tokens outside known tiers: {other}')

    sources = shared_sources()
    blob = '\n'.join(src for _, src in sources)
    referenced = {n for n in semantic + print_only if re.search(re.escape(n) + r'(?![\w-])', blob)}

    missing = [n for n in semantic + print_only if n not in USAGE]
    stale = [n for n in USAGE if n not in first]
    if missing:
        problems.append(f'tokens without a usage line in USAGE: {missing}')
    if stale:
        problems.append(f'USAGE entries for tokens that no longer exist: {stale}')

    # --- catalogue -----------------------------------------------------------------------------
    groups, placed = [], set()
    for title, rx in CATEGORIES:
        rows = [n for n in semantic if re.match(rx, n) and n not in placed]
        placed.update(rows)
        if rows:
            groups.append((title, rows))
    unplaced = [n for n in semantic if n not in placed]
    if unplaced:
        problems.append(f'semantic tokens matching no category: {unplaced}')
    groups.append(('打印专用', print_only))

    def usage(n):
        u = USAGE.get(n, '**缺用途说明**')
        return u + ('（共享层未引用）' if n not in referenced else '')

    screen_groups = groups[:-1]
    cat = ['| 类别 | 数量 | 类别 | 数量 |', '|---|---:|---|---:|']
    half = (len(screen_groups) + 1) // 2
    for i in range(half):
        a = screen_groups[i]
        b = screen_groups[i + half] if i + half < len(screen_groups) else None
        cat.append(f'| {a[0]} | {len(a[1])} | ' + (f'{b[0]} | {len(b[1])} |' if b else ' | |'))
    cat.append(f'| **语义层合计** | **{len(semantic)}** | 另：打印专用 | {len(print_only)} |')
    cat_out = ['### 按类别计数', ''] + cat
    for title, rows in groups:
        is_color = rows and rows[0].startswith('--color-')
        cat_out += ['', f'### {title}（{len(rows)}）', '']
        if title == '打印专用':
            cat_out += ['对所有媒介声明（屏幕上误用时取纸面值，不会让声明静默失效）；只在 `print.css` 或页面的打印规则里引用。', '']
        if is_color:
            cat_out += ['| Token | 浅 | 深 | 用途 |', '|---|---|---|---|']
            for n in rows:
                v = [hexa(resolve(n and defs[n], s, defs)) for s in ('light', 'dark')]
                cat_out.append(f'| `{n}` | `{v[0]}` | `{v[1]}` | {usage(n)} |')
        else:
            cat_out += ['| Token | 值 | 用途 |', '|---|---|---|']
            for n in rows:
                cat_out.append(f'| `{n}` | `{esc(short_value(n, defs[n]))}` | {usage(n)} |')

    # --- tiers -------------------------------------------------------------------------------
    fam = OrderedDict()
    for n in primitive:
        key = re.sub(r'-(l|d)$', '', n) if not n.startswith('--palette') else re.sub(r'-\d+$', '', n)
        key = re.sub(r'^(--scheme-[ld])-.*', r'\1-*', key)
        key = re.sub(r'^(--hue)-.*', r'\1-*', key)
        key = re.sub(r'^(--data-cat)-\d+', r'\1-*', key)
        key = re.sub(r'^(--data-cool)-\d+', r'\1-*', key)
        key = key if key.endswith('*') or n == key else key + '-*'
        fam[key] = fam.get(key, 0) + 1
    rm_a = [d for d in decls if 'prefers-reduced-motion' in d['ctx']]
    rm_b = [d for d in decls if d['ctx'].startswith(':root[data-motion="reduce"]')]
    pr = [d for d in decls if d['tier'] != 'semantic' and d['tier'] != 'primitive' and ('print' in d['ctx'] or d['name'].endswith(('-print', '-print-note')))]
    pr_over = [d['name'] for d in pr if d['name'] not in print_only]
    tiers = ['| 层 | 标记 | 数量 | 内容 | 谁可以引用 |', '|---|---|---:|---|---|',
             f'| 原语（私有） | `@tier primitive` | {len(primitive)} | ' + '、'.join(f'`{k}`（{v}）' for k, v in fam.items()) + ' | **只有 tokens.css 自己** |',
             f'| 语义（公共 API） | `@tier semantic` | {len(semantic)} | §3 目录中除“打印专用”外的全部 token | 所有 CSS、页面局部样式、JS |',
             f'| 主题与覆写 | `@tier theme` | {len(print_only)} 个打印专用 + {len(rm_a) + len(rm_b) + len(pr_over)} 条覆写 | `[data-theme]` 只切换 `color-scheme`；两段减少动态覆写（各 {len(rm_a)} 条，见 §4）；不限媒介 `:root` 声明 {len(print_only)} 个打印专用 token，`@media print` 覆写 '
             + '、'.join(f'`{n}`' for n in pr_over) + ' | 打印专用 token 只在打印规则里引用 |']

    # --- overrides ---------------------------------------------------------------------------
    a = OrderedDict((d['name'], d['value']) for d in rm_a)
    b = OrderedDict((d['name'], d['value']) for d in rm_b)
    if a != b:
        problems.append('the two reduced-motion blocks differ: ' + str(set(a.items()) ^ set(b.items())))
    ov = ['| Token | 默认值 | 覆写为 |', '|---|---|---|']
    for n, v in a.items():
        ov.append(f"| `{n}` | `{esc(short_value(n, defs[n]))}` | `{esc(v)}` |")
    scale_motion = [n for n in semantic if re.match(r'--(travel|parallax|scale|stagger)-', n)]
    not_overridden = [n for n in scale_motion if n not in a]
    if not_overridden:
        problems.append(f'motion tokens missing from the reduced-motion overrides: {not_overridden}')
    over_out = [f'两段覆写完全相同（脚本核对），共 {len(a)} 条：', ''] + ov + ['', '打印专用 token（不限媒介 `:root`）与 `@media print` 覆写：', '',
                '| Token | 值 | 说明 |', '|---|---|---|']
    for d in pr:
        if d['name'] in print_only:
            over_out.append(f"| `{d['name']}` | `{d['value']}` | 打印专用：{USAGE.get(d['name'], '')} |")
        else:
            over_out.append(f"| `{d['name']}` | `{d['value']}` | 覆写（屏幕默认 `{defs[d['name']]}`）：打印时页眉隐藏，粘性偏移归零 |")

    # --- component variables -------------------------------------------------------------------
    inv = hs_inventory(sources)
    found = sorted(n for n in inv if n.startswith('--hs-'))
    un_found = sorted(n for n in inv if not n.startswith('--hs-') and n not in first and not n.startswith(('--scheme', '--palette')))
    miss_hs = [n for n in found if n not in HS_VARS]
    stale_hs = [n for n in HS_VARS if n not in inv]
    if miss_hs:
        problems.append(f'--hs-* variables without a description in HS_VARS: {miss_hs}')
    if stale_hs:
        problems.append(f'HS_VARS entries no longer in the code: {stale_hs}')
    extra_un = [n for n in un_found if n not in UNPREFIXED]
    if extra_un:
        problems.append(f'unprefixed custom properties used by components but not tokens: {extra_un}')
    non_semantic = []
    for n in found:
        for sel, val, rel in inv[n]['declared']:
            for ref in re.findall(r'var\(\s*(--[\w-]+)', val):
                if not ref.startswith('--hs-') and ref not in semantic:
                    non_semantic.append((n, sel, ref))
            if re.search(r'#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl|oklch|oklab)a?\(', val):
                non_semantic.append((n, sel, val))
    if non_semantic:
        problems.append(f'--hs-* declarations referencing non-semantic values: {non_semantic}')

    def summarise(items, k=3):
        items = list(OrderedDict.fromkeys(items))
        s = '、'.join(items[:k])
        return s + (f' 等 {len(items)} 处' if len(items) > k else '')

    hs_out = []
    surf = inv['--hs-surface']
    setters = [short_sel(sel) for sel, _, _ in surf['declared']]
    hs_out += [f'**`--hs-surface`（上下文变量）**：{HS_VARS["--hs-surface"][1]}。当前由 {len(setters)} 条规则设置：'
               + '、'.join(f'`{s}`' for s in OrderedDict.fromkeys(setters)) + '。读取它的规则：'
               + '、'.join(f'`{short_sel(r)}`' for r in OrderedDict.fromkeys(surf['read_sel'])) + '。', '']
    for gkey, gtitle in HS_GROUPS.items():
        if gkey == 'context':
            continue
        names = [n for n in found if HS_VARS.get(n, ('?',))[0] == gkey]
        if not names:
            continue
        hs_out += [f'**{gtitle}**', '', '| 变量 | 默认 | 写入方 | 说明 |', '|---|---|---|---|']
        for n in names:
            info = inv[n]
            fb = sorted(info['fallback'], key=lambda s: (len(s), s))
            base = base_declaration(info['declared'])
            # what applies when nobody sets the variable: @property initial value, else the fallback(s)
            # in var(), else the component's own declaration
            if info['initial'] is not None:
                default = f"`{info['initial']}`"
            elif fb:
                default = '、'.join(f'`{esc(x)}`' for x in fb)
            elif base:
                default = f'`{esc(base)}`'
            else:
                default = '—'
            writers = []
            if info['declared']:
                sels = [sel for sel, _, _ in info['declared']]
                sels.sort(key=lambda s: not re.fullmatch(r'\.[\w-]+', s))   # the component's own rule first
                writers.append(summarise([f'`{short_sel(s)}`' for s in sels]))
            if info['js']:
                writers.append('、'.join(sorted(info['js'])))
            if info['initial'] is not None:
                writers.append('`@property` 注册')
            hs_out.append(f"| `{n}` | {default} | {esc('；'.join(writers) or '页面')} | {HS_VARS[n][1]} |")
        hs_out.append('')
    hs_out += ['**没有 `--hs-` 前缀的组件变量**（违反 tokens.css 规则 3，见 §7）：'
               + '；'.join(f'`{n}` {UNPREFIXED[n]}' for n in UNPREFIXED if n in inv) + '。']

    # --- unreferenced --------------------------------------------------------------------------
    unref = [n for n in semantic + print_only if n not in referenced]
    un_out = [f'以下 {len(unref)} 个 token 在 `assets/css`、`assets/js` 与 `assets/templates` 中都没有被引用（脚本扫描当前文件）。'
              '它们是合法的公共 API，页面可以使用，但共享层没有示范：', '',
              '、'.join(f'`{n}`' for n in unref) + '。']

    blocks = OrderedDict([('tiers', tiers), ('catalogue', cat_out), ('overrides', over_out), ('hs-vars', hs_out), ('unreferenced', un_out)])
    stats = {'primitive': len(primitive), 'semantic': len(semantic), 'print_only': len(print_only),
             'reduced_motion_overrides': len(a), 'categories': [(t, len(r)) for t, r in groups],
             'unreferenced': len(unref), 'hs_vars': len(found)}
    return blocks, problems, stats


def apply(doc, blocks):
    for name, lines in blocks.items():
        body = '\n'.join(lines).strip('\n')
        pat = re.compile(r'(<!-- gen:%s -->\n)(.*?)(<!-- /gen:%s -->)' % (re.escape(name), re.escape(name)), re.S)
        if not pat.search(doc):
            raise SystemExit(f'marker <!-- gen:{name} --> … <!-- /gen:{name} --> not found in tokens.md')
        doc = pat.sub(lambda m: m.group(1) + body + '\n' + m.group(3), doc)
    return doc


def main():
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(__doc__.strip())
        sys.exit(0)
    blocks, problems, stats = build()
    print(f"primitive {stats['primitive']} · semantic {stats['semantic']} · print-only {stats['print_only']} · "
          f"reduced-motion overrides {stats['reduced_motion_overrides']} · unreferenced {stats['unreferenced']} · --hs-* vars {stats['hs_vars']}")
    print('categories:', ', '.join(f'{t} {n}' for t, n in stats['categories']))
    for p in problems:
        print('PROBLEM:', p)
    if '--write' in sys.argv or '--check' in sys.argv:
        with open(DOC, encoding='utf8') as fh:
            doc = fh.read()
        new = apply(doc, blocks)
        if '--write' in sys.argv:
            if new != doc:
                with open(DOC, 'w', encoding='utf8') as fh:
                    fh.write(new)
            print('tokens.md', 'updated' if new != doc else 'already up to date')
        else:
            if new != doc:
                print('STALE: tokens.md differs from a fresh generation (run with --write)')
                sys.exit(1)
            print('tokens.md is up to date')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
