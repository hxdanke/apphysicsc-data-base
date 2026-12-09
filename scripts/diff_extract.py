#!/usr/bin/env python
"""Diff a fresh extraction against the current bank and report what changed."""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return {q["id"]: q for q in (d["questions"] if isinstance(d, dict) else d)}


def main() -> int:
    old = load(os.path.join(ROOT, "data", "bank.backup-prefrac.json"))
    new = load(os.path.join(ROOT, "data", "_new_extract.json"))
    only_old = sorted(set(old) - set(new))
    only_new = sorted(set(new) - set(old))
    print(f"old {len(old)}  new {len(new)}")
    print(f"only in old ({len(only_old)}):", only_old)
    print(f"only in new ({len(only_new)}):", only_new)

    changed = 0
    for qid in sorted(set(old) & set(new)):
        o, n = old[qid], new[qid]
        if o["stem"] != n["stem"]:
            changed += 1
            print(f"\n### {qid} STEM")
            print("  OLD:", o["stem"][:300])
            print("  NEW:", n["stem"][:300])
        for oc, nc in zip(o.get("choices") or [], n.get("choices") or []):
            if oc.get("text") != nc.get("text"):
                print(f"\n### {qid} choice {oc.get('label')}")
                print("  OLD:", oc.get("text"))
                print("  NEW:", nc.get("text"))
    print(f"\nchanged stems: {changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
