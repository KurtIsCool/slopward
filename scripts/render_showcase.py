#!/usr/bin/env python3
"""Render exact HTML/CSS showcase PNGs; --check needs the standard library only.

Rendering uses optional WeasyPrint and PyMuPDF. It does not execute JavaScript
or claim to test browser interactions. The code fixture check is local original
project code, never arbitrary input.
"""

import argparse
import ast
import hashlib
from html.parser import HTMLParser
import importlib.metadata
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "examples" / "showcase"
DEFAULT_OUTPUT = ROOT / "docs" / "assets"
MANIFEST_NAME = "showcase-manifest.json"
TOPICS = ("website", "writing", "code")
SOURCE_PATHS = (
    "examples/showcase/showcase.css",
    "examples/showcase/website.html",
    "examples/showcase/writing.html",
    "examples/showcase/code.html",
    "examples/showcase/mean_before.py",
    "examples/showcase/mean_after.py",
    "examples/showcase/check_code_example.py",
    "scripts/render_showcase.py",
)
CAPTION = "Illustrative example · edited demonstration, not a model benchmark."
WIDTH = 1200
SCALE = 2


class SourceText(HTMLParser):
    """Extract exact displayed function text and the board title from our HTML."""

    def __init__(self):
        super().__init__()
        self.functions = []
        self.in_pre = False
        self.in_h1 = False
        self.title = ""
        self.current = ""

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.in_pre = True
            self.current = ""
        if tag == "h1":
            self.in_h1 = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_pre = False
            self.functions.append(self.current)
        if tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.in_pre:
            self.current += data
        if self.in_h1:
            self.title += data


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_size(path):
    """Read the PNG IHDR without Pillow or other optional dependencies."""
    with path.open("rb") as stream:
        header = stream.read(24)
    if (len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n"
            or header[8:16] != b"\x00\x00\x00\rIHDR"):
        raise ValueError(f"Invalid PNG header: {path}")
    return struct.unpack(">II", header[16:24])


def source_hashes():
    return {name: sha256(ROOT / name) for name in SOURCE_PATHS}


