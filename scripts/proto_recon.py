#!/usr/bin/env python
"""Prototype: geometry-driven reconstruction of stacked fractions + radicals.

Approach
--------
1. Group the page into *visual rows* using the **dominant baseline** (the median
   bottom of the spans on the line).  Lines that share a baseline are one row.
2. A stacked fraction reveals itself as a short token that sits on its own
   baseline *above* another line, with horizontal overlap, AND a matching token
   on a baseline *below* the row baseline.  The fraction bar is where pymupdf
   drops a tiny horizontal rule (drawn object) - but since we cannot see it,
   use the y-gap centre as the bar.
3. Rebuild: numerator text + "\\frac{num}{den}" injected at the x-position of the
   numerator, and the denominator spans removed from their host line.

This script prints the reconstructed LaTeX for a chosen page so the rules can be
checked against the source before touching server/extract.py.
"""

from __future__ import annotations

import re
import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def spans_of(page):
    out = []
    for blk in page.get_text("dict")["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for s in ln["spans"]:
                out.append({
                    "x0": s["bbox"][0], "y0": s["bbox"][1],
                    "x1": s["bbox"][2], "y1": s["bbox"][3],
                    "text": s["text"], "flags": s["flags"], "size": s["size"],
                })
    return out


def main() -> int:
    p = int(sys.argv[1]) - 1
    doc = pymupdf.open(PDF)
    page = doc[p]
    spans = spans_of(page)
    spans.sort(key=lambda s: (round(s["y0"]), s["x0"]))
    for s in spans:
        print(f"y0={s['y0']:7.1f} y1={s['y1']:7.1f} x0={s['x0']:6.1f} "
              f"x1={s['x1']:6.1f} sz={s['size']:4.1f} f={s['flags']:2d} {s['text']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
