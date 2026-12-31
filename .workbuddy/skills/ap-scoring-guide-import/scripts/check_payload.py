#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check import payloads before they are written to a bank.

Catches everything that would otherwise only surface at export time:

* a figure that does not exist, or a figure whose crop still has ink touching
  an edge (i.e. it was cut off);
* an unclosed maths run -- KaTeX silently swallows the rest of the paragraph;
* an unknown field, which the importer rejects outright;
* a question with no answer or no solution;
* checkbox options separated by runs of spaces instead of a tab character
  (TeX and HTML collapse the spaces and the choices run together).

Usage::

    python check_payload.py data/imports/ap1-u4-4.1.json
    python check_payload.py data/imports/ap1-u4-4.*.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import edge_ink, edge_is_clean, find_repo  # noqa: E402

#: Mirrors ALLOWED_FIELDS in scripts/import_topic_questions.py.
ALLOWED_FIELDS = {
    "stem", "choices", "answer", "solution", "difficulty", "tags",
    "images", "stem_table", "choice_layout", "table_headers", "stem_blocks",
    "additional_topics", "qtype", "number", "page", "frq_parts",
    "group_id", "group_title", "group_numbers", "group_members",
    "group_stem", "group_stem_table", "fixed_figure_widths",
}

INCLUDEGRAPHICS = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}")

#: A blank written as escaped underscores (`\_\_\_\_\_`) and runs of spaces.
#: Options on one line must be separated by tab characters, never by spaces.
BLANK_GROUP = re.compile(r"(?:\\_){3,}")
SPACE_RUN = re.compile(r" {2,}")


def space_separated_options(text: str) -> list[str]:
    """Lines holding two or more blanks separated by runs of spaces."""
    found = []
    for line in (text or "").split("\n"):
        if len(BLANK_GROUP.findall(line)) >= 2 and SPACE_RUN.search(line):
            found.append(line)
    return found


def odd_dollar_count(text: str) -> bool:
    """True when an unescaped ``$`` is left unpaired."""
    count, i = 0, 0
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "$":
            count += 1
        i += 1
    return count % 2 == 1


def referenced_media(question: dict) -> list[str]:
    """Every ``media/...`` path a question points at, from either source."""
    found = []
    for image in question.get("images") or []:
        rel = image.get("rel")
        if rel:
            found.append(rel)
    text = question.get("stem") or ""
    text += " " + " ".join((c.get("text") or "") for c in question.get("choices") or [])
    for part in question.get("frq_parts") or []:
        for field in ("pre", "prompt", "answer", "solution"):
            text += " " + str(part.get(field) or "")
    found += [m for m in INCLUDEGRAPHICS.findall(text) if m.startswith("media/")]
    return sorted(set(found))


def check_payload(repo: Path, path: Path) -> list[str]:
    problems: list[str] = []
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)

    for key in ("course", "topic", "questions"):
        if not payload.get(key):
            problems.append("payload has no '%s'" % key)
    if not payload.get("tag"):
        problems.append("payload has no 'tag' (every import needs one)")

    questions = payload.get("questions") or []
    seen_numbers = set()
    media_checked: dict[str, bool] = {}

    for question in questions:
        number = question.get("number")
        label = "Q%s" % number
        if not isinstance(number, int):
            problems.append("%s: 'number' must be an integer" % label)
            continue
        if number in seen_numbers:
            problems.append("%s: duplicate question number" % label)
        seen_numbers.add(number)

        unknown = set(question) - ALLOWED_FIELDS
        if unknown:
            problems.append("%s: unknown field(s) %s" % (label, sorted(unknown)))

        parts = question.get("frq_parts") or []
        has_answer = bool(question.get("answer")) or any(
            str(part.get("answer") or "").strip() for part in parts)
        has_solution = bool(question.get("solution")) or any(
            str(part.get("solution") or "").strip() for part in parts)
        if not has_answer:
            problems.append("%s: no answer" % label)
        if not has_solution:
            problems.append("%s: no solution" % label)

        for field in ("stem", "solution", "group_stem"):
            value = question.get(field) or ""
            if odd_dollar_count(value):
                problems.append("%s: unclosed maths run in '%s'" % (label, field))
        for field in ("stem", "group_stem"):
            for line in space_separated_options(question.get(field) or ""):
                problems.append("%s: options separated by spaces in '%s' "
                                "(use a tab character): %r"
                                % (label, field, line[:60]))
        for part in parts:
            for field in ("pre", "prompt", "answer", "solution"):
                value = part.get(field) or ""
                if odd_dollar_count(value):
                    problems.append("%s: unclosed maths run in 'frq_parts.%s'" % (label, field))
            for field in ("pre", "prompt"):
                for line in space_separated_options(part.get(field) or ""):
                    problems.append("%s: options separated by spaces in "
                                    "'frq_parts.%s' (use a tab character): %r"
                                    % (label, field, line[:60]))
        for choice in question.get("choices") or []:
            for key, value in choice.items():
                if key.startswith("text") and odd_dollar_count(value or ""):
                    problems.append("%s: unclosed maths run in choice %s.%s"
                                    % (label, choice.get("label"), key))

        for rel in referenced_media(question):
            target = repo / "data" / rel.replace("/", os.sep)
            if not target.exists():
                problems.append("%s: missing figure %s" % (label, rel))
                continue
            if rel not in media_checked:
                from PIL import Image
                with Image.open(target) as image:
                    media_checked[rel] = edge_is_clean(edge_ink(image.convert("RGB")))
            if not media_checked[rel]:
                problems.append("%s: figure %s has ink touching an edge "
                                "(crop cut it off)" % (label, rel))

    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("payloads", nargs="+")
    ap.add_argument("--repo", default=None)
    args = ap.parse_args()

    repo = find_repo(args.repo)
    paths: list[Path] = []
    for pattern in args.payloads:
        matches = glob.glob(pattern)
        paths += [Path(m) for m in matches] if matches else [Path(pattern)]
    if not paths:
        raise SystemExit("no payload files matched")

    total_problems = 0
    for path in paths:
        if not path.exists():
            print("%s: NOT FOUND" % path)
            total_problems += 1
            continue
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
        questions = payload.get("questions") or []
        media = set()
        for question in questions:
            media.update(referenced_media(question))
        problems = check_payload(repo, path)
        status = "ok" if not problems else "%d problem(s)" % len(problems)
        print("%-34s %2d question(s)  %2d figure(s)  %s"
              % (path.name, len(questions), len(media), status))
        for problem in problems:
            print("    " + problem)
        total_problems += len(problems)

    if total_problems:
        print("\n%d problem(s) found -- fix before importing" % total_problems)
        return 1
    print("\nall payloads clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
