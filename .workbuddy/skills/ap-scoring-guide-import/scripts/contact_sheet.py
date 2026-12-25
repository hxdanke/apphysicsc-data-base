#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Lay figures out on one sheet so they can be checked by eye.

The automatic edge test cannot see a label that was never inside the crop box
at all -- a missing axis title, a caption that fell outside.  Reading a sheet
of every figure is what catches those.

Usage::

    python contact_sheet.py data/media/ap1_u4_41_q1.png data/media/ap1_u4_41_q4.png
    python contact_sheet.py --spec figures.json --out review.png
    python contact_sheet.py --glob 'data/media/ap1_u4_*.png' --out review.png
"""
from __future__ import annotations

import argparse
import glob
import json
import os

from PIL import Image, ImageDraw


def build(paths, out, columns=3, cell=(440, 250), frame=True, label_from=None):
    names = [os.path.basename(p) for p in paths]
    if label_from:
        names = [os.path.splitext(n)[0].replace(label_from, "") for n in names]

    rows = (len(paths) + columns - 1) // columns
    sheet = Image.new("RGB",
                      (columns * (cell[0] + 8) + 8, rows * (cell[1] + 22) + 8),
                      "white")
    draw = ImageDraw.Draw(sheet)

    for i, path in enumerate(paths):
        with Image.open(path) as image:
            image = image.convert("RGB")
            scale = min(cell[0] / image.size[0], cell[1] / image.size[1])
            thumb = image.resize((max(1, int(image.size[0] * scale)),
                                  max(1, int(image.size[1] * scale))))
        x = 8 + (i % columns) * (cell[0] + 8)
        y = 8 + (i // columns) * (cell[1] + 22)
        draw.text((x, y + 2), names[i], fill="red")
        sheet.paste(thumb, (x, y + 20))
        if frame:
            # The frame is the crop boundary: anything touching it was cut off.
            draw.rectangle((x, y + 20, x + thumb.size[0], y + 20 + thumb.size[1]),
                           outline="blue", width=1)

    sheet.save(out)
    return out, len(paths)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="*")
    ap.add_argument("--spec", help="JSON list of {name, box, ...}; uses the 'name' field")
    ap.add_argument("--glob", dest="pattern")
    ap.add_argument("--out", default="review.png")
    ap.add_argument("--columns", type=int, default=3)
    ap.add_argument("--cell", default="440x250")
    ap.add_argument("--no-frame", action="store_true")
    ap.add_argument("--strip", default=None,
                    help="text to drop from each label, e.g. ap1_u4_")
    args = ap.parse_args()

    if args.spec:
        with open(args.spec, encoding="utf-8") as fh:
            jobs = json.load(fh)
        paths = ["data/media/%s.png" % job["name"] for job in jobs]
    elif args.pattern:
        paths = sorted(glob.glob(args.pattern))
    else:
        paths = list(args.images)

    if not paths:
        raise SystemExit("no images given")

    cell = tuple(int(v) for v in args.cell.split("x"))
    out, count = build(paths, args.out, args.columns, cell,
                       frame=not args.no_frame, label_from=args.strip)
    print("wrote %s (%d image(s))" % (out, count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
