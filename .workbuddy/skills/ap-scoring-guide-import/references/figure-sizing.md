# Checking and fixing figure size (printed text vs body text)

A figure can have the right crop and the right content and still be wrong on
the page: its labels print at 18 pt beside 11 pt body text, or a "Figure 1"
caption dwarfs the question.  The bytes of the picture are fine; only the
`width=...\linewidth` fraction in its `\includegraphics` token is wrong.

The rule, for **every course** and for figures imported later as well as
figures already in a bank: **non-subscript text inside a figure should print
at roughly the same size as the question's body text (11 pt).**  A figure with
no text is line art and keeps its current size unless its stroke weight is
visibly off.  Under-sized labels are not automatically enlarged, because many
dense graphs and original exam art legitimately carry small axis numbers and
scaling them up makes the drawing enormous; this procedure targets oversized
figures.

## Print geometry

* Body text: 11 pt; cap height ≈ **7.7 pt** (Computer Modern / Times cap ratio
  ≈ 0.66–0.70).
* Stem and FRQ figures: fractions are of the text measure, **17.0 cm ≈ 482 pt**
  (`\textwidth`).
* Pure option figures (all choices are figures): `_choices_figures_latex`
  rewrites `\linewidth` to `\qboptline`, which is `\textwidth - 2cm`, so the
  base is **15.0 cm = 426.79 pt** (`OPTION_LINE_WIDTH_PT`).
  Using 482 pt here overestimates the printed size by 13% and over-shrinks the
  figure.
* The stored width is only a fraction (`\includegraphics[width=0.37\linewidth]`,
  `images[].width`).  Changing it never resamples pixels and never changes the
  image's resolution.

## Workflow

### 1. List every figure reference

Read the bank JSON and walk all question strings (stem, choices, `frq_parts`
`pre`/`prompt`, group stems, etc.), recording for each match:

* question id, field path (so `/choices/...` can be identified),
* width fraction, image path (`media/<file>`).

Regex used on the parsed JSON strings:

```
\\includegraphics\[width=([0-9.]+)\\linewidth\]\{([^}]+)\}
```

The path matters because option figures use the smaller 426.79 pt base.  A
figure file referenced more than once must be evaluated at each width.

### 2. Measure the text height in each unique image

Only Pillow (already in `.venv`) is needed; numpy/OpenCV are not installed.

1. Convert to grayscale.  If wider than ~700 px, downscale with LANCZOS for
   speed and scale component measurements back by `original_width / resized_width`.
2. Threshold dark pixels (`< 180`).
3. Find 8-connected components with row-run union-find (record each run and
   union with overlapping/touching runs in the row above; cost is proportional
   to runs, not pixels).
4. Keep components that look like glyphs, in original-image pixels:
   * `3 ≤ height ≤ 0.12 × image_height`
   * `2 ≤ width ≤ 0.35 × image_width`
   * `0.125 ≤ width / height ≤ 4` (rejects thin vertical arrows/rules and
     wide horizontal lines)
   * fill ratio `area / (width × height) ≥ 0.14`
   These reject long lines, curves, arrowheads and solid shapes.
5. If fewer than 2 glyph-like components remain, treat the figure as having no
   text and leave it untouched.
6. Sort the component heights; take the **90th percentile** as the main
   cap/ascender height `glyph_px`.  Capitals and ascenders sit at the top of
   the distribution while lowercase/x-height and subscripts sit lower; the
   90th percentile avoids single stray blobs while still catching uppercase
   labels.
7. Convert to printed size:

```
cap_pt = glyph_px × (width_fraction × base_pt / image_width_px)
base_pt = 426.79  # field path contains /choices/
base_pt = 482.0   # stem, FRQ parts, group stems
```

Sanity checks: `PQ8` at `0.36` measured `glyph_px = 49` on a 487 px image →
`cap_pt = 16.7 pt`; after the fix at `0.16` the same reading is `7.4 pt`.
A full-bank audit of AP1 (1,473 references, 1,454 unique images) took ~20 s.

