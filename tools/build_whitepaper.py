"""Convert ``docs/whitepaper.md`` to ``docs/whitepaper.pdf``.

Needs the ``docs`` extra (``pip install -e ".[docs]"``) and a Chromium-based browser such
as Edge or Chrome, which does the page layout. Run it from the project folder.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

SOURCE = Path("docs/whitepaper.md")
TARGET = Path("docs/whitepaper.pdf")
BROWSERS = (
    "msedge",
    "google-chrome",
    "chromium",
    "chrome",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)
STYLE = """
@page { size: Letter; margin: 22mm 22mm 20mm;
        @bottom-center { content: counter(page); font: 9pt Georgia, serif; color: #666; } }
body { font: 10.5pt/1.5 Georgia, 'Times New Roman', serif; color: #191919; margin: 0; }
h1, h2, h3 { font-family: 'Segoe UI', Helvetica, Arial, sans-serif; line-height: 1.25;
             break-after: avoid; }
h1 { font-size: 21pt; margin: 0 0 4pt; }
h2 { font-size: 13.5pt; margin: 17pt 0 5pt; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; }
p { margin: 0 0 7pt; orphans: 3; widows: 3; }
a { color: #1a5fb0; text-decoration: none; }
ul, ol { margin: 0 0 7pt; padding-left: 18pt; }
li { margin-bottom: 3pt; }
img { display: block; margin: 8pt auto 4pt; max-width: 100%; max-height: 78mm; }
p:has(> img) { break-inside: avoid; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 9.5pt;
        break-inside: avoid; }
th, td { text-align: left; padding: 4pt 6pt; border-bottom: 0.5pt solid #ccc; }
th { border-bottom: 1pt solid #191919; }
"""


def find_browser() -> str:
    """Return the first Chromium-based browser found."""
    for name in BROWSERS:
        path = shutil.which(name)
        if path:
            return path
    raise FileNotFoundError("No Edge, Chrome or Chromium found. Pass one with --browser.")


def build(browser: str) -> None:
    """Write the PDF."""
    body = markdown.markdown(SOURCE.read_text(encoding="utf-8"), extensions=["tables", "toc"])
    base = SOURCE.parent.resolve().as_uri()
    page = (
        f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><base href='{base}/'>"
        f"<title>Path Planning Among Moving Obstacles</title><style>{STYLE}</style></head>"
        f"<body>{body}</body></html>"
    )
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        html = Path(folder) / "whitepaper.html"
        html.write_text(page, encoding="utf-8")
        subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                f"--user-data-dir={Path(folder) / 'profile'}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={TARGET.resolve()}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=90,
        )
    print(f"Wrote {TARGET}")


def main() -> int:
    """Parse the arguments and build the PDF."""
    parser = argparse.ArgumentParser(description="Convert the whitepaper to PDF.")
    parser.add_argument("--browser", help="path to Edge, Chrome or Chromium")
    args = parser.parse_args()
    try:
        build(args.browser or find_browser())
    except (OSError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
