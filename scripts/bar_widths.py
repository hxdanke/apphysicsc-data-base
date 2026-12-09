#!/usr/bin/env python
"""Width distribution of h=0.72 rules, split by whether they look like a fraction.

A genuine fraction bar has a numerator above it and a denominator below it, and
both clusters are centred on the bar.  Table rules (pages 4-6) are wide and have
text on one side only.
"""

from __future__ import annotations

import os
import sys
from collections import Counter

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    doc = pymupdf.open(PDF)
    hist = Counter()
    rows = []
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
                h = y1 - y0
                w = x1 - x0
                if not (0.6 < h < 1.6 and 2.0 <= w <= 200):
                    continue
                y = (y0 + y1) / 2
                above = [s for s in spans
                         if 0.2 < y - s["bbox"][3] < 15 and
                         min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
                below = [s for s in spans
                         if 0.2 < s["bbox"][1] - y < 15 and
                         min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
                both = bool(above and below)
                bucket = "both" if both else ("above" if above else
                                              ("below" if below else "none"))
                hist[(bucket, int(w // 10) * 10)] += 1
                rows.append((pno + 1, x0, x1, y, w, bucket))

    print("width-decade histogram (bucket, w//10*10) -> count")
    for bucket in ("both", "above", "below", "none"):
        line = [f"{decade:>4}:{hist[(bucket, decade)]}"
                for decade in range(0, 210, 10) if hist[(bucket, decade)]]
        print(f"  {bucket:6s}  " + "  ".join(line))

    bothw = sorted(w for _, _, _, _, w, b in rows if b == "both")
    print(f"\nbars with text above AND below: {len(bothw)}")
    if bothw:
        print(f"  width min={bothw[0]:.2f} max={bothw[-1]:.2f}")
        print("  largest 15:", [f"{w:.2f}" for w in bothw[-15:]])
    onlyw = sorted(w for _, _, _, _, w, b in rows if b != "both")
    if onlyw:
        print(f"bars with one side only: {len(onlyw)}  min={onlyw[0]:.2f} max={onlyw[-1]:.2f}")
        small = [w for w in onlyw if w < 60]
        print(f"  of those, width < 60: {len(small)} -> {[f'{w:.2f}' for w in small[:40]]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
