---
name: ap-scoring-guide-import
description: Imports AP Physics scoring-guide PDFs into this repository's question bank. This skill should be used when the user supplies one or more SG_TQ*.pdf files (or asks to import a topic such as 4.1-4.4) and wants the questions, answers, solutions and figures added to a course bank. It covers reading the PDF, rebuilding the maths as LaTeX, cropping figures without losing labels, building the import payload, and verifying the result.
agent_created: true
---

# AP scoring-guide import

Turn a scoring-guide PDF into reviewed, imported questions: text and maths
rebuilt as LaTeX, figures cropped whole, everything verified by a real PDF
compile before it reaches the bank.

## When to use

Use this skill when the user points at one or more `SG_TQ*.pdf` files under a
`Topic Questions` folder, or asks to import a topic range into a course bank.
It assumes the repository layout of this project (`data/imports/`,
`data/media/`, `data/banks/<course>/bank.json`, and
`scripts/import_topic_questions.py`).

Do not use it for a single question typed by hand, or for content that is not
a scoring guide.

## Environment

Run Python through the repository's virtualenv — `.venv/Scripts/python.exe` —
because the importer and the crop helpers need Pillow and the system Python
does not have it. `serve.py` reads its port from `PORT` (not `QB_PORT`).
Working files go under `.workbuddy/tmp/`; never write scratch output into
`data/`.

## Workflow

### 1. Extract

```bash
.venv/Scripts/python.exe .workbuddy/skills/ap-scoring-guide-import/scripts/extract_pdf.py \
    --pdf "D:/OneDrive/.../SG_TQ4.1-....pdf" --topic 4.1
```

Writes the text dump, the structure JSON, and page renders at both the default
and 300 dpi. Read the structure JSON before locating any figure.

### 2. Transcribe

Read `sg_tq<topic>.txt` and write every question into a builder script that
emits the payload. Read `references/latex-conventions.md` first: the dump is a
stream of text boxes, so fractions and exponents arrive broken across lines
and equations often surface *after* the prose that refers to them.

Transcribe every question, including its answer and its full explanation —
a solution that ends in a dangling fragment usually means the text was copied
without being read.

For a free-response (FRQ) set, also read `references/frq-import.md` before
writing anything: it fixes the order of figures/text/part labels, the label
schemes (`(a)`, `i.`, `1.`, `Part A` — never `(c i)`), the rule that every
printed table is rebuilt as LaTeX (including blank answer rows), and the rule
that no question content may come from a scoring or example-response page.

FRQ payloads carry `frq_parts`; each part has `label`, `pre` (material printed
before the label), `prompt`, optional `table` plus a `[[TABLE]]` marker, and
its own `answer` / `solution`.  The renderer and importer in this repository
already support those fields.  Options or checkbox blanks printed on one line
must be separated by tab characters, not spaces (see the guardrail below and
`references/frq-import.md` §6).

### 3. Crop figures

```bash
.venv/Scripts/python.exe .../scripts/crop_figure.py --topic 4.1 --page 1 \
    --box 150,85,480,278 --name ap1_u4_41_q1
```

Boxes are in PDF points and must be **generous**. The script finds the ink,
adds a 16 px margin, and reports ink on each edge. Read
`references/figure-cropping.md` before choosing a box — it lists the exact
failures that lost labels in earlier imports (axis titles, option letters,
figure captions, green answer highlights).

The edge report must read `T0 B0 L0 R0` for every figure. Anything else means
the crop cut something off; widen the box and re-run.

Sizing is separate from cropping: a clean crop can still print its labels far
larger than the 11 pt body text. Before finishing any import — and when asked
to audit an existing bank — run the text-height check and width correction in
`references/figure-sizing.md`. Non-subscript text inside a figure should print
at roughly body size; figures with no text keep their current size. Pure option
figures use `\qboptline` (15 cm), not the 17 cm text measure.

### 4. Build and check the payload

`references/payload-schema.md` describes the file. Then:

```bash
.venv/Scripts/python.exe .../scripts/check_payload.py data/imports/ap1-u4-4.*.json
node .../scripts/check_katex.mjs data/imports/ap1-u4-4.*.json
```

Both must report zero problems. Then dry-run the import, which reports exactly
what a real run would do, and read the warnings:

```bash
.venv/Scripts/python.exe scripts/import_topic_questions.py data/imports/ap1-u4-4.1.json
```

### 5. Apply and verify

