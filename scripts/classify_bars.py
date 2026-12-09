#!/usr/bin/env python
"""Classify every thin rectangle on every page.

Categories seen in this book:
  * header rule      -- full width, h 0.48, near the top margin
  * figure stroke    -- h 0.48, recurring at identical coordinates
  * radical vinculum -- the horizontal bar \sqrt{} draws over its radicand;
                        always has a tall "v" glyph immediately to its left
  * fraction bar     -- h 0.72, text above AND below, centred on each other
"""

from __future__ import annotations

import os
import sys
from collections import Counter

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")

MAX_H = 1.6
MIN_W = 2.0
MAX_W = 200.0


def bars_of(page):
    out = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "re":
                r = it[1]
                x0, x1 = min(r.x0, r.x1), max(r.x0, r.x1)
                y0, y1 = min(r.y0, r.y1), max(r.y0, r.y1)
                if y1 - y0 <= MAX_H and MIN_W <= x1 - x0 <= MAX_W:
                    out.append((x0, x1, (y0 + y1) / 2, x1 - x0, y1 - y0))
            elif it[0] == "l":
                p1, p2 = it[1], it[2]
                x0, x1 = min(p1.x, p2.x), max(p1.x, p2.x)
                y0, y1 = min(p1.y, p2.y), max(p1.y, p2.y)
                if y1 - y0 <= MAX_H and MIN_W <= x1 - x0 <= MAX_W:
                    out.append((x0, x1, (y0 + y1) / 2, x1 - x0, y1 - y0))
    return out


def main() -> int:
    doc = pymupdf.open(PDF)
    cats = Counter()
    heights = Counter()
    odd = []
    for pno in range(len(doc)):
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
        for x0, x1, y, w, h in bars:
            heights[round(h, 2)] += 1
            above = [s for s in spans
                     if 0.2 < y - s["bbox"][3] < 15 and
                     min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
            below = [s for s in spans
                     if 0.2 < s["bbox"][1] - y < 15 and
                     min(x1, s["bbox"][2]) - max(x0, s["bbox"][0]) > -1.0]
            # radical glyph hugging the left end of the bar
            rad = [s for s in spans
                   if s["text"].strip()[:1] in "\u221a\u221b\u221c"
                   and -2.0 <= x0 - s["bbox"][2] <= 3.0
                   and s["bbox"][3] >= y - 1.0]
            if h < 0.6:
                cats["thin_figure_or_header"] += 1
                continue
            if rad:
                cats["vinculum"] += 1
                continue
            if above and below:
                cats["fraction_bar"] += 1
                continue
            cats["UNCLASSIFIED"] += 1
            odd.append((pno + 1, x0, x1, y, w, h, len(above), len(below), len(rad)))

    print("heights:", sorted(heights.items()))
    print()
    for k, v in cats.most_common():
        print(f"  {k:24s} {v}")
    print()
    for row in odd:
        print("  UNCLASSIFIED p%-4d x %7.2f..%7.2f y %7.2f w %6.2f h %.2f"
              " above=%d below=%d rad=%d" % row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
