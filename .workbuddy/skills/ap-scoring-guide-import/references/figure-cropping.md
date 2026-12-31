# Cropping figures out of a scoring guide

A figure that loses its axis title or its caption is a wrong question, and the
failure is invisible until someone reads the paper.  The rules here are the
ones that came out of finding and fixing sixteen such crops.

## Coordinates

Pages are rendered at 300 dpi, so a page is 2550 × 3301 px and

```
pixels = points × 300 / 72
```

Crop boxes are given in **PDF points**, matching the `box` values in the
structure JSON.  Points are the right unit to think in because every block the
extractor reports — image blocks, vector overlays, paragraphs — is in points
too.

## Finding the region

A figure sits in the gap between two text blocks, so the structure JSON tells
you where it is:

1. List the page's blocks sorted by `y`.  The figure is the empty band between
   the question number (or the previous question's last line) and the stem
   text.
2. `image` blocks give the box of a raster figure directly.
3. `vector_overlays` give the boxes of drawn artwork — graphs, ramps, carts.
   Ignore entries whose `role` is `header_graphic` or `footer_graphic`.
4. A small `image` block is often only a *label* inside a larger vector
   figure, so take the union of everything in the band, not the first hit.

`extract_pdf.py` prints the structure file path; read it before guessing.

## The crop procedure

`crop_figure.py` implements exactly this:

1. Cut a **generous** box out of the 300 dpi page.  The box is a region of
   interest, not the answer — it should comfortably contain the figure and its
   labels.
2. Optionally paint every green-tinted pixel white.
3. Find the bounding box of everything darker than 200.
4. Re-crop to that box plus a **16 px margin** on all four sides.
5. Measure the outermost 4 px of each edge for ink and report it.

Step 5 is the safety net: any ink within 4 px of an edge means a line, arrow
or label runs into the border, which almost always means the crop cut it off.
A clean figure reports `T0 B0 L0 R0`.

## Rules

**Start generous, never tight.**  A box that hugs the figure is how labels get
lost.  Widen it until the ink bbox is comfortably inside, then let step 3 find
the real extent.

**Remove the green highlight.**  The scoring guide tints the correct option
green.  The condition `g > r + 8 and g > b + 8` catches both the pale fill
(230, 255, 230) and the dark green border (58, 145, 63), while leaving black
line art and grey grid lines alone.  A weaker test such as `r > 150` misses the
border and leaves a green line across the bottom of the figure.

**Keep option letters out.**  When a figure is one of four options, the page
prints `(A)` beside it.  Those letters are typeset by LaTeX from the choice
label, so leaving them in the image duplicates them.  A left boundary of
`x0 ≥ 95`–`100` pt usually clears them.

**Keep captions, drop prose.**  `Figure 1`, `Figure 2`, `Case A`, `Case B`,
`Before Collision` belong to the figure and must stay.  The question text that
follows must not: find where the stem paragraph starts in the structure JSON
and stop the crop just above it.

**Axis titles are part of the figure.**  `Force (N)`, `Time (s)`, `Position
(m)`, `vf`, `m2` sit outside the plot area and are the first thing a tight box
loses.

## The failures worth knowing

Each of these cost a round of rework:

* A graph whose y-axis title was clipped because the crop started 2 pt below
  it.  Raise `y0` until the title's cap height is inside.
* A four-option figure whose `F` and `d` axis labels fell outside the box, so
  all four graphs lost their labels at once.
* A force-angle diagram whose bottom boundary was set 35 pt too low and pulled
  in a line of stem text; the top boundary then had to rise 12 pt to keep the
  force arrow.
* A top-view toy diagram whose upward arrow reached 24 pt above the box, so the
  trim reported ink at the top edge.
* A two-figure strip where the crop stopped short of the right-hand figure's
  arrow.

In every case the edge report had already flagged it — the fix was to read the
report rather than trust the first crop.

## Checking the result

Three passes, in increasing cost:

1. **Edge report** — free, and catches anything touching a border.
2. **Contact sheet** — `contact_sheet.py` lays every figure out with a frame
   showing its boundary.  Reading one sheet finds labels that were never in
   the box at all, which no edge test can see.
3. **Side-by-side against a wide crop** — `crop_figure.py --wide` writes an
   untrimmed version 22 pt larger on every side.  Comparing the two is the
   definitive check for a figure that was silently truncated.

Then compile: `compile_preview.py` builds the real PDF and renders it, which
is where a figure that is far too wide, or a table that overflows, finally
shows up.

Cropping does not change a figure's printed size.  For labels that print much
larger than the 11 pt body text, use the width-fraction audit and correction
in `figure-sizing.md`.