```bash
.venv/Scripts/python.exe scripts/import_topic_questions.py data/imports/ap1-u4-4.1.json --apply
.venv/Scripts/python.exe -m pytest
node .../scripts/check_katex.mjs --bank ap1
.venv/Scripts/python.exe .../scripts/compile_preview.py --course ap1 --topics 4.1 4.2 4.3 4.4
```

`compile_preview.py` builds the real PDF, fails on any LaTeX error, renders
every page and lays them out on sheets. Look at the sheets: a figure that is
too wide, a table that overflows, or an equation that did not render only
shows up here.

Finish with a browser check of one or two questions per topic — figures load,
no broken images, no KaTeX errors.

## Guardrails

* **Never import without a dry run first**, and never treat a warning as
  cosmetic. An unclosed `$` or a missing figure is a broken question.
* **Do not trust a crop that has not been looked at.** The edge report catches
  content touching a border; it cannot see a label that was never inside the
  box. Lay the figures out with `contact_sheet.py` and read the sheet.
* **Keep a figure's caption, drop the prose.** `Figure 1`, `Case A`,
  `Before Collision` belong to the figure; the question text that follows does
  not.
* **Remove the green highlight** from any option figure that is the correct
  answer.
* **Figure labels print at body size.** Check in-figure text height against
  the 11 pt body text and correct the width fraction when it is clearly
  oversized (`cap_pt ≥ 10`, see `references/figure-sizing.md`); never resample
  pixels. Applies to every course, including figures added after this rule.
* **Plain quantities stay out of maths mode.** `3.0 m/s` is prose; a subscript,
  superscript or any algebra makes it maths.
* **FRQ: the printed order is the question.** Keep figure/text/table order as
  the paper prints it; material before a part label goes in `pre`.
* **FRQ: lettered sub-parts are always `(a)` and levels stay distinct.**
  Store the bare letter `a` (never `a.`) so it prints `(a)` even if the paper
  shows `a.`; sub-items are `c i` → `i.`, `1` → `1.`, `Part A` → bold heading.
  Never stack levels into `(c i)`; see `references/frq-import.md`.
* **FRQ: tables are typed LaTeX, never screenshots.** Keep every printed row,
  including blank rows; see `references/frq-import.md`.
* **FRQ: options/checkboxes on one line are tab-separated.** Separate
  `\_\_\_\_\_` choices (and two labelled blanks on one line, e.g.
  `Vertical axis` / `Horizontal axis`) with a literal tab character (`\t`),
  never runs of spaces — TeX and HTML collapse spaces and the choices run
  together.  This applies to every course and to both `prompt` and `pre`;
  `check_payload.py` rejects space runs.
* **FRQ: transcribe only question pages.** Scoring criteria, example responses
  and student responses are not source material.
* **Report what was not committed.** These imports leave the working tree
  dirty; say so rather than implying the work is saved.

## Bundled resources

### scripts/

* `extract_pdf.py` — text, structure JSON and page renders from one PDF.
* `crop_figure.py` — cut a figure out of a 300 dpi page; generous box, ink
  trim, margin, green removal, edge report. `--spec` for a batch, `--wide` for
  a review crop.
* `check_payload.py` — missing figures, edge-touching figures, unclosed maths
  runs, unknown fields, missing answers or solutions.
* `check_katex.mjs` — render every maths run through the vendored KaTeX; works
  on payload files or a whole bank.
* `contact_sheet.py` — lay figures out with their boundaries drawn, for the
  visual pass.
* `compile_preview.py` — compile a topic to PDF, render it, build review
  sheets.
* `_common.py` — shared helpers (repository discovery, PDF CLI, ink and edge
  measurement).

### references/

* `payload-schema.md` — the import JSON: fields, figures, tables, what the
  importer does automatically.
* `latex-conventions.md` — reading the extraction, rebuilding fractions,
  exponents and subscripts, units, the plain-quantity rule, choices.
* `frq-import.md` — free-response rules: source-page-only transcription,
  printed order and `pre`, part-label schemes, LaTeX tables with blank rows,
  vector-only figures, verification checklist.
* `figure-cropping.md` — coordinates, finding the region, the crop procedure,
  the rules, and the failures that cost rework.
* `figure-sizing.md` — measuring in-figure text height, the 7.7 pt cap-height
  target, option-figure base width, deciding oversized figures, rewriting bank
  and import widths, and verification.
