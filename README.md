# html-skills

把论文、技术文档和各类长文做成离线可读的单文件 HTML 的一组 Agent 技能：一个视觉底座（`html-style`），搭配按读者任务划分的领域技能（`html-paper`）。所有页面使用同一种设计语言，断网、双击即可打开。

## 技能

| 技能 | 读者读完要做的事 | 交付 |
|---|---|---|
| [html-style](skills/html-style/SKILL.md) | 写或改任何 html-style 页面；也是领域技能的共同底座 | 设计系统（token、分层 CSS、JS 模块、组件 / Pattern / 构图）、讲解写作与证据纪律、单文件构建与导出、质量门与浏览器检查 |
| [html-paper](skills/html-paper/SKILL.md) | 先快速了解、再完整深读一篇论文，说清问题、机制、证据与有依据的学术价值 | 三层离线阅读页（略读 / 通读 / 细读）+ 分享文字稿（`talk.md`） |

选技能看读者读完要做的动作，不看材料类型：要全面精读并讲解一篇论文，用 `html-paper`；随笔、研究构想、技术教程、工程文档、数据报告、项目复盘或可探索实验台，直接用 `html-style` 的构图。

领域技能单向依赖同级目录的 `html-style`，不包含重复的 CSS、字体或构建器。完整展示示例见 [examples/index.html](examples/index.html)。

## 准备依赖

首次构建单文件页面前，在 `skills/html-style` 目录安装一次 Node 依赖（KaTeX 与 parse5，约 6 MB）：

```sh
npm ci --prefix skills/html-style --omit=dev --no-audit --no-fund
```

运行浏览器检查（`skills/html-style/scripts/run_browser.mjs`）另需开发依赖与 Chromium：

```sh
(cd skills/html-style && npm ci && npx playwright install chromium)
```

可选的 `--subset-fonts`（只嵌入页面用到的字形）需要 Python 的 `fonttools` 与 `brotli`。

## 验证

```sh
python3 scripts/check_repo.py            # 边界、重复、链接、每个技能的质量门与结构检查、示例新鲜度
python3 scripts/check_repo.py --browser  # 另在真实 Chromium 里检查每个示例页
```

各技能自己的检查与维护约定见 [AGENTS.md](AGENTS.md)。

## 目录

```text
AGENTS.md                维护约定：权威来源、目录约定、验证、跨技能修改、卫生
CHANGELOG.md             变更记录
LICENSE                  MIT
.github/workflows/       推送与合并请求时运行全仓检查
scripts/check_repo.py    全仓检查
examples/                html-style 完整展示站（9 个场景与实验页，不随技能分发）
tests/                   底座单元测试、对抗性审计、导出夹具与测试报告
docs/research/           html-style 设计阶段的公开研究记录；不属于任何技能，做页面时不需要读
skills/html-style/       视觉底座（assets/、references/、scripts/；字体为 SIL OFL 1.1）
skills/html-paper/       论文精读（NOTICE.md：方法来源与上游许可）
```
