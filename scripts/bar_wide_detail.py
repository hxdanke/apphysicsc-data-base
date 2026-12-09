#!/usr/bin/env python
"""Show the wide (>55pt) candidate bars together with the text above/below them."""

from __future__ import annotations

import os
import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    doc = pymupdf.open(PDF)
    seen_pages = set()
    for pno in range(len(doc)):
        page = doc[pno]
        layout = page.get_text("dict")
        spans = []
        for blk in layout["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                for s in ln["spans"]:
                    if s["text"].strip():
                        spans.append(s)
        for d in page.get_drawings():
            for it in d["items"]:
                if it[0] != "re":
                    continue
                r = it[1]
                x0, x1 = min(r.x0, r.x1), max(r.x0, r.x1)
                y0, y1 = min(r.y0, r.y1), max(r.y0, r.y1)
                h, w = y1 - y0, x1 - x0
                if not (0.6 < h < 1.6 and w > 55):
                    continue
                y = (y0 + y1) / 2
                above = [s for s in spans
                         if 0.2 < y - s["bbox"][3] < 15 and
                         min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
                below = [s for s in spans
                         if 0.2 < s["bbox"][1] - y < 15 and
                         min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
                if not (above and below):
                    continue
                seen_pages.add(pno + 1)
                ta = "".join(s["text"] for s in
                             sorted(above, key=lambda s: s["bbox"][0]))[:60]
                tb = "".join(s["text"] for s in
                             sorted(below, key=lambda s: s["bbox"][0]))[:60]
                print(f"p{pno+1:4d} y {y:7.2f} x {x0:7.2f}..{x1:7.2f} w {w:6.2f}")
                print(f"        above: {ta!r}")
                print(f"        below: {tb!r}")
    print("\npages with wide both-sided bars:", sorted(seen_pages))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
