"""Fix figure placement + tabular choices for topic 1.1 (the user's cited example).

Root cause identified in server/extract.py:reassign_figures: a figure that is
typeset ABOVE the question referring to it was glued onto the PREVIOUS question's
last choice, so Q3's figure ended up in Q2, etc. Some figures (Q4, Q9) were never
extracted at all.

This script:
  * extracts the two missing figures (Q4, Q9) from the source PDF,
  * moves/repositions every figure token into the correct question's stem,
    above (header) or below (trailing) the text per the real PDF layout,
  * rewrites the parallel `images` field to match,
  * converts 1.1-Q2's Magnitude/Direction choices into a LaTeX `tabular`.
"""
import json, re, os, fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK = os.path.join(ROOT, "data", "bank.json")
MEDIA = os.path.join(ROOT, "data", "media")
PDF = r"D:\OneDrive\WHBC\AP\APPCM\Exercises\2026-2027\Exercise Book 2026-2027\AP Physics C Mechanics Exercise Book 3 Topic Questions 2026-2027.pdf"

TOKEN_RE = re.compile(r"\\includegraphics\[[^\]]*\]{([^}]*)}")

def strip_token(s):
    return TOKEN_RE.sub("", s).replace("\n\n", "\n").strip()

def make_token(rel, width):
    return f"\\includegraphics[width={width}\\linewidth]{{{rel}}}"

def extract_fig(pno, bbox, outname):
    doc = fitz.open(PDF)
    page = doc[pno]
    rect = fitz.Rect(*bbox)
    pix = page.get_pixmap(clip=rect, matrix=fitz.Matrix(2, 2))
    out = os.path.join(MEDIA, outname)
    pix.save(out)
    doc.close()
    return out

def main():
    b = json.load(open(BANK, encoding="utf-8"))
    qs = {q["id"]: q for q in b["questions"]}
    by_topic = [q for q in b["questions"] if q.get("topic") == "1.1"]

    # ---- 1. extract the two missing figures -------------------------------
    # Q4: four vectors A,B,C,D diagram -> physical page 8 (index 7)
    extract_fig(7, (177, 62, 418, 176), "u1_11_q4_1.png")
    # Q9: coordinate system (house/school) -> physical page 9 (index 8)
    extract_fig(8, (214, 62, 381, 177), "u1_11_q9_1.png")
    print("extracted u1_11_q4_1.png and u1_11_q9_1.png")

    # ---- 2. remove every stray figure token from choices/stems ------------
    for q in by_topic:
        for fld in ("stem", "solution"):
            if fld in q and TOKEN_RE.search(q[fld] or ""):
                q[fld] = strip_token(q[fld])
        for c in (q.get("choices") or []):
            if TOKEN_RE.search(c.get("text") or ""):
                c["text"] = strip_token(c["text"])

    # ---- 3. reassign figures to the correct question ----------------------
    Q = lambda n: qs[f"EB3-U1-1.1-Q{n}"]

    # Q2 originally held Q3's figure (u1_11_q2_1.png) -> move to Q3, above stem
    q3 = Q(3)
    rel3 = "media/u1_11_q2_1.png"
    q3["stem"] = make_token(rel3, 0.35) + "\n\n" + q3["stem"]
    q3["images"] = [{"file": "u1_11_q2_1.png", "rel": rel3, "width": 0.35}]
    Q(2)["images"] = []

    # Q4: figure extracted above -> below stem (stem ends with "as shown in the figure")
    q4 = Q(4)
    rel4 = "media/u1_11_q4_1.png"
    q4["stem"] = q4["stem"].rstrip() + "\n\n" + make_token(rel4, 0.45)
    q4["images"] = [{"file": "u1_11_q4_1.png", "rel": rel4, "width": 0.45}]

    # Q6: figure was in Q6 choice D (its own, trailing) -> move below stem
    q6 = Q(6)
    rel6 = "media/u1_11_q6_2.png"
    q6["stem"] = q6["stem"].rstrip() + "\n\n" + make_token(rel6, 0.34)
    q6["images"] = [{"file": "u1_11_q6_2.png", "rel": rel6, "width": 0.34}]

    # Q7: 4 choice diagrams stay inline in choices (correct already) - keep images list
    # (images already lists u1_11_q7_5..8)

    # Q9: extracted figure -> above stem (header)
    q9 = Q(9)
    rel9 = "media/u1_11_q9_1.png"
    q9["stem"] = make_token(rel9, 0.35) + "\n\n" + q9["stem"]
    q9["images"] = [{"file": "u1_11_q9_1.png", "rel": rel9, "width": 0.35}]

    # ---- 4. convert Q2 choices into a Magnitude/Direction table -----------
    q2 = Q(2)
    headers = ["Magnitude", "Direction"]
    new_choices = []
    for c in q2["choices"]:
        t = c["text"]
        # split on "Direction:" (case-insensitive)
        m = re.split(r"Direction\s*:", t, maxsplit=1, flags=re.I)
        mag = m[0]
        direction = m[1] if len(m) > 1 else ""
        mag = re.sub(r"^Magnitude\s*:\s*", "", mag, flags=re.I).strip().rstrip(".").strip()
        direction = direction.strip()
        direction = direction.replace("courterclockwise", "counterclockwise")
        new_choices.append({"label": c["label"], "text": mag, "text2": direction})
    q2["choices"] = new_choices
    q2["choice_layout"] = "table"
    q2["table_headers"] = headers

    json.dump(b, open(BANK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", BANK)

    # ---- report -----------------------------------------------------------
    for n in range(1, 10):
        q = Q(n)
        toks = []
        for fld in ("stem", "solution"):
            toks += [("stem", x) for x in TOKEN_RE.findall(q.get(fld) or "")]
        for c in q.get("choices") or []:
            toks += [("choice " + c["label"], x) for x in TOKEN_RE.findall(c.get("text") or "")]
        print(f"Q{n}: images={[i['file'] for i in q.get('images') or []]} tokens={toks} layout={q.get('choice_layout','')}")

if __name__ == "__main__":
    main()
