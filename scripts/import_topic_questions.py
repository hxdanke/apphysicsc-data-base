#!/usr/bin/env python
"""Merge a reviewed topic's questions into one course's bank.

The PDF is only the raw material: a scoring guide has to be read, its maths
rebuilt and its figures cropped by hand before it is worth keeping.  That
reviewed result lives in a small JSON file under ``data/imports/`` -- one file
per topic -- and this script puts it into the bank:

    python scripts/import_topic_questions.py data/imports/ap1-u1-1.1.json          # dry run
    python scripts/import_topic_questions.py data/imports/ap1-u1-1.1.json --apply

The payload names the course and the topic once, and each question only has to
carry its own content:

    {"course": "ap1", "topic": "1.1", "tag": "Topic Questions",
     "questions": [{"number": 1, "stem": "...", "choices": [...],
                    "answer": "A", "solution": "..."}]}

Ids are derived, never typed: ``AP1-U1-1.1-Q3``.  Re-importing the same file is
therefore an update in place, which is what makes fixing a typo a one-line edit
instead of a hand-edit of the bank.

Nothing is written without ``--apply``, and a question whose id already exists is
only rewritten when its content actually differs -- so a dry run tells the truth
about what the real run would do.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from fix_plain_quantities import fix_text as plain_quantities  # noqa: E402
from server import bank as bank_mod          # noqa: E402
from server import courses as courses_mod    # noqa: E402
from fit_figures import fit_entry as _fit_entry  # noqa: E402

#: Fields a payload question may set on a bank entry.  Anything else is refused
#: rather than written, so a typo in the JSON cannot quietly add a stray key.
ALLOWED_FIELDS = {
    "stem", "choices", "answer", "solution", "difficulty", "tags",
    "images", "stem_table", "choice_layout", "table_headers", "stem_blocks",
    "additional_topics", "qtype", "number", "frq_parts",
    "group_id", "group_title", "group_numbers", "group_members",
    "group_stem", "group_stem_table", "fixed_figure_widths",
}


def load_payload(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_math(field: str, text: str, where: str) -> list:
    """Report an odd number of unescaped ``$`` -- an unclosed maths run.

    KaTeX silently renders the rest of the paragraph as maths, so this is the
    one transcription slip worth catching mechanically.
    """
    if not isinstance(text, str):
        return []
    count, i = 0, 0
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "$":
            count += 1
        i += 1
    return [f"{where}: odd number of '$' in {field}"] if count % 2 else []


def build_entry(payload: dict, question: dict, course, unit: int,
                unit_title: str, topic: str, topic_title: str) -> tuple[dict, list]:
    """Turn one payload question into a bank entry, collecting warnings."""
    warnings: list = []
    number = question.get("number")
    if not isinstance(number, int):
        raise SystemExit(f"question has no integer 'number': {question!r:.80}")

    unknown = set(question) - ALLOWED_FIELDS - {"number", "page"}
    if unknown:
        raise SystemExit(f"Q{number}: unknown field(s) {sorted(unknown)}")

    # A practice-question import shares a topic with its topic questions, so it
    # needs its own id prefix to avoid replacing them.
    infix = "PQ" if (payload.get("tag") or "").strip() == "Practice Questions" else "Q"
    qid = f"{course.id_prefix}-U{unit}-{topic}-{infix}{number}"
    entry = bank_mod.blank_question(qid, unit, topic)
    entry["unit_title"] = unit_title
    entry["topic_title"] = topic_title
    entry["number"] = number
    entry["qtype"] = question.get("qtype") or "mcq"
    entry["needs_review"] = False

    # Figures the payload sizes by hand (a row of option drawings that must
    # print at one scale) are not re-measured.
    locked_figures = question.get("fixed_figure_widths") or ()

    for key, value in question.items():
        if key in ("number", "page", "fixed_figure_widths"):
            continue
        entry[key] = value

    # A quantity that is only a number and a unit ("3.0 m/s") is prose, not
    # maths: the bank is tested for it, so an import has to obey the same rule
    # rather than leave the next `pytest` run red.
    entry["stem"] = plain_quantities(entry.get("stem") or "")
    entry["solution"] = plain_quantities(entry.get("solution") or "")
    for choice in entry.get("choices") or []:
        for cell in ("text", "text2", "text3", "text4"):
            if choice.get(cell):
                choice[cell] = plain_quantities(choice[cell])
    spec = entry.get("stem_table") or {}
    if spec.get("rows"):
        spec["rows"] = [[plain_quantities(str(cell)) if cell else cell for cell in row]
                        for row in spec["rows"]]

    # Every question in an import carries the payload's tag, plus its own.
    entry["tags"] = bank_mod.clean_tags(
        ([payload["tag"]] if payload.get("tag") else []) + list(question.get("tags") or []))

    # Figures must exist, or the paper compiles with a missing-image error that
    # only shows up at export time.
    for image in entry.get("images") or []:
        rel = image.get("rel") or ""
        if not rel:
            warnings.append(f"Q{number}: image without 'rel'")
            continue
        path = os.path.join(courses_mod.DATA_DIR, rel.replace("/", os.sep))
        if not os.path.exists(path):
            warnings.append(f"Q{number}: missing figure {rel}")
    for rel in _referenced_media(entry):
        path = os.path.join(courses_mod.DATA_DIR, rel.replace("/", os.sep))
        if not os.path.exists(path):
            warnings.append(f"Q{number}: stem references missing {rel}")

    # Figure widths follow the same rule as the rest of the bank: labels about
    # the size of the body text, line art near 0.75 pt.  Done here so a new
    # import lands already sized, instead of needing a pass of fit_figures.py.
    _fit_entry(entry, locked=locked_figures)

    for field in ("stem", "answer", "solution"):
        warnings += check_math(field, entry.get(field) or "", f"Q{number}")
    for choice in entry.get("choices") or []:
        for key, value in choice.items():
            if key.startswith("text"):
                warnings += check_math(f"choice {choice.get('label')}.{key}", value, f"Q{number}")

    parts = entry.get("frq_parts") or []
    has_answer = bool(entry.get("answer")) or any(
        str(part.get("answer") or "").strip() for part in parts)
    has_solution = bool((entry.get("solution") or "").strip()) or any(
        str(part.get("solution") or "").strip() for part in parts)
    if not has_answer:
        warnings.append(f"Q{number}: no answer")
    if not has_solution:
        warnings.append(f"Q{number}: no solution")
    return entry, warnings


def _referenced_media(entry: dict) -> list:
    text = entry.get("stem") or ""
    text += " " + (entry.get("group_stem") or "")
    text += " " + " ".join((c.get("text") or "") for c in entry.get("choices") or [])
    for part in entry.get("frq_parts") or []:
        for field in ("pre", "prompt", "answer", "solution"):
            text += " " + str(part.get(field) or "")
    return [m for m in re.findall(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}", text)
            if m and m != "media/placeholder.png"]


def summarise(entry: dict) -> str:
    """A one-line preview for the dry run: the stem with its figure removed."""
    text = re.sub(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}", " ",
                  entry.get("stem") or "")
    return " ".join(text.split())[:64]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("payload", help="JSON file under data/imports/")
    ap.add_argument("--apply", action="store_true", help="write the bank (default: dry run)")
    ap.add_argument("--prune", action="store_true",
                    help="also drop bank questions of this topic that the payload no longer has")
    args = ap.parse_args()

    payload = load_payload(args.payload)
    course_id = payload.get("course") or ""
    if not courses_mod.known(course_id):
        raise SystemExit(f"unknown course '{course_id}'; known: {courses_mod.COURSE_ORDER}")
    course = courses_mod.get(course_id)

    topic = str(payload.get("topic") or "").strip()
    unit, topic_title = bank_mod.resolve_topic(topic, course_id)
    if not unit:
        raise SystemExit(f"topic '{topic}' is not in the {course.title} taxonomy")
    unit_title = next((u["title"] for u in bank_mod.load_taxonomy(course_id)["units"]
                       if u["id"] == unit), "")

    bank = bank_mod.load_bank(course_id)
    index = {q["id"]: i for i, q in enumerate(bank["questions"])}

    entries, warnings = [], []
    for question in payload.get("questions") or []:
        entry, warn = build_entry(payload, question, course, unit, unit_title,
                                  topic, topic_title)
        entries.append(entry)
        warnings += warn

    added, updated, unchanged = [], [], []
    for entry in entries:
        position = index.get(entry["id"])
        if position is None:
            added.append(entry)
        elif bank["questions"][position] == entry:
            unchanged.append(entry)
        else:
            updated.append(entry)

    print(f"{course.title}  unit {unit} {unit_title}  topic {topic} {topic_title}")
    print(f"  {len(entries)} question(s) in {os.path.relpath(args.payload, ROOT)}")
    for entry in entries:
        state = ("add" if entry in added else
                 "update" if entry in updated else "same")
        print(f"    {state:6s} {entry['id']:20s} answer {entry.get('answer') or '-':2s} "
              f"{summarise(entry)}")

    if warnings:
        print("\n  warnings")
        for warn in warnings:
            print("    !", warn)

    if args.prune:
        keep = {e["id"] for e in entries}
        stale = [q["id"] for q in bank["questions"]
                 if str(q.get("topic")) == topic and q["id"] not in keep]
        if stale:
            print("\n  pruning " + ", ".join(stale))

    if not args.apply:
        print(f"\nDry run: would add {len(added)}, update {len(updated)}, "
              f"leave {len(unchanged)} unchanged.  Re-run with --apply to write.")
        return 0

    for entry in added:
        bank["questions"].append(entry)
    for entry in updated:
        bank["questions"][index[entry["id"]]] = entry
    if args.prune:
        keep = {e["id"] for e in entries}
        bank["questions"] = [q for q in bank["questions"]
                             if not (str(q.get("topic")) == topic and q["id"] not in keep)]

    bank_mod.save_bank(bank, course_id)
    print(f"\nWrote {course.path(course.bank)}: +{len(added)} new, "
          f"{len(updated)} updated, {len(unchanged)} unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