def check(output):
    manifest = json.loads((output / MANIFEST_NAME).read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise ValueError("Unsupported showcase manifest schema")
    if manifest.get("caption") != CAPTION:
        raise ValueError("Missing illustrative-example disclosure")
    if manifest.get("sources") != source_hashes():
        raise ValueError("Showcase sources changed. Render the PNGs again.")
    expected = {f"before-after-{topic}.png" for topic in TOPICS}
    if {item["file"] for item in manifest["assets"]} != expected:
        raise ValueError("The manifest must contain the three expected PNGs")
    if len(manifest["assets"]) != len(expected):
        raise ValueError("Duplicate showcase manifest entry")
    for item in manifest["assets"]:
        path = output / item["file"]
        dimensions = png_size(path)
        if dimensions != (item["width"], item["height"]):
            raise ValueError(f"PNG dimensions changed: {item['file']}")
        if dimensions[0] != WIDTH * SCALE or dimensions[1] <= 0:
            raise ValueError(f"Unexpected PNG dimensions: {item['file']}")
        if path.stat().st_size != item["bytes"] or sha256(path) != item["sha256"]:
            raise ValueError(f"PNG bytes changed: {item['file']}")
    print("Showcase check passed: 3 PNG hashes, dimensions, and source hashes match.")
    print("This checks artifact consistency, not prompt efficacy or visual quality.")


def fixture_function(name):
    text = (SOURCE / name).read_text(encoding="utf-8")
    function = next(node for node in ast.parse(text).body
                    if isinstance(node, ast.FunctionDef) and node.name == "mean")
    return "\n".join(text.splitlines()[function.lineno - 1:function.end_lineno])


def normalized(text):
    return " ".join(text.split())


def render(output):
    try:
        from weasyprint import CSS, HTML, URLFetcher
        import fitz
    except ImportError as exc:
        raise RuntimeError(
            "Rendering needs optional packages: python -m pip install weasyprint==70.0 PyMuPDF\n"
            "Committed PNGs and --check do not need these dependencies."
        ) from exc

    class LocalResources(URLFetcher):
        def fetch(self, url, headers=None):
            parsed = urlsplit(url)
            path = Path(unquote(parsed.path)).resolve()
            if parsed.scheme != "file" or not path.is_relative_to(SOURCE):
                raise ValueError(f"Only showcase-local resources are allowed: {url}")
            return super().fetch(url, headers)

    local_resource = LocalResources(allowed_protocols={"file"}, fail_on_errors=True)

    # These are the original, reviewed local fixtures, not imported user code.
    code_result = subprocess.run(
        [sys.executable, "-B", str(SOURCE / "check_code_example.py")],
        check=True, capture_output=True, text=True,
    )
    print(code_result.stdout.strip())
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "caption": CAPTION,
        "purpose": "Original edited demonstrations; no measured model comparison.",
        "license": "MIT; see the repository LICENSE",
        "sources": source_hashes(),
        "renderer": {
            "engine": "WeasyPrint HTML/CSS to PDF; PyMuPDF PDF to PNG",
            "weasyprint_version": importlib.metadata.version("weasyprint"),
            "pymupdf_version": importlib.metadata.version("PyMuPDF"),
            "width_css_px": WIDTH,
            "pixels_per_css_px": SCALE,
            "network_access": "disabled by local-only resource fetcher",
            "javascript": "not executed; browser interactions not tested",
        },
        "checks": [
            "Each HTML layout fits on one PDF page",
            "Title and disclosure are present in extracted rendered text",
            "Rendered text bounding boxes fit inside the exported image",
            "Displayed Python functions equal the accompanying source functions",
            "Displayed empty and nonempty cases plus two preservation controls executed",
        ],
        "assets": [],
    }
    print_css = CSS(string="""
        @page { size: 1200px 1800px; margin: 0; background: #f4f2e9; }
        html, body { width: 1200px; }
        dialog { display: none !important; }
    """)
    for topic in TOPICS:
        path = SOURCE / f"{topic}.html"
        parsed = SourceText()
        parsed.feed(path.read_text(encoding="utf-8"))
        if topic == "code":
            expected = [fixture_function(name) for name in ("mean_before.py", "mean_after.py")]
            if parsed.functions != expected:
                raise ValueError("Displayed Python differs from source fixtures")
        rendered = HTML(filename=path, url_fetcher=local_resource).render(stylesheets=[print_css])
        if len(rendered.pages) != 1:
            raise ValueError(f"{topic} unexpectedly spans {len(rendered.pages)} pages")
        document = fitz.open(stream=rendered.write_pdf(), filetype="pdf")
        page = document[0]
        text = normalized(page.get_text())
        for required in (CAPTION, parsed.title):
            if normalized(required) not in text:
                raise ValueError(f"Required rendered text is absent from {topic}: {required}")
        text_blocks = [block for block in page.get_text("blocks") if block[6] == 0]
        if not text_blocks:
            raise ValueError(f"No text was rendered for {topic}")
        if any(block[0] < -0.1 or block[2] > WIDTH * 0.75 + 0.1 for block in text_blocks):
            raise ValueError(f"Rendered text overflows the board width: {topic}")
        # Keep 32 CSS px after the last text baseline box. The final content is
        # always the caption; no charts or graphics extend below it.
        bottom = math.ceil((max(block[3] for block in text_blocks) + 24) * 4 / 3) * 0.75
        clip = fitz.Rect(0, 0, WIDTH * 0.75, bottom)
        pixmap = page.get_pixmap(matrix=fitz.Matrix(SCALE / 0.75, SCALE / 0.75),
                                 clip=clip, alpha=False)
        output_path = output / f"before-after-{topic}.png"
        pixmap.save(output_path)
        width, height = png_size(output_path)
        manifest["assets"].append({
            "file": output_path.name, "width": width, "height": height,
            "bytes": output_path.stat().st_size, "sha256": sha256(output_path),
            "source": f"examples/showcase/{topic}.html",
        })
        print(f"Rendered {output_path.name}: {width} × {height}, {output_path.stat().st_size:,} bytes")
        document.close()
    (output / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    check(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT,
                        help="PNG and manifest directory (default: docs/assets)")
    parser.add_argument("--check", action="store_true",
                        help="Validate hashes and dimensions; standard library only")
    args = parser.parse_args()
    try:
        if args.check:
            check(args.output_dir)
        else:
            render(args.output_dir)
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Showcase error: {exc}\n")


if __name__ == "__main__":
    main()
