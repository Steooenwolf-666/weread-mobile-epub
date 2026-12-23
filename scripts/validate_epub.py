#!/usr/bin/env python3
from __future__ import annotations
import argparse, re, sys, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

OPF_NS = {"opf": "http://www.idpf.org/2007/opf"}
XHTML_NS = {"x": "http://www.w3.org/1999/xhtml"}

def validate(epub: Path):
    errors = []
    with zipfile.ZipFile(epub, "r") as z:
        infos = z.infolist()
        if not infos:
            return ["EPUB is empty"]
        if infos[0].filename != "mimetype":
            errors.append("mimetype must be first ZIP entry")
        elif infos[0].compress_type != zipfile.ZIP_STORED:
            errors.append("mimetype must be uncompressed")
        elif z.read("mimetype") != b"application/epub+zip":
            errors.append("invalid mimetype content")
        names = set(z.namelist())
        for name in ["META-INF/container.xml", "OEBPS/content.opf", "OEBPS/nav.xhtml"]:
            if name not in names:
                errors.append(f"missing required file: {name}")
        for name in [n for n in names if n.endswith((".xml", ".opf", ".xhtml", ".ncx"))]:
            try:
                ET.fromstring(z.read(name))
            except Exception as e:
                errors.append(f"XML parse error in {name}: {e}")
        if "OEBPS/content.opf" in names:
            try:
                root = ET.fromstring(z.read("OEBPS/content.opf"))
                manifest = root.find("opf:manifest", OPF_NS)
                if manifest is not None:
                    for item in manifest:
                        href = item.attrib.get("href")
                        if href and "OEBPS/" + href not in names:
                            errors.append(f"manifest resource missing: OEBPS/{href}")
            except Exception:
                pass
        for name in sorted(n for n in names if n.startswith("OEBPS/") and n.endswith(".xhtml")):
            text = z.read(name).decode("utf-8", errors="replace")
            if name != "OEBPS/nav.xhtml":
                if re.search(r"<\s*pre\b", text, flags=re.I):
                    errors.append(f"{name}: visible <pre> is discouraged")
                if re.search(r"<\s*code\b", text, flags=re.I):
                    errors.append(f"{name}: visible <code> is discouraged")
                if re.search(r"<\s*(ol|ul)\b", text, flags=re.I):
                    errors.append(f"{name}: visible ol/ul may create WeRead indentation")
                try:
                    root = ET.fromstring(text)
                    h1s = root.findall(".//x:h1", XHTML_NS)
                    if len(h1s) > 1:
                        errors.append(f"{name}: more than one h1")
                except Exception:
                    pass
        for name in names:
            if "formula" in name.lower() and name.lower().endswith(".svg"):
                errors.append(f"{name}: formula SVG is not allowed; use PNG")
    return errors

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("epub")
    args = ap.parse_args()
    errors = validate(Path(args.epub))
    if errors:
        print("FAILED")
        for e in errors:
            print("-", e)
        sys.exit(1)
    print("OK")

if __name__ == "__main__":
    main()
