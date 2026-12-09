#!/usr/bin/env python
"""Dump spans and bars around a y-window so the radical geometry can be checked."""

from __future__ import annotations

import os
import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    pno = int(sys.argv[1]) - 1
    y0 = float(sys.argv[2])
    y1 = float(sys.argv[3])
    doc = pymupdf.open(PDF)
    page = doc[pno]
    print(f"===== page {pno + 1}  y {y0}..{y1}")
    layout = page.get_text("dict")
    for blk in layout["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for s in ln["spans"]:
                b = s["bbox"]
                if y0 - 6 <= b[1] <= y1 + 6 or y0 - 6 <= b[3] <= y1 + 6:
                    print(f"  SPAN x {b[0]:7.2f}..{b[2]:7.2f} y {b[1]:7.2f}..{b[3]:7.2f}"
                          f" h {b[3]-b[1]:5.2f} fl {s['flags']:2d} "
                          f"sz {s['size']:4.1f} {s['text']!r}")
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] != "re":
                continue
            r = it[1]
            a0, a1 = min(r.x0, r.x1), max(r.x0, r.x1)
            b0, b1 = min(r.y0, r.y1), max(r.y0, r.y1)
            if y0 - 6 <= b0 <= y1 + 6 and 2.0 <= a1 - a0 <= 200:
                print(f"  BAR  x {a0:7.2f}..{a1:7.2f} y {b0:7.2f}..{b1:7.2f}"
                      f" w {a1 - a0:6.2f} h {b1 - b0:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
