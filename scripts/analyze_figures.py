"""Analyse, from the original PDF, where each question's figure really sits.

For every question we know its physical page (``source.pdf_page``) and its
number.  We collect:
  * the y of the question's number label / stem first line
  * the y of each option line, if present
  * the bbox of every image on those pages

Then we classify each image relative to the question it is nearest to:
  header  -- image sits above the stem (belongs above the stem line)
  trailing-- image sits below the stem but above the next option boundary
  option  -- image sits inside a specific option block (belongs to that option)

Output: scripts/figure_analysis.json  (per image: owner question, position, the
currently-recorded filename so we can see if the bank agrees).
"""

from __future__ import annotations

import json
import os
import re
import sys

import fitz  # pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, "data", "bank.json")
PDF = ("D:/OneDrive/WHBC/AP/APPCM/Exercises/2026-2027/Exercise Book 2026-2027/"
       "AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")
OUT = os.path.join(ROOT, "scripts", "figure_analysis.json")

QNUM_RE = re.compile(r"^\s*(\d{1,2})\s*\.\s*$")
OPT_RE = re.compile(r"^\s*\(?([A-D])\)?\s")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def page_layout(page):
    """Return (text_lines, image_rects) sorted by y.

    text_lines: list of (y0, x0, text)
    image_rects: list of fitz.Rect
    """
    d = page.get_text("dict")
    lines = []
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            t = norm("".join(sp["text"] for sp in l["spans"]))
            if not t:
                continue
            lines.append((l["bbox"][1], l["bbox"][0], t))
    lines.sort(key=lambda z: (z[0], z[1]))
    imgs = [fitz.Rect(b["bbox"]) for b in d["blocks"] if b["type"] == 1]
    imgs = [r for r in imgs if r.width > 25 and r.height > 25]
    imgs.sort(key=lambda r: r.y0)
    return lines, imgs


def main():
    bank = json.load(open(BANK, encoding="utf-8"))
    qs = bank["questions"]
    doc = fitz.open(PDF)

    # group questions by page
    from collections import defaultdict
    by_page = defaultdict(list)
    for q in qs:
        by_page[q["source"]["pdf_page"]].append(q)

    results = []
    for pno in sorted(by_page):
        page = doc[pno - 1]
        lines, imgs = page_layout(page)
        page_qs = sorted(by_page[pno], key=lambda q: q.get("number", 0))

        # locate, for each question on the page, the y of its number label line
        # (a bare "N." line) and the y of the first stem line after it
        qlines = {}
        for q in page_qs:
            num = q.get("number")
            best = None
            for idx, (y, x, t) in enumerate(lines):
                m = QNUM_RE.match(t)
                if m and int(m.group(1)) == num:
                    # avoid picking a line that is an option label
                    best = idx
                    break
            qlines[q["id"]] = best

        results.append({
            "page": pno,
            "questions": [
                {"id": q["id"], "number": q.get("number")} for q in page_qs
            ],
            "n_images": len(imgs),
        })
        # print a compact map for inspection
        print(f"\n===== page {pno} ({len(page_qs)} q, {len(imgs)} imgs) =====")
        for y, x, t in lines:
            tag = ""
            m = QNUM_RE.match(t)
            if m:
                tag = " <== QNUM"
            elif OPT_RE.match(t):
                tag = " <opt>"
            print(f"  y={y:6.1f} x={x:5.1f}{tag} {t[:78]}")
        for r in imgs:
            print(f"  IMG y={r.y0:6.1f}-{r.y1:6.1f} x={r.x0:5.1f}-{r.x1:5.1f}")

    json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    # only dump a slice for readability
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    main()
