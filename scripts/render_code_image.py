#!/usr/bin/env python3
from __future__ import annotations
import argparse, os, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc",
]

def find_font(text=""):
    override = os.environ.get("WEREAD_CODE_FONT")
    windows_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    needs_cjk = any("\u2e80" <= char <= "\ua4cf" or "\uac00" <= char <= "\ud7af"
                    or "\uf900" <= char <= "\ufaff" or "\uff00" <= char <= "\uffef"
                    or 0x20000 <= ord(char) <= 0x323af for char in text)
    cjk = [windows_fonts / "simsun.ttc", windows_fonts / "simhei.ttf",
           windows_fonts / "msyh.ttc",
           Path("/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc"),
           Path("/System/Library/Fonts/PingFang.ttc")]
    latin = [windows_fonts / "consola.ttf", windows_fonts / "cour.ttf",
             *map(Path, FONT_CANDIDATES), Path("/System/Library/Fonts/Menlo.ttc")]
    candidates = [Path(override).expanduser()] if override else (cjk if needs_cjk else latin + cjk)
    for candidate in candidates:
        if candidate.is_file():
            try:
                ImageFont.truetype(str(candidate), 42)
                return str(candidate)
            except OSError:
                continue
    raise RuntimeError("No usable code font found. Set WEREAD_CODE_FONT to a readable TTF/TTC/OTF file; Chinese code needs a CJK font.")

def indentation_level(line: str, tab_size: int = 4):
    expanded = line.replace("\t", " " * tab_size)
    spaces = len(expanded) - len(expanded.lstrip(" "))
    return spaces // tab_size, expanded.lstrip(" ")

def visual_wrap(level: int, text: str, width: int = 38, font=None, max_pixels=972):
    prefix = "  " * level
    line = prefix + text
    if font is not None:
        continuation = "  " * min(level + 1, 8)
        result, current = [], ""
        for char in line:
            if font.getlength(current + char) > max_pixels:
                result.append(current)
                current = continuation
            current += char
        return result + [current]
    if len(line) <= width:
        return [line]
    continuation = "  " * min(level + 1, 8)
    return textwrap.wrap(
        line,
        width=width,
        subsequent_indent=continuation,
        break_long_words=False,
        break_on_hyphens=False,
    ) or [line]

def smart_chunks(lines, target=10):
    chunks, i = [], 0
    while i < len(lines):
        end = min(i + target, len(lines))
        for j in range(end - 1, max(i + 5, i), -1):
            if not lines[j].strip():
                end = j + 1
                break
        chunks.append(lines[i:end])
        i = end
    return chunks

def render(code: str, output_dir: Path, stem: str):
    font = ImageFont.truetype(find_font(code), 42)
    display = []
    for raw in code.splitlines():
        if raw == "":
            display.append("")
        else:
            level, text = indentation_level(raw)
            display.extend(visual_wrap(level, text, font=font))
    chunks = smart_chunks(display, target=10)
    width, pad_x, pad_top, pad_bottom = 1080, 54, 52, 46
    ascent, descent = font.getmetrics()
    line_h = ascent + descent + 16
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    for idx, chunk in enumerate(chunks, 1):
        height = pad_top + pad_bottom + max(1, len(chunk)) * line_h
        img = Image.new("RGB", (width, height), (247, 247, 245))
        draw = ImageDraw.Draw(img)
        y = pad_top
        for line in chunk:
            draw.text((pad_x, y), line, font=font, fill=(30, 30, 30))
            y += line_h
        path = output_dir / f"{stem}_{idx:02d}.png"
        img.save(path, "PNG", optimize=True)
        outputs.append(path)
    return outputs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output_dir")
    ap.add_argument("--stem", default="code")
    args = ap.parse_args()
    code = Path(args.input).read_text(encoding="utf-8")
    for p in render(code, Path(args.output_dir), args.stem):
        print(p)

if __name__ == "__main__":
    main()
