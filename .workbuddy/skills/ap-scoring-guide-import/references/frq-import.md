# Free-response (FRQ) import rules

Every AP Physics 1 FRQ Practice set (`SG_FRQPracticeN`) follows these rules.
They were written after a review of Units 1–8 and exist so later units are
transcribed the way the paper prints them, not the way a text dump happens to
fall out.

## 1. Transcribe the question, not the scoring guide

A scoring-guide PDF contains the question and, after it, the scoring
criteria, example responses, student responses and score boxes.  Only the
question itself is transcribed.

* **Never take question content from a scoring / answer page.**  A student
  example table is filled in; the question's table is blank.  A scoring page
  may repeat a figure or table; use the one printed on the question's page.
* **Do not let an answer-area figure or table leak into the question.**
  Example-response tables, force diagrams, scores and checkboxes are not
  question material.
* **Blank rows in a question table are normal and must be kept.**  A printed
  answer table often has several empty rows ("you do not need to fill in every
  row"); transcribe every row as printed — never collapse or delete blank
  rows.
* Keep the question's own wording.  Do not rewrite "On the following diagrams"
  into "On the same diagrams" to suit a reused figure; if a figure is needed
  and missing, get it from the PDF (see §5).

## 2. Order of figures, text and parts must match the original

A question is a sequence of blocks in printed order: figure, paragraph,
figure, part label, table, paragraph, sub-part … That order is part of the
question.  Do not hoist material that precedes a part label into the part
after the label.

In the payload, a part is:

```json
{
  "label": "b",
  "pre": "<material printed BEFORE the (b) label>",
  "prompt": "<text that follows the (b) label>",
  "table": { "headers": [...], "rows": [...] },
  "answer": "...",
  "solution": "..."
}
```

* `pre` — everything the paper prints between the previous part and this
  part's label (figures, paragraphs, tables).  Rendered before the label.
* `prompt` — only what follows the label itself, in printed order.
* `table` — a LaTeX table that belongs to this part (see §3).

Typical case (Unit 1 Q5): the apparatus figure, the "students have access…"
paragraphs and the "marking the paper" figure all come before `(b)` — they
go in `part b.pre`.  The teacher paragraph and the data table come before
`(c)` — they go in `part c.pre`.  Material that genuinely follows the label
stays in `prompt`.  When a part introduces sub-parts with no sentence of its
own, keep the part with an empty `prompt` so the sub-parts still have their
parent.

A figure in the middle of a part (e.g. the grid printed after `(c) ii` and
before `(c) iii`) stays in the prompt/pre at that position; it is just an
`\includegraphics` paragraph there.  Every such figure must still be listed
in `images` and `fixed_figure_widths`.

## 3. Tables are always LaTeX, never a screenshot

Draw every table the question prints with LaTeX — never crop a table bitmap
into `data/media/` and never keep a table as an image.

* At stem level use `stem_table` (`{"position": "before"|"after", "headers",
  "rows"}`) as before.
* Inside a part (or before a label in `pre`), put a `[[TABLE]]` marker in the
  text where the table sits and give the spec on the part as `"table"`:

```json
{
  "label": "b",
  "pre": "The students have access ... \n\n[[TABLE]]\n\n Describe the overall procedure ...",
  "prompt": "Describe an experimental procedure ... [[TABLE]] ...",
  "table": {
    "headers": ["Quantity to Be Measured", "Symbol for Quantity", "Equipment for Measurement"],
    "rows": [["", "", ""], ["", "", ""], ["", "", ""], ["", "", ""]]
  }
}
```

* Reproduce the printed grid: same number of columns, the same header cells
  (with units), and **the same number of body rows including empty ones**.
  Use `""` for an empty cell; `rows` should list `["", "", ""]` for each
  printed blank row.
* If the source table has no header row, supply `headers` empty or use the
  printed top labels as headers; never invent extra header text.
* A table that is *only* printed as a bitmap in the PDF (e.g. a scanned
  data table) is still rebuilt as a `stem_table` / `part["table"]` with the
  values typed in.  Never use the bitmap itself.

The renderer prints `[[TABLE]]` through `stem_table_latex`, so the result is
a centred boxed grid identical in structure to the printed one.

## 4. Part numbering: unified bracketed letters, source's own level

Secondary (lettered) part labels are **always** written in the bracketed-letter
form `(a)`, `(b)`, `(c)` — even when the printed paper uses `a.`, `b.`, `c.`.
Store the bare letter in the payload (`a`, `b`, `c`); the renderer prints
`(a)`, `(b)`, `(c)`.  Never store `a.` / `b.` with a trailing dot.  Do not stack
two levels into one label.

| Source prints | Payload `label` | Rendered as |
|---|---|---|
| `(a)`, `(b)`, `(c)` | `a`, `b`, `c` | `(a)` inline at the start of the paragraph (not bold) |
| `a.`, `b.`, `c.` | `a`, `b`, `c` | `(a)` inline at the start of the paragraph (not bold) |
| `i.`, `ii.`, `iii.` under a lettered part | `c i`, `c ii`, `c iii` | indented `i.` on its own line, below the parent |
| `i.`, `ii.` under an `a.` / `(a)` part | `a i`, `a ii` | indented `i.` under the `(a)` part |
| `1.`, `2.`, `3.` | `1`, `2`, `3` | `1.` at the start of the paragraph |
| `Part A`, `Part B` (newer papers) | `Part A`, `Part B` | bold `Part A` heading on its own line |
| `i.`, `ii.` under `Part B` | `Part B i`, `Part B ii` | indented `i.` under the `Part B` heading |

**The two letter styles are mixed inside the same PDF** (`(a)` and `a.`), but
the bank standardises both to `(a)`: payload `label` is the bare letter `a`,
and sub-part labels carry a bare parent (`a i`, not `a. i`).  The renderer
also normalises a legacy `a.` label to `(a)` as a safety net, so both the
preview and the PDF always print `(a)`.  Solution prose that cites a part uses
the same bracketed form (`Part (a).`, `Part (a)(i).`, never `Part (a.).` or
`Part (a. i).`).  A part whose label is printed on its own line with no
sentence (a bare `(a)` above its roman sub-items) is kept as a part with an
empty `prompt`; the renderer still prints its label.

Rules:

* Top-level lettered labels are always plain text `(a)` — not bold, no colon,
  no `a.` variant.  Only `Part A`-style headings are bold.
* A third-level item is never written as `(c i)` or `(c)(i)` in the question;
  it is the roman numeral `i.` on its own indented line under the parent
  `(c)`.
* Sub-part labels always carry their parent: `c i`, not just `i`, and the
  parent is a bare letter (`a i`, not `a. i`).
* Keep the source's level and non-letter schemes: if the source says
  `Part A`/`Part B`, do not convert it to `(a)`/`(b)`; if it says
  `1.`…`6.`, do not turn it into `(1)`.  Only the lettered part style is
  unified to `(a)` (see the table above).
* Prose references inside the prompt keep the source wording (`part (c)(i)`,
  `Part B`, `part (a) ii`).
* The answer/solution blocks derive their labels automatically: `(a)`,
  `(c)(i)`, `Part A`, `Part A(i)`, `(1)`.

PDF output layout (the model is Unit 1 Q1 of the printed paper): every level's
label occupies a 1cm column, its text starts 1cm after the label's start, and
wrapped lines and later paragraphs of that text line up under its first line.
A child label starts where its parent's text starts (so `(a)` starts 1cm in,
`i.` starts 2cm in and its text 3cm in).  The question number is flush with the
left margin and the stem starts 1cm in.  A bold `Part A` heading stands on its
own line at the level start with its prompt beneath it at the next 1cm step.

