#!/usr/bin/env python
"""Survey stacked-fraction / radical layouts across the whole source PDF.

Prints every group of lines that look like a numerator/denominator pair (a short
token raised above a line that is horizontally overlapping, or a lowered token),
so the reconstruction rules can be derived from real data.

    python scripts/survey_stack.py [START] [END]
"""

from __future__ import annotations

import re
import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")

RE_QNUM = re.compile(r"^(\d+)\.\s*$")
RE_CHOICE = re.compile(r"^\([A-E]\)\s*$")


def main() -> int:
    lo = (int(sys.argv[1]) - 1) if len(sys.argv) > 1 else 0
    hi = int(sys.argv[2]) if len(sys.argv) > 2 else 140
    doc = pymupdf.open(PDF)
    for p in range(lo, min(hi, doc.page_count)):
        page = doc[p]
        lines = []
        for blk in page.get_text("dict")["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                txt = "".join(s["text"] for s in ln["spans"]).strip()
                if not txt:
                    continue
                lines.append({
                    "y0": ln["bbox"][1], "y1": ln["bbox"][3],
                    "x0": ln["bbox"][0], "x1": ln["bbox"][2], "t": txt,
                })
        # a "raised" line: its baseline sits clearly above some neighbour it overlaps
        for a in lines:
            if RE_QNUM.match(a["t"]) or RE_CHOICE.match(a["t"]):
                continue
            for b in lines:
                if b is a or b is None:
                    continue
                if b["x1"] < a["x0"] or b["x0"] > a["x1"]:
                    continue
                dy = b["y0"] - a["y0"]
                if 4 < dy < 9:   # a sits above b overlapping it
                    print(f"p{p+1}: NUM {a['t']!r:22s} y={a['y0']:.0f} "
                          f"over DEN {b['t']!r:30s} y={b['y0']:.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
