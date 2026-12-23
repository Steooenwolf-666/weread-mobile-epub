"""Render a prepared UTF-8 Markdown manuscript to a fixed-page PDF."""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


MARKDOWN_INPUT = "markdown+pipe_tables+tex_math_dollars+footnotes"
PAGE_WIDTH_MM = {"A5": 148, "A4": 210}
BODY_MARGIN_MM = 12


def build_pdf(source, output, paper, browser_channel):
    from playwright.sync_api import sync_playwright

    stylesheet = Path(__file__).resolve().parents[1] / "references" / "PDF_STYLE.css"
    pandoc = shutil.which("pandoc")
    if pandoc is None:
        raise RuntimeError("Pandoc is required and must be available on PATH.")

    with tempfile.TemporaryDirectory(prefix="weread-pdf-") as directory:
        html_path = Path(directory) / "book.html"
        log_path = Path(directory) / "pandoc.json"
        subprocess.run(
            [
                pandoc,
                str(source),
                f"--from={MARKDOWN_INPUT}",
                "--to=html5",
                "--standalone",
                f"--metadata=pagetitle:{source.stem}",
                "--mathml",
                "--syntax-highlighting=none",
                "--log",
                str(log_path),
                "--embed-resources",
                "--css",
                str(stylesheet),
                "--output",
                str(html_path),
            ],
            cwd=source.parent,
            check=True,
        )
        messages = json.loads(log_path.read_text(encoding="utf-8"))
        for message in messages:
            if message["verbosity"] == "WARNING" and message["type"] not in {
                "CouldNotLoadTranslations",
                "NoTranslation",
            }:
                raise RuntimeError(message["pretty"])

        content_width = int((PAGE_WIDTH_MM[paper] - 2 * BODY_MARGIN_MM) * 96 / 25.4)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=browser_channel)
            try:
                page = browser.new_page(
                    java_script_enabled=False,
                    offline=True,
                    viewport={"width": content_width, "height": 900},
                )
                page.emulate_media(media="print")
                # Headless Chromium applies the named paper size and margins below.
                page.goto(html_path.as_uri(), wait_until="load")
                page.evaluate("document.fonts.ready")
                broken_images = page.locator("img").evaluate_all(
                    "(images) => images.filter(img => !img.complete || !img.naturalWidth)"
                    ".map(img => img.alt || (img.getAttribute('src') || '<img>').slice(0, 140))"
                )
                if broken_images:
                    raise RuntimeError("Images failed to render: " + ", ".join(broken_images))
                if page.evaluate("document.documentElement.scrollWidth > innerWidth + 2"):
                    raise RuntimeError(
                        "Content exceeds the printable width. Review wide tables, formulas, "
                        "or diagrams before exporting."
                    )
                pdf = page.pdf(
                    format=paper,
                    margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"},
                    outline=True,
                    tagged=True,
                )
            finally:
                browser.close()

    # Publish after rendering succeeds, on the output volume for atomic replacement.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="weread-pdf-", dir=output.parent) as directory:
        staged_path = Path(directory) / "book.pdf"
        staged_path.write_bytes(pdf)
        staged_path.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Prepared UTF-8 Markdown manuscript")
    parser.add_argument("output", type=Path, help="Destination PDF")
    parser.add_argument("--paper", choices=PAGE_WIDTH_MM, default="A5")
    parser.add_argument(
        "--browser", choices=("chrome", "msedge", "chromium"), default="chrome"
    )
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if not source.is_file():
        parser.error(f"Source file does not exist: {source}")
    if output.suffix.lower() != ".pdf" or source == output:
        parser.error("Output must be a .pdf path different from the source.")
    try:
        build_pdf(source, output, args.paper, args.browser)
    except (ImportError, OSError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"PDF export failed: {error}\n")
    print(output)


if __name__ == "__main__":
    main()