### 3. Decide which figures are too large

* **Flag clearly oversized:** `cap_pt ≥ 10.0 pt` — more than ~30% larger than
  the 7.7 pt body cap height.  This is the reproducible cut used for the
  bank-wide clean-up (48 questions / 67 references / 66 files in AP1).
* **Borderline:** 9.0–10.0 pt (17–30% larger).  Leave unless the user asks for
  a stricter standard; mention how many remain.
* **No text** (`glyph_px` absent) and **under-sized** figures are not changed
  by this rule.

Bold sans-serif labels can measure a little taller than serif text; if a hit
looks marginal or the only components are decorative shapes, open the image
and confirm before shrinking.

### 4. Compute and apply the new width

For each flagged reference:

```
new_fraction = max(0.05, round(old_fraction × 7.7 / cap_pt, 2))
```

`old_fraction` is the current token width, not an intrinsic DPI/source-width
estimate — a figure pasted in at the wrong fraction can have any source DPI.

Then:

* Replace the `\includegraphics[width=...]` token wherever it occurs in the
  question (stem, choices, FRQ `pre`/`prompt`, group stem, solution).
* Update the matching `images[].width` metadata entries (and any block width
  metadata, if present).
* Write the same width changes into the corresponding
  `data/imports/*.json` payload(s), matching by image relative path + old
  width, so a re-import cannot undo them.  Keep JSON indentation: bank files
  `indent=1`, import payloads `indent=2`, `ensure_ascii=False`, trailing
  newline.
* If one image is shared by several questions at the same old width, apply
  the same mapping everywhere; if the same old token also appears in a
  question you did not flag, it has the same measured size and must move too.
* Never resample or rewrite the image file.  A fraction is clamped to
  `[0.05, 1.00]`; if a figure would need < 0.05 or a shrink > 70%, stop and
  inspect — it is usually a giant caption or a badly scaled import and may
  need redrawing rather than shrinking.

Shrinking option figures can move them into a tighter grid tier (4-across or
2-across) in `_choices_figures_latex`; that is expected and is handled by the
LaTeX layout.

Relationship to `scripts/fit_figures.py`: that helper is the coarse
import-time pass (`fit_entry`); it derives a baseline from the source page's
300 dpi geometry and accepts a broad text band.  It does not replace this
audit.  For figures already in a bank, always measure the **current** token
width with the procedure above.

### 5. Re-audit and verify

1. Re-run the audit: no reference should still have `cap_pt ≥ 10.0`; the
   remaining max should be ~7.5–8.0 pt for the changed figures.
2. Compile all touched questions together to PDF; require success and zero
   `Overfull` boxes.  (`Fontconfig error: Cannot load default config file`
   from Tectonic on Windows is environment noise, not a TeX error.)
3. Run `pytest`.
4. Open the PDF or contact sheets for a handful of the most extreme changes
   (including one option-figure question) and check the labels visually.
5. Commit one change set, and log the audit numbers in
   `.workbuddy/memory/WORKLOG.md`.

## Pitfalls seen

* **Wrong base width for option figures** — 482 vs 426.79 pt — makes every
  option figure 13% too small after correction.
* **Using a source-DPI width instead of the current fraction** misses figures
  whose inserted width is the actual problem, and makes repeated runs
  non-idempotent.
* **Using the maximum component height** picks up arrows, frame lines and
  parentheses; filter by aspect ratio/fill and use the 90th percentile of
  glyphs.
* **Measuring at low resolution** adds ±1 px; a 300 px-wide figure can read
  0.3 pt high.  Treat the 10 pt cut as a screening threshold, not a
  sub-point metrology tool.
* **Cropping vs sizing:** cropping changes which pixels are kept (see
  `figure-cropping.md`); width changes only how large those pixels print.
  Do not solve a sizing problem by re-cropping.
