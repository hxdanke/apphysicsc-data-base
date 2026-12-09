#!/usr/bin/env python
"""Splice the new fraction-reconstruction block into server/extract.py."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRACT = os.path.join(ROOT, "server", "extract.py")
BLOCK = os.path.join(ROOT, "scripts", "_new_block.txt")

START = ("# --------------------------------------------------------------------------- #\n"
         "# geometry-driven reconstruction of stacked fractions / radicals")
END = "def _attach_fraction(frac: str, latex: str) -> str:"


def main() -> int:
    src = open(EXTRACT, encoding="utf-8").read()
    i = src.find(START)
    j = src.find(END)
    if i < 0 or j < 0 or j <= i:
        print("anchors not found", i, j)
        return 1
    block = open(BLOCK, encoding="utf-8").read()
    out = src[:i] + block + src[j:]
    open(EXTRACT, "w", encoding="utf-8").write(out)
    print(f"replaced chars {i}..{j} ({j - i}) with {len(block)}")
    print(f"file is now {len(out)} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
