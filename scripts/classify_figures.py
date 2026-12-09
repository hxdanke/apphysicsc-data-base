"""Classify, for every question in the bank, where each figure belongs.

Method (all coordinates from the original PDF, top-left origin, y grows down):

1. For each physical page, collect text lines (y, x, text) and image rects.
2. A question's "anchor" is the y of its bare number label line ("3.").
   The stem spans from that y to the first option label "(A)" (or, if there
   are no options, to the next question's anchor / page bottom).
3. Each image is attributed to the question whose vertical span contains it,
   or -- when it falls in a gap -- to the nearest question above it.
4. Within a question, classify the image:
     header   -- image y0 lies ABOVE the number anchor (printed above the stem)
     trailing -- image y0 lies inside the stem span but the stem text above and
                 below it exists (figure is part of the stem, after the prose)
     other    -- image y0 lies within an option block, attributed to that option
5. Emit one record per image with: filename (matched by geometry to the media
   file the extractor produced), owner question id, position, and option letter.

The filename match is done by rendering order per question (the extractor named
files u<unit>_<topic>_q<num>_<seq>.png sequentially), so we only need to know
how many images belong to each question and in what order.
"""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict

import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, "data", "bank.json")
PDF = ("D:/OneDrive/WHBC/AP/APPCM/Exercises/2026-2027/Exercise Book 2026-2027/"
       "AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf")
OUT = os.path.join(ROOT, "scripts", "figure_plan.json")

QNUM_RE = re.compile(r"^\s*(\d{1,2})\s*\.\s*$")
OPT_RE = re.compile(r"^\s*\(([A-D])\)\s*$")
# sometimes the label is glued to the option text, e.g. "(A) 11.0 m/s"
OPT_GLUE_RE = re.compile(r"^\s*\(([A-D])\)\s+\S")


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def page_layout(page):
    d = page.get_text("dict")
    lines = []
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            t = norm("".join(sp["text"] for sp in l["spans"]))
            if t:
                lines.append((l["bbox"][1], l["bbox"][0], t))
    lines.sort(key=lambda z: (z[0], z[1]))
    imgs = [fitz.Rect(b["bbox"]) for b in d["blocks"] if b["type"] == 1]
    imgs = [r for r in imgs if r.width > 25 and r.height > 25]
    imgs.sort(key=lambda r: (r.y0, r.x0))
    return lines, imgs


def option_lines(lines):
    """Return list of (letter, y) for option labels."""
    out = []
    for y, x, t in lines:
        m = OPT_RE.match(t)
        if m:
            out.append((m.group(1), y))
            continue
        m = OPT_GLUE_RE.match(t)
        if m and x < 130:  # option label is near the left column
            out.append((m.group(1), y))
    # keep first occurrence of each letter in reading order
    seen = {}
    for letter, y in out:
        if letter not in seen:
            seen[letter] = y
    return sorted(seen.items(), key=lambda z: z[1])


def main():
    bank = json.load(open(BANK, encoding="utf-8"))
    qs = bank["questions"]
    doc = fitz.open(PDF)

    by_page = defaultdict(list)
    for q in qs:
        by_page[q["source"]["pdf_page"]].append(q)

    # First pass: anchors per question (page -> sorted by y)
    anchors = {}  # qid -> (page, y)
    page_anchor_list = defaultdict(list)
    for pno, page_qs in by_page.items():
        page = doc[pno - 1]
        lines, _ = page_layout(page)
        for q in page_qs:
            num = q.get("number")
            y = None
            for yy, xx, t in lines:
                m = QNUM_RE.match(t)
                if m and int(m.group(1)) == num:
                    y = yy
                    break
            if y is None:
                # fall back: a line that starts with "N." glued to text
                for yy, xx, t in lines:
                    m = re.match(r"^\s*(\d{1,2})\.\s", t)
                    if m and int(m.group(1)) == num and xx < 80:
                        y = yy
                        break
            anchors[q["id"]] = (pno, y)
            page_anchor_list[pno].append((y if y is not None else 1e9, q["id"]))
        page_anchor_list[pno].sort()

    # Second pass: attribute images
    plan = []  # list of dicts per question: {id, images:[{file,pos,opt}]}
    qimg = defaultdict(list)  # qid -> list of (y0, rect, pos, opt)

    for pno, page_qs in by_page.items():
        page = doc[pno - 1]
        lines, imgs = page_layout(page)
        opts = option_lines(lines)
        # question spans on this page
        qlist = sorted(
            [q for q in page_qs if anchors[q["id"]][1] is not None],
            key=lambda q: anchors[q["id"]][1],
        )
        # assign each image to a question
        for r in imgs:
            cand = None
            for i, q in enumerate(qlist):
                qy = anchors[q["id"]][1]
                next_y = anchors[qlist[i + 1]["id"]][1] if i + 1 < len(qlist) else 1e9
                # figure belongs to q if it starts within [qy - header_room, next_y)
                if r.y0 >= qy - 620 and r.y0 < next_y:
                    cand = q
                    break
            if cand is None:
                # above the first question -> header of the first question
                cand = qlist[0] if qlist else None
            if cand is None:
                continue
            qy = anchors[cand["id"]][1]
            # classify
            if r.y0 < qy - 8:
                pos, opt = "header", None
            else:
                # inside stem or an option block: is it within an option?
                opt = None
                for letter, oy in opts:
                    if r.y0 >= oy - 6:
                        opt = letter
                if opt:
                    pos = "option"
                else:
                    pos = "trailing"
            qimg[cand["id"]].append((r.y0, r, pos, opt))

    # Third pass: map to filenames using the question's recorded images order
    # The extractor stored images per question in the `images` field with file
    # names; we trust its SET (which files belong to which question), and only
    # re-derive the POSITION from geometry.  When the counts disagree we flag it.
    bank_img = {q["id"]: [im["file"] for im in (q.get("images") or [])] for q in qs}

    report = []
    for q in qs:
        qid = q["id"]
        found = sorted(qimg.get(qid, []), key=lambda z: (z[0], z[1].x0))
        files = bank_img.get(qid, [])
        rec = {
            "id": qid,
            "unit": q.get("unit"),
            "topic": q.get("topic"),
            "number": q.get("number"),
            "pdf_page": q["source"]["pdf_page"],
            "geom_images": [
                {"y": round(f[0], 1), "pos": f[2], "opt": f[3],
                 "x0": round(f[1].x0, 1), "x1": round(f[1].x1, 1)}
                for f in found
            ],
            "bank_files": files,
            "count_match": len(found) == len(files),
        }
        report.append(rec)

    json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # summary
    n_any = sum(1 for r in report if r["geom_images"] or r["bank_files"])
    n_mismatch = sum(1 for r in report if not r["count_match"] and (r["geom_images"] or r["bank_files"]))
    print(f"questions with figures (geom or bank): {n_any}")
    print(f"count mismatches (need manual look): {n_mismatch}")
    pos_counter = defaultdict(int)
    for r in report:
        for g in r["geom_images"]:
            pos_counter[g["pos"]] += 1
    print("geometry position tally:", dict(pos_counter))
    print(f"wrote {OUT}")
    # list mismatches
    print("\n--- mismatches ---")
    for r in report:
        if not r["count_match"] and (r["geom_images"] or r["bank_files"]):
            print(f"  {r['id']} geom={len(r['geom_images'])} bank={len(r['bank_files'])} "
                  f"geom={[g['pos'] for g in r['geom_images']]} files={r['bank_files']}")


if __name__ == "__main__":
    main()
