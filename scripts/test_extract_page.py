#!/usr/bin/env python
"""Run the real extractor on a page range and print the resulting questions."""

from __future__ import annotations

import os
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server import extract  # noqa: E402

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")


def main() -> int:
    pages = [int(x) - 1 for x in sys.argv[1:]] or [106]
    doc = pymupdf.open(PDF)
    for p in pages:
        page = doc[p]
        lines = extract.reconstruct_lines(page)
        from server.extract import line_to_latex
        print(f"########## PAGE {p + 1} ({len(lines)} lines)")
        for ln in lines:
            print("  ", repr(line_to_latex(ln)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
