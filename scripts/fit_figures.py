# -*- coding: utf-8 -*-
"""Choose a printed width for every figure so it sits right on the page.

The baseline is the figure's own size in the book it came from: the pages were
rasterised at 300 dpi and the exported document's text measure is 6.83 in, so
``width = px / 300 / 6.83`` reproduces the original.  That baseline is already
close to right, because the book's body text is 10.8 pt and ours is 11 pt.

Two rules refine it:

* A figure containing text is measured: its cap height says how big that text
  would print, and the width is scaled so the text lands on the body size.  A
  reading inside +-15% is treated as already right, since the measurement
  itself is only good to about that.
* A figure with no text is line art, where the eye judges weight rather than
  size: the main strokes should land near 0.75 pt, and only a clear departure
  from that is corrected.

Usage::

    python scripts/fit_figures.py                 # report only
    python scripts/fit_figures.py --apply         # rewrite the banks
    python scripts/fit_figures.py --course ap1 --apply

Widths are written into the LaTeX, into the ``images`` metadata, and into the
matching ``data/imports/*.json`` payload so a re-import cannot undo them.
"""
import argparse
import glob
import json
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

MEDIA = os.path.join(ROOT, "data", "media")

SOURCE_DPI = 300
LINE_WIDTH_IN = 210 / 25.4 - 1.44          # A4 less the 0.72 in margins
LINE_WIDTH_PT = LINE_WIDTH_IN * 72
BODY_PT = 11.0
CAP_RATIO = 0.662                          # Times New Roman cap height / size
# "about the same" is a wide band on purpose: the measurement is good to
# roughly +-10%, and a figure set at 12.7 pt next to 11 pt body text reads as
# matching, so nudging it would only be chasing noise.
TEXT_OK = (8.5, 15.5)
TARGET_STROKE_PT = 0.75
STROKE_OK = (0.50, 1.40)

IMG_RE = re.compile(r"\\includegraphics\s*(?:\[([^\]]*)\])?\s*\{([^{}]*)\}")
WIDTH_RE = re.compile(r"width\s*=\s*([0-9]*\.?[0-9]+)\s*\\(?:line|text)width")


# --------------------------------------------------------------------------- ink
def _runs(px, w, h, vertical=False):
    """Yield (line, start, end) spans of ink for every row (or column)."""
    outer, inner = (w, h) if vertical else (h, w)

    def ink(line, i):
        return (px[line, i] if vertical else px[i, line]) < 200

    for line in range(outer):
        i = 0
        while i < inner:
            if ink(line, i):
                s = i
                while i < inner and ink(line, i):
                    i += 1
                yield line, s, i - 1
            else:
                i += 1


def _components(px, w, h):
    """Connected components of ink, as (x0, y0, x1, y1, area).

    Runs are labelled per row and linked to the row above, which keeps the cost
    proportional to the number of runs rather than the number of pixels.
    """
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    boxes, area = {}, {}
    nxt = 0
    prev = []
    for y in range(h):
        cur = []
        x = 0
        while x < w:
            if px[x, y] < 200:
                s = x
                while x < w and px[x, y] < 200:
                    x += 1
                x0, x1 = s, x - 1
                hit = None
                for (p0, p1, pl) in prev:
                    if p1 >= x0 - 1 and p0 <= x1 + 1:
                        if hit is None:
                            hit = find(pl)
                        else:
                            union(hit, pl)
                if hit is None:
                    hit = nxt
                    parent[nxt] = nxt
                    boxes[nxt] = [x0, y, x1, y]
                    area[nxt] = 0
                    nxt += 1
                else:
                    hit = find(hit)
                    b = boxes[hit]
                    b[0] = min(b[0], x0)
                    b[1] = min(b[1], y)
                    b[2] = max(b[2], x1)
                    b[3] = max(b[3], y)
                area[hit] += x1 - x0 + 1
                cur.append((x0, x1, hit))
            else:
                x += 1
        prev = cur
    return [(boxes[i][0], boxes[i][1], boxes[i][2], boxes[i][3], area[i])
            for i in parent if find(i) == i]


def _stroke_px(px, w, h):
    """Modal ink-run length: how thick the drawn lines are, in pixels."""
    def mode(vertical):
        hist = {}
        for _line, s, e in _runs(px, w, h, vertical):
            n = e - s + 1
            if 1 <= n <= 14:
                hist[n] = hist.get(n, 0) + 1
        return max(hist.items(), key=lambda kv: (kv[1], -kv[0]))[0] if hist else None

    a, b = mode(False), mode(True)
    return (a + b) / 2.0 if a and b else (a or b)


