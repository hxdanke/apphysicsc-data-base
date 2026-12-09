#!/usr/bin/env python
"""Audit data/bank.json for extraction corruption patterns.

Reports every question whose stem/choices contain artefacts that cannot be
correct LaTeX, so a human (or the repair pass) can look at them.

    python scripts/audit_corruption.py
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, "data", "bank.json")

# Every pattern below is a symptom of the extractor losing structure.
PATTERNS = [
    ("dropped-ell", r"m\s+0\b|I\s+0\b|\b0\s*(?:/|\\)|\\ell\s*0\b(?!\d)"),
    ("space-in-var", r"(?<![A-Za-z])[a-zA-Z]\s+0(?![.\d])"),
    ("bare-sup", r"\^\s*\{?\s*\^"),
    ("frac-in-sup", r"\^\{[^}]*\\frac"),
    ("triple-var", r"\b[a-z]\s+[a-z]\s+[a-z]\s+[a-z]\b"),
    ("stray-ell", r"\\ell\s*0(?![0-9])"),
    ("empty-cmd", r"\\[a-zA-Z]+\s*\{\s*\}"),
    ("math-space-junk", r"\\\s+\\\s+\\"),
    ("num-space-num", r"\$[^$]*\d\s+\d[^$]*\$"),
    ("long-math-run", r"\$[^$]{60,}\$"),
    ("textbackslash", r"textbackslash"),
    ("dollar-in-math", r"\$[^$]*\$[^$]*\$[^$]*\$[^$]*\$"),
]


def field_texts(q):
    yield "stem", q.get("stem") or ""
    for c in q.get("choices") or []:
        yield "choice-" + str(c.get("label")), c.get("text") or ""


def main() -> int:
    with open(BANK, encoding="utf-8") as f:
        bank = json.load(f)
    qs = bank["questions"]

    hits = {name: [] for name, _ in PATTERNS}
    for q in qs:
        for fname, txt in field_texts(q):
            for name, pat in PATTERNS:
                if re.search(pat, txt):
                    if len(hits[name]) < 40:
                        hits[name].append(f"{q['id']} [{fname}]")

    total_flagged = set()
    for name, _ in PATTERNS:
        if hits[name]:
            print(f"### {name}: {len(hits[name])} shown")
            for h in hits[name][:40]:
                print("   ", h)
            total_flagged.update(hits[name])
    print("\nTOTAL distinct fields flagged:", len(total_flagged))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
