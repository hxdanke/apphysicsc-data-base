#!/usr/bin/env python
"""Survey the whole book for drawn fraction bars.

A stacked fraction prints its bar as a thin black rectangle (h ~0.72 pt).  Each
bar therefore pins a fraction exactly: the numerator sits just above it and the
denominator just below it.  This script counts the candidates and checks that
every bar really has text above AND below it (i.e. is a fraction, not a figure
stroke or an underline).
"""

from __future__ import annotations

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")

MAX_H = 1.6
MIN_W = 2.0


def bars_of(page):
    out = []
    for d in page.get_drawings():
        fill = d.get("fill")
        col = d.get("color")
        for it in d["items"]:
            if it[0] == "re":
                r = it[1]
                x0, x1 = min(r.x0, r.x1), max(r.x0, r.x1)
                y0, y1 = min(r.y0, r.y1), max(r.y0, r.y1)
                if y1 - y0 <= MAX_H and MIN_W <= x1 - x0:
                    out.append((x0, x1, (y0 + y1) / 2, fill, col, x1 - x0, y1 - y0))
            elif it[0] == "l":
                p1, p2 = it[1], it[2]
                x0, x1 = min(p1.x, p2.x), max(p1.x, p2.x)
                y0, y1 = min(p1.y, p2.y), max(p1.y, p2.y)
                if y1 - y0 <= MAX_H and MIN_W <= x1 - x0:
                    out.append((x0, x1, (y0 + y1) / 2, None, col, x1 - x0, y1 - y0))
    return out


def main() -> int:
    doc = pymupdf.open(PDF)
    n = len(doc)
    grand = total = orphan = 0
    for pno in range(n):
        page = doc[pno]
        bars = bars_of(page)
        if not bars:
            continue
        layout = page.get_text("dict")
        spans = []
        for blk in layout["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                for s in ln["spans"]:
                    if s["text"].strip():
                        spans.append(s)
        for x0, x1, y, fill, col, w, h in bars:
            total += 1
            above = [s for s in spans
                     if 0.5 < y - s["bbox"][3] < 15 and
                     min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
            below = [s for s in spans
                     if 0.5 < s["bbox"][1] - y < 15 and
                     min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
            if not above or not below:
                orphan += 1
                print(f"p{pno+1:4d} ORPHAN bar x {x0:7.2f}..{x1:7.2f} y {y:7.2f}"
                      f" w {w:6.2f} h {h:.2f} fill={fill} col={col}"
                      f"  above={len(above)} below={len(below)}")
            else:
                grand += 1
    print(f"\npages={n}  bars={total}  with-text-above-and-below={grand}  orphans={orphan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
