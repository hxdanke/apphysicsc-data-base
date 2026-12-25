# Turning extracted text and maths into LaTeX

The plain-text dump of a scoring guide is not a transcript — it is a stream of
text boxes in paint order.  Fractions, exponents and subscripts arrive broken
across lines, and an equation often surfaces *after* the prose that refers to
it.  Everything below is about reading that stream correctly and writing it
back as LaTeX.

## What the extraction actually produces

Read the text dump with these patterns in mind:

| In the PDF | In the text dump | Write |
|---|---|---|
| $\frac{1}{2}mv^{2}$ | `1` / `2 mv` / `2` on three lines | `$\frac{1}{2}mv^{2}$` |
| $6.5 \times 10^{4}$ J | `6.5 × 10` / `4 J` | `$6.5 \times 10^{4}\ \mathrm{J}$` |
| $t_{1}$, $v_{0}$, $F_{\text{net}}$ | `t1`, `v0`, `Fnet` | `$t_{1}$`, `$v_{0}$`, `$F_{\mathrm{net}}$` |
| $\Delta K = 0$ | `ΔK = 0` | `$\Delta K = 0$` |
| $\vec{J} = \vec{F}_{\text{net}}\Delta t$ | `→` / `J =` / `→` / `FnetΔt` | `$\vec{J} = \vec{F}_{\mathrm{net}}\Delta t$` |
| $\frac{GmM}{4D}$ | `GmM` / `4D` | `$\frac{GmM}{4D}$` |
| $\sqrt{v_{i}^{2} - 2gh}$ | `√v` / `2` / `i − 2gh` | `$\sqrt{v_{i}^{2} - 2gh}$` |

Two consequences:

* **An equation is frequently out of order.**  In several topics the working
  appears at the very end of the explanation, after the sentence that refers
  to it.  Put it back where it belongs; do not transcribe blindly top to
  bottom.
* **A line break is not a paragraph break.**  Wrapped prose is one paragraph;
  a blank line in the dump is usually a real break.  Equations are separated
  from each other by a blank line so each one becomes its own display.

## Maths runs

Inline maths goes in single dollars.  A run must be closed: an odd number of
`$` makes KaTeX swallow the rest of the paragraph, and the importer warns about
it.  `check_payload.py` and `check_katex.mjs` both catch it before that.

```latex
A block of mass $m$ slides at speed $v_{0}$ across a surface.
```

Multi-line working uses a blank line between each line, which the renderer
turns into separate displays:

```latex
$K_{i} + U_{i} = K_{f} + U_{f}$

$\frac{1}{2}mv_{i}^{2} + 0 = \frac{1}{2}mv_{f}^{2} + mgh$

$v_{f} = \sqrt{v_{i}^{2} - 2gh}$
```

A system of equations uses `cases`:

```latex
$\begin{cases} v_{i} = v_{1} + v_{2} \\ v_{i}^{2} = (v_{1} + v_{2})^{2} + \frac{2}{m}K_{\mathrm{lost}} \end{cases}$
```

## Units

Units are set upright and separated from the number by a thin space:

```latex
$9.8\ \mathrm{m/s}^{2}$      $250\ \mathrm{N}$      $0.50\ \mathrm{kg}$
```

Use `\mathrm{...}` (not `\text{...}`) and `\ ` for the gap.  Compound units
keep their slash or middot: `\mathrm{N\cdot s}`, `\mathrm{m/s}`.

## The plain-quantity rule

A quantity that is *only* a number and a unit has nothing mathematical about
it, and the bank is tested against putting it in maths mode — set as maths it
comes out in the maths font with formula spacing.

* **Leave it as prose:** `3.0 m/s`, `0.50 kg`, `40 m`, `+1.0 m/s`, `0.03 N⋅s`.
* **Keep it in maths** as soon as there is a subscript, a superscript or any
  algebra: `$9.8\ \mathrm{m/s}^{2}$`, `$t_{1}$`, `$A = 3.0\ \mathrm{m}$`.

The importer runs `fix_plain_quantities` over every text field and will take
such runs out of maths mode for you, but writing them correctly in the payload
keeps the dry run honest.

## Symbols worth writing carefully

| Meaning | LaTeX |
|---|---|
| change in | `\Delta` |
| angle | `\theta` |
| coefficient of friction | `\mu_{k}`, `\mu_{s}` |
| vector | `\vec{J}` |
| approximate / times | `\approx`, `\times` |
| degree | `30^{\circ}` |
| plus-minus, minus | `\pm`, `-` |
| not-equal | `\neq` |
| subscripted word | `F_{\mathrm{net}}`, `v_{\mathrm{avg}}` |

## Choices

Each option is one object; the label is a bare letter and the text is prose
or maths or an image:

```json
{"label": "A", "text": "$K_{AB} = K_{AC}$, because kinetic energy is a scalar quantity."}
{"label": "B", "text": "$6.5 \\times 10^{4}\\ \\mathrm{J}$"}
{"label": "C", "text": "\\includegraphics[width=0.35\\linewidth]{media/ap1_u4_42_q7a.png}"}
```

In JSON every backslash is doubled.  Getting this wrong is the single most
common cause of a payload that will not parse.

## Answer and solution

`answer` is the bare letter.  `solution` is the explanation, with the maths
rebuilt — not the raw dump.  A solution that ends with a dangling fragment
because the equation was out of order is the usual sign that the text was
transcribed without being read.