def _cap_px(comps, w, h):
    """Cap height of the text in the picture, or None when there is none.

    Glyphs are small, upright blobs that do not fill their box.  A height is
    only reported when at least three blobs agree on it, so a stray dot or a
    finger cannot pass for type.

    Two readings are compared.  The commonest height is the body of the text:
    x-height in a line of words, digit height in a column of numbers.  The tall
    end of the range catches capitals and ascenders, but it also catches axis
    arrowheads and parentheses, so it is only believed when it stands clearly
    above the common height -- which is exactly the case of a line that mixes
    lowercase with capitals.
    """
    heights = []
    for x0, y0, x1, y1, a in comps:
        cw, ch = x1 - x0 + 1, y1 - y0 + 1
        if ch < 5 or ch > 70 or cw > 70:
            continue
        if not (0.30 <= ch / float(cw) <= 3.4):
            continue
        if a / float(cw * ch) > 0.62:
            continue
        heights.append(ch)
    if len(heights) < 3:
        return None
    heights.sort()
    common, best = heights[0], 0
    for h in heights:
        n = sum(1 for x in heights if h * 0.92 <= x <= h * 1.08)
        if n > best:
            common, best = h, n
    tall = heights[int(0.9 * (len(heights) - 1))]
    return tall if tall > common * 1.25 else common


def measure(path):
    im = Image.open(path).convert("L")
    w, h = im.size
    px = im.load()
    comps = _components(px, w, h)
    cap = _cap_px(comps, w, h)
    return {
        "width_px": w,
        "height_px": h,
        "cap_px": cap,
        "stroke_px": _stroke_px(px, w, h),
    }


def decide(m, current):
    """(new_width, note) for one figure, given the width it prints at now.

    The answer depends only on the picture and on the size it came from, never
    on `current`, so running the tool twice cannot walk the width anywhere.
    """
    src = min(1.0, (m["width_px"] / float(SOURCE_DPI)) / LINE_WIDTH_IN)
    if m["cap_px"]:
        size_pt = (src * LINE_WIDTH_PT * m["cap_px"] / m["width_px"]) / CAP_RATIO
        if 7.0 <= size_pt <= 26.0:                 # a believable reading
            if TEXT_OK[0] <= size_pt <= TEXT_OK[1]:
                return round(src, 2), "text %.1f pt, already right" % size_pt
            k = min(1.8, max(0.6, BODY_PT / size_pt))
            return round(src * k, 2), "text %.1f pt -> %.0f%%" % (size_pt, k * 100)
        note = "text unreadable (%.1f pt)" % size_pt
    else:
        note = "no text"
    if not m["stroke_px"]:
        return round(src, 2), note + ", source size"
    stroke_pt = src * LINE_WIDTH_PT * m["stroke_px"] / m["width_px"]
    if STROKE_OK[0] <= stroke_pt <= STROKE_OK[1]:
        return round(src, 2), note + ", stroke %.2f pt, already right" % stroke_pt
    k = min(1.6, max(0.7, TARGET_STROKE_PT / stroke_pt))
    return round(src * k, 2), note + ", stroke %.2f pt -> %.0f%%" % (stroke_pt, k * 100)


# --------------------------------------------------------------------------- doc
def iter_bank_paths(course=None):
    pairs = []
    if course in (None, "apc-mech"):
        pairs.append(("apc-mech", os.path.join(ROOT, "data", "bank.json")))
    if course:
        pairs.append((course, os.path.join(ROOT, "data", "banks", course, "bank.json")))
    else:
        for p in sorted(glob.glob(os.path.join(ROOT, "data", "banks", "*", "bank.json"))):
            pairs.append((os.path.basename(os.path.dirname(p)), p))
    return [(c, p) for c, p in pairs if os.path.exists(p)]


def question_blobs(q):
    yield "stem", q.get("stem") or ""
    yield "solution", q.get("solution") or ""
    for c in q.get("choices") or []:
        for k in ("text", "text2", "text3", "text4"):
            if k in c:
                yield "choice", c.get(k) or ""


def rewrite(text, plan):
    """Replace the width of every figure named in `plan`, leaving others alone."""
    n = 0

    def sub(m):
        nonlocal n
        opt, rel = m.group(1) or "", m.group(2)
        name = os.path.basename(rel)
        if name not in plan:
            return m.group(0)
        wm = WIDTH_RE.search(opt)
        if not wm:
            return m.group(0)
        n += 1
        opt2 = opt[:wm.start(1)] + ("%.2f" % plan[name]) + opt[wm.end(1):]
        return "\\includegraphics[%s]{%s}" % (opt2, rel)

    return IMG_RE.sub(sub, text), n


