#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Render one scoring-guide PDF into the working directory.

Produces everything the transcription and cropping steps need:

    <work>/sg_tq<topic>.txt      plain text, for reading the questions
    <work>/st<topic>.json        block/figure geometry, for locating figures
    <work>/p<topic>/             one PNG per page at the CLI default DPI
    <work>/p<topic>-300/         one PNG per page at 300 dpi, for cropping

Usage::

    python extract_pdf.py --pdf path/to/SG_TQ4.1-....pdf --topic 4.1
    python extract_pdf.py --pdf ... --topic 4.1 --repo D:/AI Project/apphysicsc-data-base
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import SOURCE_DPI, WORK_DIR, find_repo, run_pdf_cli  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True, help="the scoring-guide PDF")
    ap.add_argument("--topic", required=True, help="topic label, e.g. 4.1")
    ap.add_argument("--repo", default=None, help="repository root (auto-detected)")
    args = ap.parse_args()

    repo = find_repo(args.repo)
    pdf = Path(args.pdf)
    if not pdf.exists():
        raise SystemExit("PDF not found: %s" % pdf)

    work = repo / WORK_DIR
    work.mkdir(parents=True, exist_ok=True)
    topic = args.topic

    txt = work / ("sg_tq%s.txt" % topic)
    struct = work / ("st%s.json" % topic)
    pages = work / ("p%s" % topic)
    pages300 = work / ("p%s-%d" % (topic, SOURCE_DPI))

    print(run_pdf_cli([str(pdf), str(txt), "--format", "txt"]))
    print(run_pdf_cli([str(pdf), str(struct), "--format", "structure"]))
    print(run_pdf_cli([str(pdf), str(pages), "--format", "png"]))
    print(run_pdf_cli([str(pdf), str(pages300), "--format", "png",
                       "--dpi", str(SOURCE_DPI)]))

    print("\nNext:")
    print("  1. read %s and transcribe every question" % txt.relative_to(repo))
    print("  2. use %s to locate figures (image blocks, vector overlays," % struct.relative_to(repo))
    print("     and the gap between a question number and its stem text)")
    print("  3. crop with crop_figure.py, then check with check_payload.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
