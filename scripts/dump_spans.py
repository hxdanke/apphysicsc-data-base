#!/usr/bin/env python
"""Dump raw span geometry for a page range of the source PDF (debug aid).

    python scripts/dump_spans.py PAGE [PAGE ...]
"""

from __future__ import annotations

import sys

import pymupdf

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    pages = [int(x) - 1 for x in sys.argv[1:]] or [0]
    doc = pymupdf.open(PDF)
    for p in pages:
        page = doc[p]
        print(f"########## PAGE {p + 1} ##########")
        d = page.get_text("dict")
        for blk in d["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                y = ln["bbox"][1]
                txt = "".join(s["text"] for s in ln["spans"])
                print(f"[line y0={y:7.1f} x0={ln['bbox'][0]:6.1f}] {txt!r}")
                for s in ln["spans"]:
                    b = s["bbox"]
                    print(f"      y0={b[1]:7.1f} y1={b[3]:7.1f} x0={b[0]:6.1f} "
                          f"x1={b[2]:6.1f} f={s['flags']:2d} sz={s['size']:4.1f} {s['text']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
