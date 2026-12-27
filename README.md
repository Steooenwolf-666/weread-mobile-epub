# WeRead Mobile EPUB

把技术资料、学习笔记和长文整理成一份文稿，再导出为 **EPUB、PDF 或 Markdown**，供阅读或编辑软件导入。EPUB 排版针对微信读书手机端优化。

## 安装

下载或克隆本仓库，将整个目录放到所用客户端的技能路径下，目录名使用 `weread-mobile-epub`。确认 `SKILL.md` 位于该目录顶层，`scripts/` 和 `references/` 与它同级。也可以直接克隆到下表中的目标目录。

| 客户端 | 当前项目 | 当前用户 | 调用方式 |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills/weread-mobile-epub/` | `~/.agents/skills/weread-mobile-epub/` | `$weread-mobile-epub` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/weread-mobile-epub/` | `~/.claude/skills/weread-mobile-epub/` | `/weread-mobile-epub` |
| [Cursor](https://cursor.com/changelog/2-4) | `.cursor/skills/weread-mobile-epub/` | `~/.cursor/skills/weread-mobile-epub/` | 在 Agent 的 `/` 菜单选择该技能 |

`~` 表示当前用户的主目录。以下命令以在项目中安装到 Codex 为例，在要用这个技能的项目根目录执行。

```sh
git clone https://github.com/Steooenwolf-666/weread-mobile-epub.git .agents/skills/weread-mobile-epub
```

安装后打开新会话。Codex 已进行实际调用验证，Claude Code 和 Cursor 的安装方式按各自的技能发现规则提供。

## 使用与导入

调用技能并提供源资料。可读取文本、Markdown、HTML、DOCX、EPUB、PDF 和图片，取决于资料是否有可用文本和结构。扫描件在需要时做 OCR，并核对识别结果。

未指定输出格式时，技能会先请你选择 EPUB、PDF 或 Markdown，可以多选。选定后按同一文稿整理流程处理源内容，到导出环节再应用各格式的排版规则。交付文件后，在目标软件中执行导入或打开。

| 输出 | 适合 | 导入或打开 |
| --- | --- | --- |
| EPUB | 可重排图书，可随阅读器调整字号 | 在微信读书中导入本地 `.epub`，或用 [calibre](https://manual.calibre-ebook.com/en/gui.html) 的「添加书籍」加入书库 |
| PDF | 需要保留固定页面、书签和选中文本 | 用 PDF 阅读器打开，或用 [Apple Books（Mac）](https://support.apple.com/guide/books/import-books-audiobooks-or-pdfs-ibkseed72068/mac) 的「文件 → 导入」加入书库 |
| Markdown | 需要继续编辑正文、链接、代码或公式 | 将 `.md` 文件及其配套资源一起放入 [Obsidian](https://help.obsidian.md/import/markdown) 的库，保留相对目录结构 |

本项目的文件校验覆盖 EPUB 包和目录、PDF 页面与书签、Markdown 结构与资源。上表列出软件的导入方式，特定软件版本的实际显示与跳转需要在目标设备上检查。

## 按需安装导出工具

- **EPUB**：生成与校验使用 Python。仅在渲染代码图片或转换 WebP 时需要 Pillow，生成复杂公式图片时需要 Matplotlib。
- **PDF**：PDF 脚本使用 Python 3.9+、Pandoc 3.x、Playwright 1.42+ 和一个 Chromium 系浏览器。已安装 Chrome 或 Edge 时可以直接使用。
- **Markdown**：纯文本或 Markdown 可直接整理为 UTF-8 文件。Pandoc 只在需要转换 DOCX、HTML、EPUB 等源格式或辅助校验时使用。

命令和校验步骤见 [Skill 工作流](SKILL.md)、[EPUB 排版规范](references/FORMAT_SPEC.md)及 [PDF 与 Markdown 输出](references/PDF_MARKDOWN.md)。
