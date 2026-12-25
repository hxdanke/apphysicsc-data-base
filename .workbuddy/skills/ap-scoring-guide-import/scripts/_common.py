#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Shared helpers for the scoring-guide import scripts.

Everything here is deliberately dependency-light: only the standard library
plus Pillow (which the repo already requires for figure work).
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

#: Marker that identifies the repository root.
REPO_MARKER = os.path.join("scripts", "import_topic_questions.py")

#: The PDF CLI shipped with WorkBuddy.  Overridable with ``WORKBUDDY_PDF``.
PDF_CLI_DEFAULT = r"C:\Users\hxue7\.workbuddy\external-packages\pdf-cli\workbuddy-pdf.exe"

#: Pages are rasterised at this DPI before a figure is cut out of them.
SOURCE_DPI = 300
#: PDF points -> pixels at SOURCE_DPI.
PT = SOURCE_DPI / 72.0

#: Where working files live.  Never write scratch output into ``data/``.
WORK_DIR = os.path.join(".workbuddy", "tmp")


def find_repo(start: str | None = None) -> Path:
    """Walk up from *start* until the import script is found.

    Lets the scripts run from anywhere, including a skill directory that sits
    several levels below the repository root.
    """
    here = Path(start or __file__).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / REPO_MARKER).exists():
            return candidate
    raise SystemExit(
        "repository root not found (looked for %s); pass --repo explicitly" % REPO_MARKER)


def pdf_cli() -> str:
    """Locate the workbuddy-pdf executable."""
    override = os.environ.get("WORKBUDDY_PDF")
    if override and os.path.exists(override):
        return override
    found = shutil.which("workbuddy-pdf")
    if found:
        return found
    if os.path.exists(PDF_CLI_DEFAULT):
        return PDF_CLI_DEFAULT
    raise SystemExit(
        "workbuddy-pdf not found; set WORKBUDDY_PDF to its path")


def run_pdf_cli(args: list[str]) -> str:
    """Run the PDF CLI and return its combined output."""
    proc = subprocess.run([pdf_cli(), *args], capture_output=True, text=True,
                          errors="replace")
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise SystemExit("workbuddy-pdf failed:\n" + output[-2000:])
    return output.strip()


def page_image(repo: Path, topic: str, page: int, dpi: int = SOURCE_DPI):
    """Open one rendered page of a topic's scoring guide.

    ``topic`` is the label used when the pages were rendered (``4.1``, ``2.9``
    ...).  A 300 dpi render lives in ``<topic>-300``.
    """
    from PIL import Image

    suffix = "-300" if dpi == SOURCE_DPI else ""
    path = repo / WORK_DIR / ("p%s%s" % (topic, suffix)) / ("page-%04d.png" % page)
    if not path.exists():
        raise SystemExit("page image not found: %s (run extract_pdf.py first)" % path)
    return Image.open(path).convert("RGB")


def ink_bbox(image, threshold: int = 200):
    """Bounding box of everything darker than *threshold*, or None if blank."""
    bw = image.convert("L").point(lambda v: 255 if v < threshold else 0)
    return bw.getbbox()


def edge_ink(image, threshold: int = 200, band: int = 4) -> dict:
    """How much ink sits in the outermost *band* pixels of each edge.

    Anything above ~8 means a line, arrow or label runs into the border, which
    in a cropped figure almost always means the crop cut it off.
    """
    gray = image.convert("L")
    px = gray.point(lambda v: 255 if v < threshold else 0).load()
    w, h = gray.size
    return {
        "top": sum(1 for x in range(w) for y in range(band) if px[x, y]),
        "bottom": sum(1 for x in range(w) for y in range(h - band, h) if px[x, y]),
        "left": sum(1 for y in range(h) for x in range(band) if px[x, y]),
        "right": sum(1 for y in range(h) for x in range(w - band, w) if px[x, y]),
    }


def edge_is_clean(edges: dict, limit: int = 8) -> bool:
    return max(edges.values()) <= limit


def media_paths(repo: Path, name: str) -> tuple[Path, Path, Path]:
    """The three files a figure owns: final, source and sidecar.

    *name* may be given with or without the ``.png`` extension.
    """
    if not name.lower().endswith(".png"):
        name += ".png"
    media = repo / "data" / "media"
    final = media / name
    source = media / "_source" / name
    sidecar = media / "_source" / (name + ".json")
    return final, source, sidecar
