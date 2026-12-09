#!/usr/bin/env python
"""Run the current extractor over the whole book and dump it for diffing."""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from server import extract as extract_mod  # noqa: E402

PDF = (r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027"
       r"\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")
MEDIA = os.path.join(ROOT, "data", "media")
OUT = os.path.join(ROOT, "data", "_new_extract.json")


def main() -> int:
    qs = extract_mod.extract_pdf(
        PDF, MEDIA, "EB3", dpi=300,
        progress=lambda i, n: print(f"  page {i}/{n}", end="\r", flush=True))
    print(f"\n{len(qs)} questions")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"questions": qs}, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
