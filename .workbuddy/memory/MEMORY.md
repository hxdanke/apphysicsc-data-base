# Project memory — AP Physics question bank

## Git workflow (user-confirmed 2026-12-30)

- `.workbuddy/memory/` and `.workbuddy/skills/` are tracked in git (`.gitignore` uses
  `.workbuddy/*` plus `!.workbuddy/memory/` and `!.workbuddy/skills/`). Do not
  ignore the whole `.workbuddy` directory again.
- Standing instruction from the user: **by default, as soon as there is any change —
  the work log included — commit it to the local git repository** (commit only, no
  push unless asked). One commit per finished piece of work, factual message.
- Work log lives in a single file: `.workbuddy/memory/WORKLOG.md` (append-only,
  never split into several documents).

## Layout / conventions

- Bank: `data/banks/ap1/bank.json` (indent=1); imports `data/imports/*.json` (indent=2).
- PDF: `server/latex.py` (Tectonic). `PARAGRAPH_GAP = "12pt"` = gap between paragraphs
  (adjacent-paragraph baseline difference 25.5pt); line spacing inside a paragraph
  stays at the class default (13.5–13.6pt).
- Figures centred through the `\cfig` macro; FRQ secondary labels are bare letters that
  render as `(a)`.
- Paper rules (`server/latex.py`): FRQs get their own page(s) (`\qbpagebreak` before and
  after); MCQ blocks are kept unbreakable (`\samepage` + `\nopagebreak` after blank
  lines) and, on PDF export, `plan_paper()` measures block heights in a probe compile
  and pulls a later fitting MCQ forward into a page gap (`_plan_run`). The plan
  (reordered ids + moves) travels back in the `X-Paper-Adjust` response header;
  `compose.js` syncs the basket order and flags moved cards (`moved up`). FRQs are
  never moved and moves never cross an FRQ.
- Verification before committing: `pytest` and, when LaTeX touched, a full-bank compile.
