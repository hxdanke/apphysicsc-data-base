#!/usr/bin/env python
"""Print every fraction / radical node the builder produces on given pages."""

from __future__ import annotations

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import extract as ex                      # noqa: E402
from server.fractions import Builder, Span as FSpan, collect_bars, node_latex  # noqa: E402

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    pages = [int(x) - 1 for x in sys.argv[1:]] or [125]
    doc = pymupdf.open(PDF)
    for pno in pages:
        page = doc[pno]
        layout = page.get_text("dict")
        fspans: list[FSpan] = []
        for blk in layout["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                for s in ln["spans"]:
                    if s["text"]:
                        fspans.append(FSpan(s["bbox"][0], s["bbox"][1], s["bbox"][2],
                                            s["bbox"][3], s["text"], s["flags"],
                                            s["size"]))
        bars = collect_bars(page)
        nodes = Builder(fspans, bars).run()
        print(f"########## PAGE {pno + 1}: {len(bars)} rules, "
              f"{sum(1 for n in nodes if n.kind != 'atom')} structures")
        for n in nodes:
            if n.kind == "atom":
                continue
            print(f"   {n.kind:5s} y {n.base_y:7.2f} x {n.x0:7.2f}..{n.x1:7.2f}  "
                  f"{node_latex(n, ex._frac_conv)!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
