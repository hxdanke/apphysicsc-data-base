#!/usr/bin/env python
"""Report the corruption classes currently present in data/bank.json."""

from __future__ import annotations

import collections
import json
import os
import re

BANK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "data", "bank.json")

PATS = [
    ("empty_sqrt", r"\\sqrt\{\}"),
    ("mathrm_multitok", r"\\mathrm\{[^}]*[0-9\\][^}]*\}"),
    ("letter_space_digit", r"(?<![A-Za-z\\])[a-zA-Z]\s+[0-9](?![0-9])"),
    ("double_sup", r"\^\{[^}]*\}\s*\^"),
    ("frac_in_sup", r"\^\{[^{}]*\\frac"),
    ("bare_caret_group", r"\$\s*\^"),
    ("stray_ell0", r"\\ell\s*0(?![0-9])"),
    ("space_digit_space", r"[0-9]\s+[0-9]"),
    ("mathrm_glued_num", r"\\mathrm\{[^{}]*\}\s*[0-9]"),
]


def main() -> int:
    with open(BANK, encoding="utf-8") as f:
        bank = json.load(f)
    counts = collections.Counter()
    ex = collections.defaultdict(list)
    for q in bank["questions"]:
        fields = [("stem", q["stem"])] + [("c" + c["label"], c["text"])
                                          for c in q.get("choices") or []]
        for name, txt in fields:
            for pn, pt in PATS:
                if re.search(pt, txt):
                    counts[pn] += 1
                    if len(ex[pn]) < 8:
                        ex[pn].append(f"{q['id']}/{name}")
    for k, v in counts.items():
        print(f"### {k}: {v}")
        for e in ex[k]:
            print("   ", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
