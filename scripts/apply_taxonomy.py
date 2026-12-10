"""Put a course's unit/topic tree in line with the CED it is taught from.

    python scripts/apply_taxonomy.py --course ap1 --file data/imports/ap1-taxonomy-2024.json
    python scripts/apply_taxonomy.py --course ap1 --file data/imports/ap1-taxonomy-2024.json --apply

The taxonomy is only a tree, but questions are filed against it by id, and each
question also carries a *copy* of its unit and topic titles so a listing needs no
lookup.  Renaming a topic therefore has two halves: the tree gains the new name,
and every question filed under it has its cached title refreshed.  That refresh
is the part a hand edit forgets, and it is why a renamed topic keeps showing its
old name on every question.

Ids are never renumbered to match a new CED.  A question is filed under
``unit`` + ``topic``; changing the id of a topic that has questions would move
them into a hole, so this script refuses to *remove* a topic that still has
questions until they are filed elsewhere (``--force`` overrides, and says how
many it is leaving behind).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from server import bank as bank_mod          # noqa: E402
from server import courses as courses_mod    # noqa: E402


def load_new(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    units = data.get("units")
    if not isinstance(units, list) or not units:
        raise SystemExit("the file has no 'units' list")
    seen = set()
    for unit in units:
        if not isinstance(unit.get("id"), int):
            raise SystemExit(f"unit id must be a number: {unit!r}")
        for topic in unit.get("topics") or []:
            tid = str(topic.get("id") or "").strip()
            if not tid or not str(topic.get("title") or "").strip():
                raise SystemExit(f"unit {unit['id']}: a topic needs an id and a title")
            if tid in seen:
                raise SystemExit(f"topic id {tid} appears twice")
            seen.add(tid)
    return data


def flatten(tax: dict) -> dict:
    """``{topic_id: (unit_id, title)}`` for a taxonomy."""
    return {str(t["id"]): (u["id"], t["title"])
            for u in tax.get("units", []) for t in u.get("topics", [])}


def classify(old: dict, new: dict) -> dict:
    """Sort the differences between two trees into the kinds that matter.

    A new CED sometimes keeps a topic and gives it a different number -- Circular
    Motion moved from 2.10 to 2.9 here.  Seen only by id that looks like two
    unrelated events ("2.9 renamed" and "2.10 deleted"), which reads as if the
    old 2.9's topic had turned into Circular Motion.  Matching the *titles* is
    what tells the two apart.
    """
    old_titles = {t: v[1] for t, v in old.items()}
    new_titles = {t: v[1] for t, v in new.items()}
    out = {"added": [], "renamed": [], "renumbered": [], "removed": []}

    for tid, title in new_titles.items():
        if tid in old:
            if old_titles[tid] == title:
                continue
            source = next((o for o in old
                           if o not in new and old_titles[o] == title), None)
            if source:
                # this number now holds a topic that used to live at `source`
                out["renumbered"].append((tid, source, title, old_titles[tid]))
            else:
                out["renamed"].append((tid, old_titles[tid], title))
        else:
            out["added"].append(tid)

    renumbered_from = {source for _, source, _, _ in out["renumbered"]}
    out["removed"] = [t for t in old
                      if t not in new and t not in renumbered_from]
    return out


def questions_by_topic(bank: dict) -> dict:
    counts: dict = {}
    for q in bank.get("questions") or []:
        counts[str(q.get("topic") or "")] = counts.get(str(q.get("topic") or ""), 0) + 1
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--course", required=True)
    ap.add_argument("--file", required=True, help="the new taxonomy, JSON")
    ap.add_argument("--apply", action="store_true", help="write (default: dry run)")
    ap.add_argument("--force", action="store_true",
                    help="remove a topic even when questions are still filed under it")
    args = ap.parse_args()

    if not courses_mod.known(args.course):
        raise SystemExit(f"unknown course '{args.course}'")
    course = courses_mod.get(args.course)

    new = load_new(args.file)
    old = bank_mod.load_taxonomy(args.course)
    old_topics, new_topics = flatten(old), flatten(new)

    diff = classify(old_topics, new_topics)
    added, renamed, renumbered, removed = (
        diff["added"], diff["renamed"], diff["renumbered"], diff["removed"])

    bank = bank_mod.load_bank(args.course)
    counts = questions_by_topic(bank)
    # Two ways a question can be left behind: its topic is gone, or its number
    # now means something else.  Both need the question re-filed first.
    orphans = [(t, counts.get(t, 0)) for t in removed if counts.get(t, 0)]
    displaced = [(t, counts.get(t, 0), old_topics[t][1], new_topics[t][1])
                 for t, source, title, was in renumbered if counts.get(t, 0)]
    retitled = [q for q in bank["questions"]
                if new_topics.get(str(q.get("topic") or ""))
                and (q.get("topic_title") != new_topics[str(q["topic"])][1]
                     or q.get("unit_title") != next(
                         (u["title"] for u in new["units"]
                          if u["id"] == new_topics[str(q["topic"])][0]), q.get("unit_title")))]

    print(f"{course.title}: {len(old_topics)} topics -> {len(new_topics)}")
    for unit in new["units"]:
        print(f"  Unit {unit['id']}: {unit['title']} ({len(unit.get('topics') or [])})")
        for topic in unit.get("topics") or []:
            tid = str(topic["id"])
            mark = " " if tid in old_topics else "+"
            print(f"    {mark} {tid:5s} {topic['title']}")

    if renamed:
        print("\n  renamed (same number, new name)")
        for tid, was, now in renamed:
            print(f"    {tid:5s} {was}\n          -> {now}")
    if renumbered:
        print("\n  renumbered (the same topic, under a new number)")
        for tid, source, title, was in renumbered:
            print(f"    {source:5s} -> {tid:5s} {title}   (number {tid} used to be {was})")
    if removed:
        print("\n  removed")
        for tid in removed:
            unit_id, title = old_topics[tid]
            print(f"    {tid:5s} {title}  (unit {unit_id})")
    if added:
        print("\n  added: " + ", ".join(added))

    if orphans:
        print("\n  questions still filed under a removed topic")
        for tid, n in orphans:
            print(f"    {tid:5s} {n} question(s)")
    if displaced:
        print("\n  questions whose topic number now means something else")
        for tid, n, was, now in displaced:
            print(f"    {tid:5s} {n} question(s): was '{was}', now '{now}'")
    if (orphans or displaced) and not args.force:
        print("\nRefusing to leave questions filed against a topic that no longer "
              "holds what they are about.  Re-file them first, or pass --force.")
        return 1

    print(f"\n  {len(retitled)} question(s) would have their cached titles refreshed")

    if not args.apply:
        print("\nDry run.  Re-run with --apply to write.")
        return 0

    path = course.path(course.taxonomy)
    if os.path.exists(path):
        shutil.copyfile(path, path + ".bak")
    bank_mod.save_taxonomy(new, args.course)

    index = {u["id"]: u["title"] for u in new["units"]}
    for q in bank["questions"]:
        entry = new_topics.get(str(q.get("topic") or ""))
        if not entry:
            continue
        unit_id, title = entry
        q["unit"] = unit_id
        q["unit_title"] = index.get(unit_id, q.get("unit_title", ""))
        q["topic_title"] = title
    bank_mod.save_bank(bank, args.course)

    print(f"\nWrote {os.path.relpath(path, ROOT)} (+{len(added)} new, "
          f"{len(renamed)} renamed, {len(removed)} removed) and refreshed "
          f"{len(retitled)} question(s).  A .bak of the old tree is beside it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
