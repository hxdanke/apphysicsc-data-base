#!/usr/bin/env python
"""Exercise server.fractions.rebuild_row on known-bad pages."""

from __future__ import annotations

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server.fractions import Span, rebuild_row, Piece  # noqa: E402

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def show(p: Piece, ind=0):
    pad = "  " * ind
    if p.kind == "text":
        print(f"{pad}TEXT {p.text!r}")
    elif p.kind == "frac":
        print(f"{pad}FRAC num={''.join(s.text for s in p.num)!r} "
              f"den={''.join(s.text for s in p.den)!r}")
    elif p.kind == "sqrt":
        print(f"{pad}SQRT")
        show(p.body, ind + 1)


def main() -> int:
    p = int(sys.argv[1]) - 1
    doc = pymupdf.open(PDF)
    spans = []
    for blk in doc[p].get_text("dict")["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for s in ln["spans"]:
                if s["text"].strip():
                    spans.append(Span(s["bbox"][0], s["bbox"][1], s["bbox"][2],
                                      s["bbox"][3], s["text"], s["flags"], s["size"]))
    ylo = float(sys.argv[2]) if len(sys.argv) > 2 else 0
    yhi = float(sys.argv[3]) if len(sys.argv) > 3 else 9999
    sel = [s for s in spans if ylo <= s.y1 <= yhi]
    print(f"--- {len(sel)} spans in [{ylo},{yhi}]")
    unused, pieces = rebuild_row(sel)
    for pc in pieces:
        show(pc)
    if unused:
        print("UNUSED:", [s.text for s in unused])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
