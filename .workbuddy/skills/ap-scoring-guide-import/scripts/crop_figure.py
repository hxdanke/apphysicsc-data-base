#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Cut a figure out of a 300 dpi page render and store it in ``data/media``.

The rules encoded here are the ones that were learned the hard way; see
``references/figure-cropping.md`` for the reasoning behind each.

* The crop box is given in **PDF points** and must be **generous** -- it is
  only a region of interest.  The figure's real extent is then found from the
  ink, and a fixed margin is added around it.
* Any green tint (the highlight the scoring guide puts on the correct option)
  is painted white.  This catches the pale fill *and* the dark green border.
* After cropping, the four edges are measured for ink.  A figure whose ink
  touches an edge has almost certainly been cut off; the script says so.

Usage, single figure::

    python crop_figure.py --topic 4.1 --page 1 --box 150,85,480,278 \\
        --name ap1_u4_41_q1

Usage, batch (a JSON list of the same arguments)::

    python crop_figure.py --spec figures.json

``figures.json``::

    [{"topic": "4.1", "page": 1, "box": [150, 85, 480, 278],
      "name": "ap1_u4_41_q1", "degreen": false}]

Pass ``--wide`` to also write a much larger, untrimmed crop next to it, for the
side-by-side review that catches content a tight box silently dropped.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (PT, SOURCE_DPI, WORK_DIR, edge_ink, edge_is_clean,  # noqa: E402
                     find_repo, ink_bbox, media_paths, page_image)


def degreen(image):
    """Paint every green-tinted pixel white.

    ``g > r + 8 and g > b + 8`` matches the pale highlight fill (230,255,230)
    and the dark green border (58,145,63) alike, while leaving black line art
    and grey grid lines untouched.
    """
    px = image.load()
    for y in range(image.size[1]):
        for x in range(image.size[0]):
            r, g, b = px[x, y]
            if g > r + 8 and g > b + 8:
                px[x, y] = (255, 255, 255)
    return image


def crop_one(repo, topic, page, box, name, degreen_flag=False, margin=16,
             threshold=200, wide=False):
    image = page_image(repo, topic, page)
    x0, y0, x1, y1 = [int(round(v * PT)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(image.size[0], x1), min(image.size[1], y1)
    region = image.crop((x0, y0, x1, y1))

    if wide:
        pad = 22
        wide_region = image.crop((max(0, x0 - int(pad * PT)), max(0, y0 - int(pad * PT)),
                                  min(image.size[0], x1 + int(pad * PT)),
                                  min(image.size[1], y1 + int(pad * PT))))
        out = repo / WORK_DIR / "wide"
        out.mkdir(parents=True, exist_ok=True)
        wide_region.save(out / (name + ".png"))

    if degreen_flag:
        region = degreen(region)

    bb = ink_bbox(region, threshold)
    if bb:
        region = region.crop((max(0, bb[0] - margin), max(0, bb[1] - margin),
                              min(region.size[0], bb[2] + margin),
                              min(region.size[1], bb[3] + margin)))

    final, source, sidecar = media_paths(repo, name)
    source.parent.mkdir(parents=True, exist_ok=True)
    region.save(final)
    region.save(source)
    with open(sidecar, "w", encoding="utf-8") as fh:
        json.dump({"crop": [0, 0, region.size[0], region.size[1]]}, fh)

    edges = edge_ink(region, threshold)
    return region.size, edges, edge_is_clean(edges)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic")
    ap.add_argument("--page", type=int)
    ap.add_argument("--box", help="x0,y0,x1,y1 in PDF points")
    ap.add_argument("--name", help="file name without extension")
    ap.add_argument("--degreen", action="store_true",
                    help="remove the green correct-answer highlight")
    ap.add_argument("--margin", type=int, default=16,
                    help="white margin kept around the ink (default 16 px)")
    ap.add_argument("--spec", help="JSON list of figures to crop")
    ap.add_argument("--wide", action="store_true",
                    help="also write an untrimmed wider crop for review")
    ap.add_argument("--repo", default=None)
    args = ap.parse_args()

    repo = find_repo(args.repo)

    if args.spec:
        with open(args.spec, encoding="utf-8") as fh:
            jobs = json.load(fh)
    else:
        if not (args.topic and args.page and args.box and args.name):
            ap.error("give --topic/--page/--box/--name, or --spec")
        jobs = [{"topic": args.topic, "page": args.page,
                 "box": [float(v) for v in args.box.split(",")],
                 "name": args.name, "degreen": args.degreen}]

    failed = []
    for job in jobs:
        size, edges, clean = crop_one(
            repo, job["topic"], int(job["page"]), job["box"], job["name"],
            degreen_flag=bool(job.get("degreen")),
            margin=int(job.get("margin", args.margin)),
            wide=args.wide)
        print("%-24s %-12s T%-5d B%-5d L%-5d R%-5d %s"
              % (job["name"], "%dx%d" % size, edges["top"], edges["bottom"],
                 edges["left"], edges["right"], "ok" if clean else "EDGE!"))
        if not clean:
            failed.append(job["name"])

    if failed:
        print("\n%d figure(s) have ink touching an edge -- widen their boxes:"
              % len(failed))
        for name in failed:
            print("  " + name)
        return 1
    print("\nall %d figure(s) have clean margins" % len(jobs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
