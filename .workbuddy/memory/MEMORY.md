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
- PDF: `server/latex.py` (Tectonic). Page geometry: A4 with top/bottom margins 2.5 cm
  and left/right margins 2.0 cm (text width 17.0 cm, text height ~702.8 pt).
  `PARAGRAPH_GAP = "6pt"` = gap between paragraphs (adjacent-paragraph baseline
  difference 19.5 pt); line spacing inside a paragraph stays at the class default
  (13.5–13.6 pt).
- Figures centred through the `\cfig` macro; FRQ secondary labels are bare letters that
  render as `(a)`. A literal tab character in prompt text becomes `\hspace{2em}` in
  the PDF (`TAB_SPACE`) and `<span class="qtab">` (2em) in the HTML preview; used to
  separate checkbox choices in FRQ prompts.
- MCQ options (`_choices_latex`, `ITEMS_CHOICE_GRID`, `_choices_table_latex`): option
  tables are flush left with the question text (never centred). Short one-line options
  use a fixed grid: labels at 1/5/9/13 cm from the page text margin, content 1 cm later
  (columns 1 cm label + 3 cm content, 4 cm pitch; last content column 2.9 cm to fit
  the 16 cm item measure); 5 options split 3 + 2 over two rows.
  Long options are one per line with the label at the stem text edge and content 1 cm
  after the option start. Pure figure options: 4 per row (1/2/5/6/9/10/13/14 cm) when
  each figure fits the 2.9 cm content column; else 2 per row when each fits 6.9 cm —
  labels/contents at 1/2 cm and 9/10 cm, rows A/B, C/D, then E alone; else one per
  line. Figures keep their physical size via `\qboptline` (`\textwidth - 2cm`), not
  the table cell's `\linewidth`. Figure grids are skipped by `center_loose_figures`.
- Paper rules (`server/latex.py`): FRQs get their own page(s) (`\qbpagebreak` before and
  after, `\pagegoal` empty-page guard); MCQ blocks are kept unbreakable (`\samepage` +
  `\nopagebreak` after blank lines) and, on PDF export, `plan_paper()` measures block
  heights in a probe compile and pulls a later fitting MCQ forward into a page gap
  (`_plan_run`). Packing keeps `PAGE_SAFETY` free at the foot of every page so the
  bottom margin stays intact. A leading figure is tied to its item with
  `\nopagebreak[4]`, never by wrapping the enumerate in `\samepage` (that chained all
  following blocks onto one overflowing page and left page 1 blank). The plan
  (reordered ids + moves) travels back in the `X-Paper-Adjust` response header;
  `compose.js` syncs the basket order and flags moved cards (`moved up`). FRQs are
  never moved and moves never cross an FRQ.
- Verification before committing: `pytest` and, when LaTeX touched, a full-bank compile.
