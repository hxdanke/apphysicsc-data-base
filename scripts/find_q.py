#!/usr/bin/env python
"""Print pdf page + full text of given question ids from a bank dump."""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "_new_extract.json")
wanted = set(sys.argv[2:])

with open(BANK, encoding="utf-8") as f:
    data = json.load(f)
qs = data["questions"] if isinstance(data, dict) else data

for q in qs:
    if wanted and q["id"] not in wanted:
        continue
    if wanted and wanted != {q["id"]}:
        pass
    src = q.get("source") or {}
    print(f"=== {q['id']}  pdf_page={src.get('pdf_page')} book_page={src.get('book_page')}")
    print("  STEM:", q["stem"][:400])
    for c in q.get("choices") or []:
        print(f"    {c.get('label')}: {c.get('text','')[:200]}")
