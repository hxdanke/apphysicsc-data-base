#!/usr/bin/env python
"""Diagnose whether the source PDF draws explicit fraction bars.

If it does, every stacked fraction can be located exactly and no heuristics
(width, centre alignment, ...) are needed at all.
"""

from __future__ import annotations

import os
import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    pages = [int(x) - 1 for x in sys.argv[1:]] or [106, 124, 94, 89]
    doc = pymupdf.open(PDF)
    for pno in pages:
        page = doc[pno]
        draws = page.get_drawings()
        fill = page.get_texttrace() if hasattr(page, "get_texttrace") else []
        print(f"########## PAGE {pno + 1}: {len(draws)} drawings, {len(fill)} traces")
        total = 0
        for d in draws:
            for it in d["items"]:
                kind = it[0]
                if kind == "l":                      # line: p1 -> p2
                    p1, p2 = it[1], it[2]
                    dx, dy = abs(p2.x - p1.x), abs(p2.y - p1.y)
                    total += 1
                    if dy < 1.2 and 1.0 < dx < 80:
                        print(f"   RULE x {min(p1.x,p2.x):7.2f}..{max(p1.x,p2.x):7.2f}"
                              f"  y {p1.y:7.2f}  w {dx:6.2f}"
                              f"  color={d.get('color')} width={d.get('width')}")
                elif kind == "re":                   # rectangle
                    r = it[1]
                    if r.y1 - r.y0 < 1.5 and 1.0 < r.x1 - r.x0 < 80:
                        total += 1
                        print(f"   RECT x {r.x0:7.2f}..{r.x1:7.2f}  y {r.y0:7.2f}"
                              f"  w {r.x1 - r.x0:6.2f}  h {r.y1 - r.y0:.2f}"
                              f"  color={d.get('color')} fill={d.get('fill')}")
        print(f"   -> {total} total line/rect items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