## 5. Figures

Same rules as the rest of this skill, plus:

* A figure that exists only as vector drawing in the PDF (apparatus sketches,
  grids, dot diagrams, energy bar charts) is rasterised from its page at
  300 dpi with PyMuPDF and cropped to the ink box including the caption
  (`Figure 1`, `Motion of a Sphere`, `Side View`, …).  Do not omit it and do
  not substitute a scoring-page example.
* Figures are placed where the paper prints them: a leading figure goes at the
  start of `stem`, or of `pre`/`prompt` if it belongs after a label.
* Every `\includegraphics` in `stem`, `pre` or `prompt` must also be listed in
  `images` and in `fixed_figure_widths`; width is the printed ink width in
  points divided by 491.6, rounded to 2 decimals, capped at 1.00.

## 6. Text conventions

* Strip the exam-paper boilerplate: the leading "This question is a
  long/short free-response question. Show your work for each part of the
  question." sentence and any "(N points, suggested time M minutes)" fragment.
  Keep the real problem statement verbatim.
* Option / checkbox lines (every course, and in both `prompt` and `pre`):
  escaped underscores (`\_\_\_\_\_`) with each option separated by a
  **literal tab character** (`\t` in JSON), never runs of spaces — TeX and
  HTML collapse several spaces into one, so the choices end up crowded
  together.  The renderer prints each tab as a 2em gap in the PDF
  (`\hspace{2em}`) and a 2em spacer in the preview (`<span class="qtab">`).
  Two labelled blanks on one line (`Vertical axis: ___   Horizontal axis:
  ___`) follow the same rule.  Never bare `_` and never `( )`.
  Example payload text: `"\_\_\_\_\_ Yes\t\_\_\_\_\_ No"`.
  `check_payload.py` reports any line that still uses space runs between
  blanks.
* Item labels in prose stay prose ("Point P", "Block A", "Figure 2"), symbols
  used as variables stay maths (`mass $M$`).
* Plain number + unit stays out of maths mode; algebra and sub/superscripts
  go in maths.
* Each part's answer is the final result with units / the credited statement;
  each solution is a worked explanation rebuilt from the guide's example
  response — never the literal "1 point is earned: For …" lines.

## 7. Verification checklist for an FRQ set

1. `check_payload.py` reports zero problems.
2. `import_topic_questions.py` dry run reports zero warnings.
3. `.workbuddy/tmp/preview_frq.py <payload>` compiles with 0 LaTeX errors.
4. Read the rendered pages next to the source pages (render them with
   `.workbuddy/tmp/page_grid.py`): figure/table/text order matches; no part
   label is stacked (`(c i)`); a `Part A`-style question keeps `Part A`; every
   table is a typeset grid with all printed rows (including blank ones); no
   material comes from a scoring/example page.
5. Check that no obsolete table screenshots remain in `data/media/` or
   `data/media/_source/`.
