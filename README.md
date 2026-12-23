# WeRead Mobile EPUB

把技术资料、学习笔记和长文整理为适合手机阅读的 EPUB、PDF 或可编辑的 Markdown。

- **EPUB** 支持重排，针对微信读书手机端优化代码、公式、图片和表格。
- **PDF** 默认采用 A5 竖版，保留可选中文本、书签和文内跳转。
- **Markdown** 输出 UTF-8 文本，保留标题、代码、公式、表格、脚注和相对资源链接。

## 安装与使用

使用 Magpie 时，在 **Library → Skills** 从此 GitHub 仓库安装，选择需要启用技能的 Agent。若使用其他技能管理器，将包含 `SKILL.md`、`scripts/` 和 `references/` 的仓库根目录作为 `weread-mobile-epub` 技能目录。

安装后，在新会话中调用 `$weread-mobile-epub` 并提供文稿。首次提交时可以只提供文稿，技能会请你选择一种或多种输出格式，再开始生成。已指定格式时会直接处理。

完整工作流见 [SKILL.md](SKILL.md)。排版与验收细节见 [EPUB 排版规范](references/FORMAT_SPEC.md)及 [PDF 与 Markdown 输出](references/PDF_MARKDOWN.md)。

## 命令行示例

在仓库根目录运行以下命令。Windows 下请保留路径引号和 `-X utf8`。

```powershell
python -X utf8 scripts/build_epub.py examples/book.example.json "手机示例.epub"
python -X utf8 scripts/validate_epub.py "手机示例.epub"
python -X utf8 scripts/build_pdf.py "中文文稿.md" "中文文稿.pdf"
```

EPUB 中的代码和公式图片使用 Pillow 与 Matplotlib。PDF 使用 Pandoc 3.x、Python Playwright 1.42+ 和 Chromium 系浏览器。可使用本机 Chrome，或通过 `--browser msedge` 选择 Edge。Markdown 原稿可直接整理，转换 HTML 或 DOCX 时可使用 Pandoc。输入为扫描件时，先提取并核对文字。
