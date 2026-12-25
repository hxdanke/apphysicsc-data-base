#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Compile a topic's questions to a real PDF and render it for review.

This is the step that proves the import actually works: a figure path that is
wrong, a maths run that LaTeX rejects, or a table that overflows the page all
show up here and nowhere earlier.

Usage::

    python compile_preview.py --course ap1 --topics 4.1 4.2 4.3 4.4
    python compile_preview.py --course ap1 --topics 4.1 --no-render
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import WORK_DIR, find_repo, run_pdf_cli  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--course", required=True)
    ap.add_argument("--topics", nargs="+", required=True,
                    help="topic ids, e.g. 4.1 4.2")
    ap.add_argument("--out", default=None, help="work directory (default under .workbuddy/tmp)")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--repo", default=None)
    args = ap.parse_args()

    repo = find_repo(args.repo)
    sys.path.insert(0, str(repo))
    from server import latex  # noqa: E402  (needs the repo on sys.path)

    bank_path = repo / "data" / "banks" / args.course / "bank.json"
    with open(bank_path, encoding="utf-8") as fh:
        bank = json.load(fh)

    wanted = set(args.topics)
    questions = [q for q in bank["questions"] if q.get("topic") in wanted]
    questions.sort(key=lambda q: (q.get("topic", ""), q.get("number", 0)))
    if not questions:
        raise SystemExit("no questions found for topics %s" % sorted(wanted))

    work = Path(args.out) if args.out else repo / WORK_DIR / ("compile_%s_%s" % (
        args.course, "_".join(t.replace(".", "") for t in args.topics)))
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    title = "AP Physics — Topic Questions %s" % ", ".join(sorted(wanted))
    source = latex.build_document(questions, title=title,
                                  show_answer=True, show_solution=True)
    result = latex.compile_pdf(source, workdir=str(work), jobname="preview")

    if not result["ok"]:
        print("compile FAILED (reason: %s)" % result["reason"])
        print(result["log"][-4000:])
        return 1

    log = result["log"]
    errors = [line for line in log.splitlines()
              if line.startswith("!") or
              ("error:" in line.lower() and "fontconfig" not in line.lower())]
    print("compiled %d question(s) -> %s" % (len(questions), result["pdf"]))
    print("engine: %s, LaTeX errors: %d" % (result["engine"], len(errors)))
    for line in errors[:10]:
        print("  " + line[:200])
    if errors:
        return 1

    if args.no_render:
        return 0

    pages = work / "pages"
    print(run_pdf_cli([result["pdf"], str(pages), "--format", "png"]))

    rendered = sorted(glob.glob(str(pages / "page-*.png")))
    if not rendered:
        print("no page images were produced")
        return 1

    from contact_sheet import build
    per_sheet = 8
    for start in range(0, len(rendered), per_sheet):
        out = work / ("sheet_%d.png" % (start // per_sheet + 1))
        build(rendered[start:start + per_sheet], str(out), columns=4,
              cell=(330, 470), frame=False)
        print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
