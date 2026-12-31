# Import payload schema

One JSON file per topic under `data/imports/`, consumed by
`scripts/import_topic_questions.py`.  Ids are derived, never typed: the
importer builds `AP1-U4-4.1-Q3` from the course, the unit the topic resolves to
and the question number.  Re-importing the same file is therefore an update in
place, which is what makes fixing a typo a one-line edit.

## Top level

```json
{
  "course": "ap1",
  "topic": "4.1",
  "tag": "Topic Questions",
  "source": {
    "doc": "SG_TQ4.1",
    "title": "AP Physics 1 — Topic Questions 4.1 (Scoring Guide)",
    "file": "SG_TQ4.1-20261209-082125-....pdf",
    "pages": 8
  },
  "questions": [ ... ]
}
```

* `course` must be a known course id (`apc-mech`, `apc-em`, `ap1`, `ap2`).
* `topic` must resolve in that course's taxonomy, which also supplies the unit
  and both titles.  A topic that is not in the taxonomy aborts the import.
* `tag` is applied to every question in the file, on top of any per-question
  `tags`.  Topic-question imports use `"Topic Questions"`.
* `source` is provenance only; it is not written into the bank.

## Question fields

Only these keys are accepted.  Anything else aborts the whole import with
`unknown field(s)`, so a typo can never add a stray key to the bank.

| Field | Notes |
|---|---|
| `number` | **required**, integer.  Drives the id. |
| `page` | source page, for reference only |
| `stem` | text, may open with an `\includegraphics` |
| `choices` | list of `{"label": "A", "text": "..."}` |
| `answer` | `"A"` … `"D"` |
| `solution` | explanation, may be several paragraphs |
| `images` | list of `{"file", "rel", "width"}` |
| `stem_table` | `{"position", "headers", "rows"}` |
| `choice_layout` | `"table"` when the options are a grid |
| `table_headers` | column headers for a table-shaped choice list |
| `tags`, `difficulty`, `qtype`, `stem_blocks`, `additional_topics` | optional |

## Figures

A figure is referenced twice: once as metadata, once as LaTeX.

```json
"images": [{"file": "ap1_u4_41_q1.png",
            "rel": "media/ap1_u4_41_q1.png",
            "width": 0.56}]
```

```latex
\includegraphics[width=0.56\linewidth]{media/ap1_u4_41_q1.png}
```

A figure at the very start of the stem is typeset on its own line above the
item, so the question number still opens the first line of the text.  A figure
used as an *option* goes in the choice text instead:

```json
{"label": "A", "text": "\\includegraphics[width=0.35\\linewidth]{media/ap1_u4_42_q7a.png}"}
```

File naming is `<course>_u<unit><topic>_<question><suffix>.png`, e.g.
`ap1_u4_41_q1.png`, `ap1_u4_42_q7a.png` (the `a`–`d` suffix marks an option
figure).  Three files back every figure:

```
data/media/<name>.png               the cropped figure
data/media/_source/<name>.png       the untrimmed region it was cut from
data/media/_source/<name>.png.json  {"crop": [x0, y0, x1, y1]}
```

The sidecar lets the in-app crop viewer offer "whole picture" as well as
"apply crop", so it has to describe a real region of the source image.

## Free-response questions (`qtype: "frq"`)

An FRQ has `choices: []`, `answer: ""`, and a list of parts; see
`frq-import.md` for the transcription rules.

```json
"frq_parts": [
  {"label": "a", "prompt": "...", "answer": "...", "solution": "..."},
  {"label": "b", "pre": "figure/paragraph printed BEFORE the (b) label",
   "prompt": "text after the label, with a [[TABLE]] marker if needed",
   "table": {"headers": ["Quantity", "Symbol", "Equipment"],
             "rows": [["", "", ""], ["", "", ""]]},
   "answer": "...", "solution": "..."},
  {"label": "c i", "prompt": "...", "answer": "...", "solution": "..."}
]
```

* `label`: lettered parts are **always** the bare letter `a`, `b`, `c` → `(a)`,
  `(b)`, `(c)`, even if the printed paper uses `a.`, `b.`, `c.`; never store a
  trailing dot (`a.`).  Sub-items carry a bare parent: `c i` → indented `i.`
  under `(c)` (not `c. i`).  `1` → `1.`, `Part A` → bold `Part A`, `Part B i`
  → `i.` under `Part B`.  Levels are never merged into `(c i)`.
* `pre` is optional material printed before this part's label; `prompt` is
  what follows the label.
* Options or checkbox blanks printed on one line (`\_\_\_\_\_ Yes` /
  `\_\_\_\_\_ No`, or `Vertical axis` / `Horizontal axis`) must be separated
  by a literal tab character (`\t`), never runs of spaces; the renderer turns
  each tab into a 2em gap.  This applies to every course and to both `pre`
  and `prompt`; `check_payload.py` rejects space runs.
* `table` is an optional stem-table-shaped spec rendered wherever the part's
  `pre`/`prompt` contains `[[TABLE]]` (or appended to the prompt when the
  marker is absent).  Always use this instead of a table screenshot; keep
  every printed row, including blank ones (`["", "", ""]`).
* Each part carries its own `answer` and `solution`; the renderer derives
  the answer/solution labels (`(a)`, `(c)(i)`, `Part A`, `(1)`).

## Tables that belong to the stem

```json
"stem_table": {
  "position": "before",
  "headers": ["Time", "Velocity"],
  "rows": [["0 s", "$+1.0\\ \\mathrm{m/s}$"], ["1 s", "$+0.5\\ \\mathrm{m/s}$"]]
}
```

`position` decides where the table sits relative to the stem text, and it must
match the book:

* `"before"` — the table is printed above the question text.
* `"after"` — the table hangs below the text, like another paragraph.

When the table *is* the set of options (an A–D grid of two columns), still use
`stem_table` for the grid and give the choices as bare letters:

```json
"stem_table": {"position": "after",
               "headers": ["", "Magnitude", "Direction"],
               "rows": [["A", "Greater", "Same"],
                        ["B", "Greater", "Opposite"],
                        ["C", "Less", "Same"],
                        ["D", "Less", "Opposite"]]},
"choices": [{"label": "A", "text": "A"}, {"label": "B", "text": "B"},
            {"label": "C", "text": "C"}, {"label": "D", "text": "D"}]
```

`choice_layout: "table"` with `table_headers` and `text`/`text2` cells is the
other table shape; it renders the options themselves as a grid.

## What the importer does for you

* Runs `fix_plain_quantities` over the stem, solution, choices and table cells.
* Calls `fit_entry`, which sets every figure's width from its own pixels and
  its text size — so a `width` in the payload is only a starting point.
* Warns about an odd number of `$` (an unclosed maths run), a missing figure,
  a missing answer or a missing solution.
* Writes nothing without `--apply`; a dry run reports exactly what a real run
  would do.

## Commands

```bash
.venv/Scripts/python.exe scripts/import_topic_questions.py data/imports/ap1-u4-4.1.json
.venv/Scripts/python.exe scripts/import_topic_questions.py data/imports/ap1-u4-4.1.json --apply
```

Use the repository's `.venv` interpreter: the system Python has no Pillow, and
the importer needs it.
