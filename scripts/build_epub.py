#!/usr/bin/env python3
from __future__ import annotations
import argparse, html, json, re, shutil, sys, tempfile, uuid, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CSS_PATH = ROOT / "references" / "BASE_STYLE.css"
sys.path.insert(0, str(HERE))

def esc(s):
    return html.escape(str(s), quote=False)

def inline_markup(text: str):
    s = html.escape(str(text), quote=True)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{html.escape(m.group(2), quote=True)}">{m.group(1)}</a>', s)
    s = re.sub(r"`([^`]+)`", r'<span class="inline-code">\1</span>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return s

def code_metrics(code: str):
    lines = code.splitlines()
    max_indent = max_visual = 0
    for line in lines:
        expanded = line.replace("\t", "    ")
        spaces = len(expanded) - len(expanded.lstrip(" "))
        max_indent = max(max_indent, spaces // 4)
        max_visual = max(max_visual, len(expanded))
    return len(lines), max_indent, max_visual

def should_image_code(code: str, override=None):
    if override is True: return True
    if override is False: return False
    n, indent, width = code_metrics(code)
    return indent >= 6 or width >= 59 or (n >= 18 and indent >= 5)

def render_text_code(code: str):
    out = ['<div class="plain-code">']
    for raw in code.splitlines():
        expanded = raw.replace("\t", "    ")
        if expanded == "":
            out.append('<span class="pl blank"></span>')
            continue
        spaces = len(expanded) - len(expanded.lstrip(" "))
        level = min(spaces // 4, 8)
        text = expanded.lstrip(" ")
        out.append(f'<span class="pl i{level}">{esc(text)}</span>')
    out.append("</div>")
    return "\n".join(out)

def media_type(path: Path):
    return {".png":"image/png", ".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".gif":"image/gif"}.get(path.suffix.lower(), "application/octet-stream")

class Builder:
    def __init__(self, spec, spec_dir, work):
        self.spec = spec
        self.spec_dir = spec_dir
        self.work = work
        self.oebps = work / "OEBPS"
        self.images = self.oebps / "images"
        self.images.mkdir(parents=True, exist_ok=True)
        self.assets = []
        self.asset_counter = 0

    def add_asset(self, src: Path):
        src = src.resolve()
        ext = src.suffix.lower()
        self.asset_counter += 1
        if ext == ".webp":
            from PIL import Image

            name = f"asset_{self.asset_counter:04d}.png"
            dst = self.images / name
            Image.open(src).convert("RGB").save(dst, "PNG")
        elif ext in {".png", ".jpg", ".jpeg", ".gif"}:
            name = f"asset_{self.asset_counter:04d}{ext}"
            dst = self.images / name
            shutil.copy2(src, dst)
        elif ext == ".svg":
            raise ValueError(f"SVG source image {src} must be rasterized to PNG before build")
        else:
            raise ValueError(f"Unsupported image format: {src}")
        item_id = f"img_{self.asset_counter:04d}"
        href = f"images/{dst.name}"
        self.assets.append((item_id, href, media_type(dst)))
        return href

    def render_block(self, block, ci, bi):
        typ = block["type"]
        if typ == "paragraph":
            return f'<p>{inline_markup(block["text"])}</p>'
        if typ == "heading":
            level = max(2, min(int(block.get("level", 2)), 3))
            anchor = block.get("id", f"h-{ci}-{bi}")
            return f'<h{level} id="{html.escape(anchor, quote=True)}">{inline_markup(block["text"])}</h{level}>'
        if typ == "quote":
            return f'<blockquote><p>{inline_markup(block["text"])}</p></blockquote>'
        if typ == "list":
            parts = []
            ordered = bool(block.get("ordered"))
            for i, item in enumerate(block["items"], 1):
                marker = f"{i}." if ordered else "•"
                parts.append(f'<p class="list-item"><span class="list-marker">{marker}</span>{inline_markup(item)}</p>')
            return "\n".join(parts)
        if typ == "code":
            code = block["text"]
            if should_image_code(code, block.get("image")):
                from render_code_image import render as render_code_images

                stem = f"code_c{ci:03d}_b{bi:03d}"
                paths = render_code_images(code, self.images, stem)
                tags = []
                for path in paths:
                    self.asset_counter += 1
                    item_id = f"img_{self.asset_counter:04d}"
                    href = f"images/{path.name}"
                    self.assets.append((item_id, href, "image/png"))
                    tags.append(f'<img src="{href}" alt="{html.escape(block.get("alt", "代码"), quote=True)}"/>')
                return '<div class="code-image-group">' + "".join(tags) + '</div>'
            return render_text_code(code)
        if typ == "image":
            href = self.add_asset((self.spec_dir / block["src"]).resolve())
            alt = html.escape(block.get("alt", ""), quote=True)
            cap = f'<figcaption>{inline_markup(block["caption"])}</figcaption>' if block.get("caption") else ""
            return f'<figure><img src="{href}" alt="{alt}"/>{cap}</figure>'
        if typ == "formula":
            if block.get("plain"):
                return f'<p class="math">{esc(block["plain"])}</p>'
            from render_formula_png import render_formula

            name = f"formula_c{ci:03d}_b{bi:03d}.png"
            path = self.images / name
            render_formula(block["latex"], path)
            self.asset_counter += 1
            item_id = f"img_{self.asset_counter:04d}"
            href = f"images/{name}"
            self.assets.append((item_id, href, "image/png"))
            return f'<figure class="formula-image"><img src="{href}" alt="{html.escape(block.get("alt", "复杂公式"), quote=True)}"/></figure>'
        if typ == "table":
            headers, rows = block.get("headers", []), block.get("rows", [])
            auto_vertical = len(headers) > 3 or any(len(str(c)) > 30 for row in rows for c in row)
            vertical = auto_vertical if block.get("vertical") is None else bool(block.get("vertical"))
            if vertical:
                parts = []
                titles = block.get("row_titles")
                for r, row in enumerate(rows, 1):
                    title = titles[r-1] if titles else f"记录 {r}"
                    parts.append('<div class="record">')
                    parts.append(f'<p><strong>{inline_markup(title)}</strong></p>')
                    for h, cell in zip(headers, row):
                        parts.append(f'<p><strong>{inline_markup(h)}：</strong>{inline_markup(cell)}</p>')
                    parts.append('</div>')
                return "".join(parts)
            th = "".join(f'<th>{inline_markup(h)}</th>' for h in headers)
            trs = []
            for row in rows:
                tds = "".join(f'<td>{inline_markup(c)}</td>' for c in row)
                trs.append(f'<tr>{tds}</tr>')
            return f'<table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'
        if typ == "hr":
            return '<hr/>'
        raise ValueError(f"Unknown block type: {typ}")

    def xhtml(self, title, body):
        lang = html.escape(self.spec.get("language", "zh-CN"), quote=True)
        return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}">
<head><meta charset="utf-8"/><title>{html.escape(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>{body}</body></html>'''

    def build(self, output: Path):
        (self.work / "META-INF").mkdir(parents=True, exist_ok=True)
        self.oebps.mkdir(parents=True, exist_ok=True)
        (self.work / "mimetype").write_text("application/epub+zip", encoding="utf-8")
        (self.work / "META-INF" / "container.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>', encoding="utf-8")
        (self.oebps / "style.css").write_text(CSS_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        chapters = self.spec["chapters"]
        chapter_files = []
        for ci, chapter in enumerate(chapters, 1):
            parts = [f'<h1 id="ch{ci}">{inline_markup(chapter["title"])}</h1>']
            for bi, block in enumerate(chapter.get("blocks", []), 1):
                parts.append(self.render_block(block, ci, bi))
            name = f"chapter{ci:03d}.xhtml"
            (self.oebps / name).write_text(self.xhtml(chapter["title"], "".join(parts)), encoding="utf-8")
            chapter_files.append(name)
        cover_body = f'<h1>{inline_markup(self.spec["title"])}</h1>'
        if self.spec.get("subtitle"):
            cover_body += f'<p>{inline_markup(self.spec["subtitle"])}</p>'
        (self.oebps / "cover.xhtml").write_text(self.xhtml(self.spec["title"], cover_body), encoding="utf-8")
        nav_items = "".join(f'<li><a href="{name}">{inline_markup(chapters[i]["title"])}</a></li>' for i, name in enumerate(chapter_files))
        (self.oebps / "nav.xhtml").write_text(self.xhtml("目录", f'<nav epub:type="toc" id="toc"><h1>目录</h1><ol>{nav_items}</ol></nav>'), encoding="utf-8")
        book_id = self.spec.get("identifier", f"urn:uuid:{uuid.uuid4()}")
        ncx_points = "".join(f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{html.escape(chapters[i-1]["title"])}</text></navLabel><content src="{name}"/></navPoint>' for i, name in enumerate(chapter_files, 1))
        ncx = f'<?xml version="1.0" encoding="UTF-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{html.escape(book_id, quote=True)}"/></head><docTitle><text>{html.escape(self.spec["title"])}</text></docTitle><navMap>{ncx_points}</navMap></ncx>'
        (self.oebps / "toc.ncx").write_text(ncx, encoding="utf-8")
        manifest = ['<item id="css" href="style.css" media-type="text/css"/>','<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>','<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>','<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>']
        spine = ['<itemref idref="cover"/>']
        for i, name in enumerate(chapter_files, 1):
            manifest.append(f'<item id="ch{i}" href="{name}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="ch{i}"/>')
        for item_id, href, mt in self.assets:
            manifest.append(f'<item id="{item_id}" href="{href}" media-type="{mt}"/>')
        opf = f'<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{html.escape(self.spec.get("language", "zh-CN"), quote=True)}"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bookid">{html.escape(book_id)}</dc:identifier><dc:title>{html.escape(self.spec["title"])}</dc:title><dc:language>{html.escape(self.spec.get("language", "zh-CN"))}</dc:language><dc:creator>{html.escape(self.spec.get("author", ""))}</dc:creator><meta property="dcterms:modified">2026-10-02T00:00:00Z</meta></metadata><manifest>{"".join(manifest)}</manifest><spine toc="ncx">{"".join(spine)}</spine></package>'
        (self.oebps / "content.opf").write_text(opf, encoding="utf-8")
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w") as z:
            z.write(self.work / "mimetype", "mimetype", compress_type=zipfile.ZIP_STORED)
            for p in sorted(self.work.rglob("*")):
                if p.is_dir() or p == self.work / "mimetype":
                    continue
                z.write(p, p.relative_to(self.work).as_posix(), compress_type=zipfile.ZIP_DEFLATED)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("output")
    args = ap.parse_args()
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        Builder(spec, spec_path.parent, Path(td)).build(Path(args.output).resolve())
    print(args.output)

if __name__ == "__main__":
    main()
