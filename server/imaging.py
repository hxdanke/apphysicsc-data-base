"""Figure cropping, without ever losing the picture.

A figure cut out of a page is never right the first time: the boundary that
looked generous can clip a label, or keep a sliver of the line below it.  Making
that a one-way edit means a bad crop can only be fixed by going back to the PDF.

So every figure keeps its **source** -- the file exactly as it was before the
first crop -- under ``data/media/_source/``.  The crop is a rectangle over that
source, stored beside it, and the visible file is always *rendered from the
source*.  Adjusting a boundary therefore works in both directions, and ``reset``
restores the whole picture.

Only the crop rectangle is state; the source is immutable once written.
"""

from __future__ import annotations

import json
import os
import shutil

from . import courses as courses_mod

MEDIA_DIR = courses_mod.MEDIA_DIR
SOURCE_DIR = os.path.join(MEDIA_DIR, "_source")

#: What a crop may be applied to.  A PDF or an SVG has no pixels to crop, and a
#: placeholder has nothing in it worth cutting.
CROPPABLE = (".png", ".jpg", ".jpeg")

#: A crop smaller than this is a slip of the mouse, not an intention.
MIN_SIDE = 24

#: ``Pillow`` is the only optional dependency in the server.  Without it the app
#: still browses, composes and exports; only this one feature reports why it is
#: unavailable, the same way a missing TeX engine does.
try:  # pragma: no cover - exercised by the ImportError branch
    from PIL import Image
except Exception:  # noqa: BLE001
    Image = None


class ImagingError(Exception):
    """A refused crop: the message is shown to the teacher as it is."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def available() -> bool:
    return Image is not None


def _require_pillow() -> None:
    if Image is None:
        raise ImagingError(
            "Cropping needs Pillow on the server (pip install pillow).", 501)


def normalise(path: str) -> str:
    """``media/x.png`` from whatever the browser sent, or a refusal.

    The browser may hand back ``/media/x.png`` or the ``/api/file?path=`` form;
    both mean the same file.  Anything that resolves outside the media store --
    ``../``, an absolute path -- is refused rather than normalised away.
    """
    text = str(path or "").strip().replace("\\", "/").lstrip("/")
    if text.startswith("api/file"):
        from urllib.parse import parse_qs, urlparse
        query = parse_qs(urlparse("/" + text).query)
        text = (query.get("path") or [""])[0]
    if not text.startswith("media/"):
        raise ImagingError(f"'{path}' is not a figure in the media store")
    if ".." in text.split("/"):
        raise ImagingError("path outside the media store")
    suffix = os.path.splitext(text)[1].lower()
    if suffix not in CROPPABLE:
        raise ImagingError("only PNG and JPEG figures can be cropped")
    full = os.path.normpath(os.path.join(courses_mod.DATA_DIR, text))
    if os.path.commonpath([full, os.path.normpath(MEDIA_DIR)]) != os.path.normpath(MEDIA_DIR):
        raise ImagingError("path outside the media store")
    if not os.path.exists(full):
        raise ImagingError("figure not found", 404)
    return text


def _paths(rel: str) -> tuple[str, str, str]:
    """(visible file, source file, crop sidecar) for a normalised path."""
    full = os.path.join(courses_mod.DATA_DIR, rel)
    name = os.path.basename(rel)
    return full, os.path.join(SOURCE_DIR, name), os.path.join(SOURCE_DIR, name + ".json")


def _read_state(rel: str) -> dict:
    _, source, sidecar = _paths(rel)
    try:
        with open(sidecar, "r", encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    if not isinstance(state.get("crop"), list):
        state = {}
    return state


def _write_state(rel: str, crop: list) -> None:
    _, _, sidecar = _paths(rel)
    os.makedirs(SOURCE_DIR, exist_ok=True)
    with open(sidecar, "w", encoding="utf-8") as f:
        json.dump({"crop": crop}, f, indent=1)


def ensure_source(rel: str) -> str:
    """Return the source file, taking the current picture as the source once.

    The first time a figure is cropped the file on disk *is* the whole picture,
    so it becomes the source.  From then on the source never changes.
    """
    _require_pillow()
    visible, source, _ = _paths(rel)
    if not os.path.exists(source):
        os.makedirs(SOURCE_DIR, exist_ok=True)
        shutil.copyfile(visible, source)
    return source


def source_path(rel: str) -> str:
    """The untouched picture the crop is measured against."""
    return ensure_source(rel)


def meta(rel: str) -> dict:
    """What the viewer needs: the whole picture, its size, and where the crop is."""
    _require_pillow()
    source = ensure_source(rel)
    with Image.open(source) as img:
        width, height = img.size
    state = _read_state(rel)
    crop = state.get("crop") or [0, 0, width, height]
    crop = _clamp(crop, width, height)
    return {
        "path": rel,
        "source_url": "/api/images/source?path=" + rel,
        "source_width": width,
        "source_height": height,
        "crop": crop,
    }


def _clamp(crop, width: int, height: int) -> list:
    """Keep a rectangle inside the picture, with the sides in order."""
    try:
        left, top, right, bottom = (int(round(float(v))) for v in crop)
    except (TypeError, ValueError):
        raise ImagingError("crop must be four numbers: left, top, right, bottom")
    left, right = sorted((max(0, min(left, width)), max(0, min(right, width))))
    top, bottom = sorted((max(0, min(top, height)), max(0, min(bottom, height))))
    if right - left < MIN_SIDE or bottom - top < MIN_SIDE:
        raise ImagingError(f"a crop must be at least {MIN_SIDE} x {MIN_SIDE} pixels")
    return [left, top, right, bottom]


def apply_crop(rel: str, crop) -> dict:
    """Re-cut the visible file from the source and remember where the cut is."""
    _require_pillow()
    source = ensure_source(rel)
    with Image.open(source) as img:
        width, height = img.size
        rect = _clamp(crop, width, height)
        out = img.crop(tuple(rect))
        visible, _, _ = _paths(rel)
        tmp = visible + ".tmp"
        fmt = "PNG" if visible.lower().endswith(".png") else "JPEG"
        out.save(tmp, format=fmt, optimize=True)
    os.replace(tmp, visible)
    _write_state(rel, rect)
    return {"path": rel, "crop": rect,
            "width": rect[2] - rect[0], "height": rect[3] - rect[1]}


def reset(rel: str) -> dict:
    """Put the whole picture back."""
    _require_pillow()
    source = ensure_source(rel)
    with Image.open(source) as img:
        width, height = img.size
    return apply_crop(rel, [0, 0, width, height])