def fit_entry(entry, media_root=None, locked=()):
    """Set every figure width in one bank entry to what `decide` asks for.

    Called by the importer, so a newly imported question comes out with its
    figures sized by the same rule as everything already in the banks.

    ``locked`` names figures whose width the payload fixes by hand.  A set of
    option figures -- five rods that have to print at one size, say -- cannot be
    sized one by one: the stroke rule would shrink the bolder drawings and break
    the alignment, so those widths are taken as given.
    """
    root = media_root or MEDIA
    plan = {}
    locked = {os.path.basename(name) for name in locked}

    def scan(text):
        for m in IMG_RE.finditer(text or ""):
            wm = WIDTH_RE.search(m.group(1) or "")
            if not wm:
                continue
            name = os.path.basename(m.group(2))
            if name in plan or name in locked:
                continue
            full = os.path.join(root, name)
            if not os.path.exists(full):
                continue
            new, _note = decide(measure(full), float(wm.group(1)))
            plan[name] = max(0.05, min(1.0, round(new, 2)))

    scan(entry.get("stem"))
    scan(entry.get("solution"))
    for c in entry.get("choices") or []:
        for k in ("text", "text2", "text3", "text4"):
            scan(c.get(k))
    if not plan:
        return entry

    for key in ("stem", "solution"):
        if entry.get(key):
            entry[key], _ = rewrite(entry[key], plan)
    for c in entry.get("choices") or []:
        for k in ("text", "text2", "text3", "text4"):
            if c.get(k):
                c[k], _ = rewrite(c[k], plan)
    for rec in entry.get("images") or []:
        name = os.path.basename(rec.get("file") or rec.get("rel") or "")
        if name in plan and name not in locked:
            rec["width"] = plan[name]
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    cache, plan = {}, {}
    refs = changed = 0

    for course, path in iter_bank_paths(args.course):
        bank = json.load(open(path, encoding="utf-8"))
        rows = []
        for q in bank["questions"]:
            for _field, text in question_blobs(q):
                for m in IMG_RE.finditer(text):
                    wm = WIDTH_RE.search(m.group(1) or "")
                    if not wm:
                        continue
                    old = float(wm.group(1))
                    name = os.path.basename(m.group(2))
                    if name not in cache:
                        full = os.path.join(MEDIA, name)
                        cache[name] = measure(full) if os.path.exists(full) else None
                    mm = cache[name]
                    if not mm:
                        continue
                    refs += 1
                    new, note = decide(mm, old)
                    new = max(0.05, min(1.0, new))
                    rows.append((q["id"], name, old, new, note))
                    if abs(new - old) >= 0.02:
                        changed += 1
                        plan[name] = new
        if args.verbose:
            print("== %s (%d references)" % (course, len(rows)))
            for qid, name, old, new, note in rows:
                print("  %-18s %-26s %4.2f %s %4.2f   %s"
                      % (qid, name, old, "->" if abs(new - old) >= 0.02 else "  ", new, note))

    print("%d figure reference(s); %d differ by 0.02 or more" % (refs, changed))
    print("%d distinct figure(s) to rewrite" % len(plan))
    if not args.apply:
        print("\nDry run.  Re-run with --apply to write.")
        return 0
    if not plan:
        print("nothing to write")
        return 0

    from server import bank as bank_mod
    for course, path in iter_bank_paths(args.course):
        bank = json.load(open(path, encoding="utf-8"))
        n = 0
        for q in bank["questions"]:
            for key in ("stem", "solution"):
                if q.get(key):
                    q[key], k = rewrite(q[key], plan)
                    n += k
            for c in q.get("choices") or []:
                for k2 in ("text", "text2", "text3", "text4"):
                    if c.get(k2):
                        c[k2], k = rewrite(c[k2], plan)
                        n += k
            for rec in q.get("images") or []:
                name = os.path.basename(rec.get("file") or rec.get("rel") or "")
                if name in plan:
                    rec["width"] = plan[name]
        bank_mod.save_bank(bank, course)
        print("%s: rewrote %d reference(s)" % (course, n))

    for payload in sorted(glob.glob(os.path.join(ROOT, "data", "imports", "*.json"))):
        doc = json.load(open(payload, encoding="utf-8"))
        if not isinstance(doc, dict) or "questions" not in doc:
            continue
        n = 0
        for q in doc["questions"]:
            for key in ("stem", "solution"):
                if q.get(key):
                    q[key], k = rewrite(q[key], plan)
                    n += k
            for c in q.get("choices") or []:
                for k2 in ("text", "text2", "text3", "text4"):
                    if c.get(k2):
                        c[k2], k = rewrite(c[k2], plan)
                        n += k
            for rec in q.get("images") or []:
                name = os.path.basename(rec.get("file") or rec.get("rel") or "")
                if name in plan:
                    rec["width"] = plan[name]
        if n:
            with open(payload, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            print("%s: %d reference(s)" % (os.path.basename(payload), n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
