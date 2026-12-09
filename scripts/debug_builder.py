#!/usr/bin/env python
"""Trace why a fraction rule fails or picks what it picks."""

from __future__ import annotations

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server.fractions as fr  # noqa: E402

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")

orig_fraction = fr.Builder._fraction
orig_radical = fr.Builder._radical


def traced_fraction(self, bar, bot):
    ok = orig_fraction(self, bar, bot)
    print(f"    frac attempt bar y={bar.y:7.2f} x {bar.x0:7.2f}..{bar.x1:7.2f}"
          f" -> {ok}")
    return ok


def traced_radical(self, bar, glyph, bot):
    ok = orig_radical(self, bar, glyph, bot)
    print(f"    sqrt attempt bar y={bar.y:7.2f} x {bar.x0:7.2f}..{bar.x1:7.2f}"
          f" glyph {glyph.spans[0].text!r} x {glyph.x0:7.2f}..{glyph.x1:7.2f}"
          f" -> {ok}")
    return ok


fr.Builder._fraction = traced_fraction
fr.Builder._radical = traced_radical


def main() -> int:
    pno = int(sys.argv[1]) - 1
    doc = pymupdf.open(PDF)
    page = doc[pno]
    layout = page.get_text("dict")
    fspans = []
    for blk in layout["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for s in ln["spans"]:
                if s["text"]:
                    fspans.append(fr.Span(s["bbox"][0], s["bbox"][1], s["bbox"][2],
                                          s["bbox"][3], s["text"], s["flags"],
                                          s["size"]))
    bars = fr.collect_bars(page)
    print("rules:")
    for b in sorted(bars, key=lambda b: b.y):
        print(f"   y {b.y:7.2f} x {b.x0:7.2f}..{b.x1:7.2f}")
    print("trace:")
    nodes = fr.Builder(fspans, bars).run()
    print("result:")
    for n in nodes:
        if n.kind != "atom":
            print(f"   {n.kind} y {n.base_y:7.2f}  {fr.node_latex(n, lambda t: t)!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
