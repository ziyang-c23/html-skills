# 资源来源与许可

本技能自写的 CSS、JavaScript、Python 与 Node 脚本、文档，以及完整 `html-skills` 仓库根 `examples/` 中的展示页面、构建期 SVG 与由各自采集/录制脚本生成的截图和媒体文件，按 [MIT 许可证](LICENSE) 提供。

## 随仓库分发的第三方资产

只有 `assets/fonts/` 中的四个字体文件，均为 SIL Open Font License 1.1。下表的版本与版权行用 fontTools 读取各文件的 name 表（nameID 5、nameID 0）得出；许可证文件是 OFL 1.1 全文，开头抄录同样的版权行，没有声明保留字体名（Reserved Font Name）。

| 文件 | 字体与字面 | 版本 | 版权行 | 许可证 |
|---|---|---|---|---|
| `assets/fonts/outfit-latin-wght.woff2`（32,292 B） | Outfit，可变字重 100–900 | 1.100 | Copyright 2021 The Outfit Project Authors (https://github.com/Outfitio/Outfit-Fonts) | `assets/fonts/LICENSE-outfit-OFL.txt` |
| `assets/fonts/newsreader-latin-wght.woff2`（58,084 B） | Newsreader 16pt 正体，可变字重 200–800 | 1.003 | Copyright 2020 The Newsreader Project Authors (http://github.com/productiontype/Newsreader) | `assets/fonts/LICENSE-newsreader-OFL.txt` |
| `assets/fonts/newsreader-latin-wght-italic.woff2`（64,520 B） | Newsreader 16pt 斜体，可变字重 200–800 | 1.003 | 同上 | 同上 |
| `assets/fonts/jetbrains-mono-latin-wght.woff2`（40,404 B） | JetBrains Mono 正体，可变字重 100–800 | 2.211 | Copyright 2020 The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono) | `assets/fonts/LICENSE-jetbrains-mono-OFL.txt` |

- 四个文件都是拉丁子集，只有 `wght` 轴；Newsreader 是固定在 16pt 光学尺寸的实例（name 表家族名 “Newsreader 16pt 16pt”）。用法见 [typography.md](references/design/typography.md) §2。
- 文件本身不记录下载渠道，这里只写 name 表与许可证文本能核实的信息。Outfit 的版本串另含构建工具记录 `gftools[0.9.27]`。
- 新增字体时把 WOFF2 与许可证成对放进 `assets/fonts/`，并在本表补一行。

## 不随仓库分发的开发依赖

`package.json` 的 devDependencies 只在本地验证时由 npm 安装到 `node_modules/`（被 git 忽略）：`playwright` 1.65.1（Apache-2.0）、`@axe-core/playwright` 4.14.0 与其依赖 `axe-core` 4.14.1（MPL-2.0）。版本与许可取自已安装包的 `package.json`。

## 构建期依赖与参考

- `scripts/build.mjs` 在构建时使用 [KaTeX](https://katex.org/)（MIT）把 TeX 转成 MathML，用 [parse5](https://github.com/inikulin/parse5)（MIT）解析 HTML；两者由 `npm ci` 安装，许可证随安装包提供，不随本目录分发。成品里只有生成的 MathML，没有 KaTeX 的样式、字体或代码。
- [references/content-system.md](references/content-system.md) 的图示要求参考过 [Supervisor-Skills](https://github.com/HKUSTDial/Supervisor-Skills) 的 figure-designer 与 pre-submission-reviewer（CC BY-NC-SA 4.0），视频取材流程参考过 [youtube-render-pdf](https://github.com/wdkns/wdkns-skills/tree/main/skills/youtube-render-pdf)；文字都是本仓库重新写的，没有收录原文。
