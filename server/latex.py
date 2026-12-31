"""LaTeX rendering, export and PDF compilation."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile

from . import bank as bank_mod

ROOT = bank_mod.ROOT
TEMPLATE_DIR = os.path.join(ROOT, "templates")
MEDIA_DIR = bank_mod.MEDIA_DIR
DATA_DIR = bank_mod.DATA_DIR

ENGINES = ["tectonic", "xelatex", "lualatex", "pdflatex"]

# --------------------------------------------------------------------------------------
# preamble
#
# A practice set is the questions and nothing else: A4, Times New Roman 11pt,
# no cover title, no unit or topic heading, no page number, no running head or
# foot and no provenance line under a question.  Short multiple-choice options
# are set inline on one line, as in the printed book.
# --------------------------------------------------------------------------------------

_HEAD = r"""\documentclass[11pt,a4paper]{article}
\usepackage[left=2.0cm,right=2.0cm,top=2.5cm,bottom=2.5cm]{geometry}
\usepackage{amsmath}
\usepackage{graphicx}
\usepackage{array}
\usepackage[inline]{enumitem}
@@FONTS@@\graphicspath{{@@DATA@@/}{@@MEDIA@@/}}
\pagestyle{empty}
\setlength{\parindent}{0pt}
% Space between adjacent paragraphs; line spacing inside a paragraph is left at
% the class default, so only paragraph breaks get extra breathing room.
\setlength{\parskip}{@@PARAGRAPH_GAP@@}
% math pulled from the PDF carries literal spaces; keep them visible
\AtBeginDocument{\setlength{\mathsurround}{0pt}}
\thinmuskip=4mu \medmuskip=5mu plus 2mu minus 2mu \thickmuskip=7mu plus 3mu
% Width of the line inside a multiple-choice option list: option figures are
% declared relative to this (``0.35\linewidth``) and must keep that physical
% size when they are placed inside a fixed-width grid cell.
\newlength{\qboptline}
\setlength{\qboptline}{\dimexpr\textwidth-2cm\relax}
\newcommand{\fig}[2][0.5]{\begin{center}\includegraphics[width=#1\linewidth]{#2}\end{center}}
% Centre a loose figure on the full page text measure, cancelling any list
% indentation (enumerate / frqpart) so it lands under \begin{center} figures.
\makeatletter
\newcommand{\cfig}[1]{\hspace*{-\@totalleftmargin}\makebox[\textwidth]{#1}}
% Start a fresh page for a free-response question.  Material already on the
% page makes `\newpage` act; an empty page (after a natural break) would only
% produce a blank sheet, so it is left alone there.  `\pagegoal` stays at
% `\maxdimen` until the page actually receives a box, which is a more reliable
% "page is empty" test than `\pagetotal` (pending \parskip glue can leave a
% small positive \pagetotal on an otherwise blank page).
\newcommand{\qbpagebreak}{\par\ifdim\pagegoal<\maxdimen\newpage\fi}
\makeatother
% A free-response level: the label takes a 1cm column and the prompt text is
% indented by that column, so wrapped lines, further paragraphs and nested
% levels all line up under the first line of the part's own text.
\newenvironment{frqpart}{\begin{list}{}{%
  \setlength{\leftmargin}{1cm}%
  \setlength{\labelwidth}{1cm}%
  \setlength{\labelsep}{0pt}%
  \setlength{\listparindent}{0pt}%
  \setlength{\parsep}{@@PARAGRAPH_GAP@@}%
  \setlength{\topsep}{0pt}%
  \setlength{\partopsep}{0pt}%
  \renewcommand{\makelabel}[1]{\makebox[1cm][l]{##1}}%
}}{\end{list}}
\begin{document}
"""

# Times New Roman everywhere it exists: text, quantities (italic), units and
# multi-letter labels (upright), digits and the ordinary ASCII operators.  Only
# the symbols Times New Roman has no glyph for (integral, radical, sigma, ...)
# come from a real maths font, which supplies the sizes and spacing they need.
_FONTS_XE = r"""\usepackage{fontspec}
\usepackage{unicode-math}
\IfFontExistsTF{Times New Roman}{\setmainfont{Times New Roman}}{\setmainfont{TeX Gyre Termes}}
\IfFontExistsTF{TeX Gyre Termes Math}{\setmathfont{TeX Gyre Termes Math}}{%
  \IfFontExistsTF{Cambria Math}{\setmathfont{Cambria Math}}{}}
\IfFontExistsTF{Times New Roman}{%
  \setmathfont{Times New Roman}[range=up/{latin,Latin,greek,Greek,num}]%
  \setmathfont{Times New Roman Italic}[range=it/{latin,Latin,greek,Greek}]%
  \setmathfont{Times New Roman}[range={"002B-"002F,"003A-"003E,"2212}]%
}{}
"""

_FONTS_PDF = r"""\usepackage[T1]{fontenc}
\usepackage{mathptmx}
"""

POSTAMBLE = r"\end{document}" + "\n"


def _preamble(title: str = "", subtitle: str = "", xe: bool = True) -> str:
    """Full preamble; `xe` picks the fontspec route (tectonic/xelatex/lualatex).

    `title` and `subtitle` are accepted for backwards compatibility but are no
    longer typeset: a practice set is the questions and nothing else.
    """
    return (_HEAD
            .replace("@@FONTS@@", _FONTS_XE if xe else _FONTS_PDF)
            .replace("@@DATA@@", DATA_DIR.replace("\\", "/"))
            .replace("@@MEDIA@@", MEDIA_DIR.replace("\\", "/"))
            .replace("@@PARAGRAPH_GAP@@", PARAGRAPH_GAP))

# --------------------------------------------------------------------------------------
# TeX command vocabulary
#
# The PDF rasterises Greek letters and operators, so the extractor rebuilds them
# from Unicode.  Sometimes the following letter run is glued on ("\Deltax"), which
# is an undefined control sequence for a real engine.  TEX_MACROS is the set of
# names we guarantee to be valid, used to split such runs back apart.
# --------------------------------------------------------------------------------------

TEX_MACROS = {
    "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta",
    "theta", "vartheta", "iota", "kappa", "lambda", "mu", "nu", "xi", "pi",
    "varpi", "rho", "varrho", "sigma", "varsigma", "tau", "upsilon", "phi",
    "varphi", "chi", "psi", "omega",
    "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon", "Phi",
    "Psi", "Omega",
    "infty", "partial", "nabla", "cdot", "cdots", "ldots", "times", "div",
    "sqrt", "frac", "dfrac", "tfrac", "vec", "hat", "bar", "widehat", "tilde",
    "overline", "underline", "angle", "circ", "degree", "pm", "mp", "leq",
    "geq", "neq", "approx", "sim", "equiv", "propto", "perp", "parallel",
    "sum", "prod", "int", "oint", "lim", "log", "ln", "exp", "sin", "cos",
    "tan", "sec", "csc", "cot", "arcsin", "arccos", "arctan", "sinh", "cosh",
    "tanh", "mathrm", "mathbf", "mathit", "text", "textbf", "textit",
    "left", "right", "big", "Big", "bigg", "Bigg", "quad", "qquad", "ell",
    "hbar", "prime", "ast", "star", "bullet", "oplus", "otimes", "subset",
    "supset", "cup", "cap", "in", "notin", "forall", "exists", "neg", "land",
    "lor", "to", "rightarrow", "leftarrow", "Rightarrow", "Leftarrow",
    "leftrightarrow", "uparrow", "downarrow", "mid", "cdotp", "colon",
}

# Only Greek-letter macros get glued by the extractor, and only to a short
# identifier fragment.  Enumerating the exact spellings keeps legitimate long
# names such as \includegraphics safe from a naive prefix split.
_GREEK = ("Delta", "Omega", "Theta", "Lambda", "Sigma", "Upsilon", "Phi", "Psi",
          "alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta",
          "eta", "theta", "iota", "kappa", "lambda", "mu", "nu", "xi", "pi",
          "rho", "sigma", "tau", "upsilon", "phi", "varphi", "chi", "psi", "omega")
_TAILS = tuple("xyztrhsvp" + "EVKLMABRFT" + "012")
GLUED_MACROS = {g + t for g in _GREEK for t in _TAILS}
GLUED_MACROS -= TEX_MACROS          # never touch a name that is already valid
RE_GLUED_MACRO = re.compile(r"\\(" + "|".join(sorted(GLUED_MACROS, key=len, reverse=True))
                            + r")(?![A-Za-z])")


def _rebuild_glued(name: str) -> str:
    for root in sorted(_GREEK, key=len, reverse=True):
        if name.startswith(root) and name != root:
            return "\\" + root + " " + name[len(root):]
    return "\\" + name


def split_glued_macros(text: str) -> str:
    """``\\Deltax`` -> ``\\Delta x``; leave every valid name alone."""
    return RE_GLUED_MACRO.sub(lambda m: _rebuild_glued(m.group(1)), text)


RE_IMG = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}")


# --------------------------------------------------------------------------------------
# pieces
# --------------------------------------------------------------------------------------

def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%")


def _paths(title: str, subtitle: str) -> dict:
    return {
        "data": DATA_DIR.replace("\\", "/"),
        "media": MEDIA_DIR.replace("\\", "/"),
        "title": _esc(title),
        "subtitle": _esc(subtitle),
    }


def _engine_is_xe() -> bool:
    """True when we will compile with tectonic/xelatex/lualatex (fontspec route)."""
    engine = find_engine()
    if not engine:
        return True
    base = os.path.basename(engine).lower()
    return not base.startswith("pdftex") and "pdflatex" not in base


RE_IMG_TOKEN = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}")


def center_loose_figures(tex: str) -> str:
    """Centre every figure that is not already in a ``center`` environment.

    Leading stem figures are set in ``center`` by the builder; option figures,
    mid-stem figures and free-response figures otherwise land flush left.  Wrap
    those in ``\\cfig{<img>}`` (defined in the preamble), which cancels the
    surrounding list indentation with ``\\hspace*{-\\@totalleftmargin}`` and
    centres the image in a ``\\makebox[\\textwidth]`` on the full page measure --
    matching ``\\begin{center}`` figures without ending the paragraph or adding
    vertical skip.  Unlike ``\\hfill <img> \\hfill``, it does not rely on
    stretchable glue at the end of a line (which TeX ``\\unskip`` removes,
    leaving the image off-centre), and unlike ``center`` /
    ``{\\centering ...\\par}`` it never breaks the enumerate / option grid.
    """
    out = []
    for line in tex.split("\n"):
        if ("\\includegraphics" in line
                and "\\begin{center}" not in line
                and "&" not in line
                and not line.lstrip().startswith("\\newcommand")):
            line = RE_IMG_TOKEN.sub(
                lambda m: "\\cfig{" + m.group(0) + "}", line)
        out.append(line)
    return "\n".join(out)

#: Vertical space between adjacent paragraphs (both at top level and inside the
#: question / part lists).  Line spacing *within* a paragraph is the class
#: default and is deliberately left untouched.
PARAGRAPH_GAP = "6pt"

#: A literal tab character in a prompt (e.g. between checkbox choices) becomes
#: this horizontal gap in TeX, since TeX would otherwise collapse it to a space.
TAB_SPACE = "2em"

# question list: the number occupies a 1cm column flush with the left margin,
# so the stem starts 1cm in and every wrapped line lines up under it.
ITEMS_BEGIN = (r"\begin{enumerate}[leftmargin=1cm,labelwidth=1cm,labelsep=0pt,"
               r"align=left,itemsep=8pt,parsep=" + PARAGRAPH_GAP + r",topsep=2pt]")


def _items_begin(resume: bool = False, start: int | None = None) -> str:
    """Open the question list.

    ``resume`` continues the counter after a figure that had to be typeset
    *outside* the list, so the numbering still runs 1, 2, 3, ... straight
    through (see ``build_document``).  ``start`` pins the first number
    explicitly, which is what the page planner uses when a list is reopened
    after a figure, a group heading or a page break.
    """
    if start is not None:
        opts = f"start={int(start)},"
    elif resume:
        opts = "resume,"
    else:
        opts = ""
    return (r"\begin{enumerate}[" + opts +
            r"leftmargin=1cm,labelwidth=1cm,labelsep=0pt,"
            r"align=left,itemsep=8pt,parsep=" + PARAGRAPH_GAP + r",topsep=2pt]")


# A figure printed *above* a question opens its stem.  The image has to be set
# on its own line above the item, otherwise the number would land on the
# image's line instead of on the stem line (the rule the user asked us to keep).
RE_LEADING_IMG = re.compile(
    r"^\s*(\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\})\s*\n*\s*")

# Options with figures: label at the stem's text edge, figure column 1cm after
# the option start (same two columns as the text options below).
ITEMS_CHOICE_GRID = (r"\begin{enumerate}[label=(\Alph*),leftmargin=1cm,labelwidth=1cm,"
                     r"labelsep=0pt,align=left,itemindent=0cm,listparindent=0pt,parsep=0pt,"
                     r"itemsep=1pt,topsep=2pt]")

# Short options (each fits on one line) are set in fixed columns, matching the
# printed book: labels at 1 / 5 / 9 / 13 cm from the page text margin and their
# contents 1 cm later.  Inside a question item (which already starts at 1 cm)
# that means label columns 1 cm wide, content columns 3 cm wide, on a 4 cm pitch.
# With five options the first row holds three and the second row the last two.
CHOICE_COL_LABEL = "1cm"
CHOICE_COL_CONTENT = "3cm"
CHOICE_GRID_COLS = ("@{}p{" + CHOICE_COL_LABEL + r"}@{}p{" + CHOICE_COL_CONTENT +
                    r"}@{}p{" + CHOICE_COL_LABEL + r"}@{}p{" + CHOICE_COL_CONTENT +
                    r"}@{}p{" + CHOICE_COL_LABEL + r"}@{}p{" + CHOICE_COL_CONTENT +
                    r"}@{}p{" + CHOICE_COL_LABEL + r"}@{}p{2.9cm}@{}")
# estimated width a content column can hold (narrowest 2.9 cm column minus a
# small safety margin; with 2 cm side margins the item text measure is 16 cm)
CHOICE_GRID_WIDTH_PT = 2.9 * 28.45 - 2.0

# Images as options: the source declares them relative to the option line
# width, which inside the old one-per-line option list was \textwidth - 2cm.
OPTION_LINE_WIDTH_PT = 426.79
#: One row of four image options: label/content columns at 1/2/5/6/9/10/13/14 cm.
IMAGE_GRID_4_COLS = ("@{}m{1cm}@{}m{3cm}@{}m{1cm}@{}m{3cm}@{}"
                     "@{}m{1cm}@{}m{3cm}@{}m{1cm}@{}m{2.9cm}@{}")
#: Two per row: A at 1cm/2cm and B at 9cm/10cm; content columns 7 cm and 6.9 cm.
IMAGE_GRID_2_COLS = "@{}m{1cm}@{}m{7cm}@{}m{1cm}@{}m{6.9cm}@{}"
#: Image content width limits (cm) for the four-across and two-across tiers.
IMAGE_TIER4_MAX_CM = 2.9
IMAGE_TIER2_MAX_CM = 6.9


# Physics convention, and the one the user asked for: a one-letter subscript is
# a quantity and stays italic (v_{x}), anything longer is a label and is
# upright (a_{avg}, P_{AB}, v_{rot,S}).  Digits are upright already.
RE_SUB_GROUP = re.compile(r"_\{([^{}$\\]*)\}")


def upright_subscripts(body: str) -> str:
    def sub(m):
        inner = m.group(1).strip()
        if not inner or "\\" in inner:
            return m.group(0)
        core = inner.replace(" ", "")
        if len(core) <= 1 or core.isdigit():
            return m.group(0)
        return "_{\\mathrm{" + inner + "}}"
    return RE_SUB_GROUP.sub(sub, body)


RE_TRAIL_IMG = re.compile(r"(?:\s*\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\})\s*$")


def _choice_fits_grid(text: str) -> bool:
    """Estimate whether an option's text fits inside one 3 cm content column."""
    return 0.5 * 11.0 * len(_tex_plain(text)) <= CHOICE_GRID_WIDTH_PT


def _choices_grid_latex(choices: list, texts: list) -> str:
    """Short options in fixed columns (4 per row; 5 options become 3 + 2)."""
    items = []
    for i, (c, t) in enumerate(zip(choices, texts)):
        lab = c.get("label") or chr(ord("A") + i)
        items.append((_choice_label(str(lab)), t if t else "~"))
    if len(items) == 5:
        row_groups = [items[:3], items[3:]]
    else:
        row_groups = [items[i:i + 4] for i in range(0, len(items), 4)]
    rows = []
    for group in row_groups:
        cells = []
        for lab, t in group:
            cells.extend([lab, t])
        cells.extend([""] * (8 - len(cells)))
        rows.append(" & ".join(cells))
    body = " \\\\[2pt]\n".join(rows)
    return ("\\begin{tabular}[t]{" + CHOICE_GRID_COLS + "}\n" + body +
            "\n\\end{tabular}")


def _rewrite_opt_img(img: str) -> str:
    """Keep an option figure's physical size inside a fixed-width grid cell.

    The source declares ``width=0.45\\linewidth``; inside a tabular cell
    ``\\linewidth`` is the cell width, which would shrink the image.  Replace it
    with the captured option-line width instead.
    """
    return re.sub(r"(width\s*=\s*[0-9.]+\s*)\\linewidth",
                  lambda m: m.group(1) + "\\qboptline", img)


RE_PURE_OPT_IMG = re.compile(
    r"^\s*(\\includegraphics\s*\[([^\]]*)\]\s*\{[^{}]*\})\s*$")
RE_OPT_IMG_FRAC = re.compile(r"width\s*=\s*([0-9.]+)\s*\\linewidth")


def _choices_figures_latex(choices: list, texts: list) -> str | None:
    """Lay out pure image options in 4-across, 2-across or one-per-line rows.

    Four options share one row when every figure fits the 3 cm content column
    (labels/contents at 1/2/5/6/9/10/13/14 cm).  Otherwise two per row when the
    figures fit a 7 cm column (A at 1/2 cm, B at 9/10 cm; then C/D and a last E
    alone).  Anything larger falls back to the caller's one-per-line list.
    Returns ``None`` when the options are not all plain figure tokens, so mixed
    text/figure options keep their previous layout.
    """
    items = []
    widths = []
    for i, (c, t) in enumerate(zip(choices, texts)):
        m = RE_PURE_OPT_IMG.match(t)
        if not m:
            return None
        frac = RE_OPT_IMG_FRAC.search(m.group(2) or "")
        if not frac:
            return None
        widths.append(float(frac.group(1)) * OPTION_LINE_WIDTH_PT / 28.4528)
        lab = _choice_label(str(c.get("label") or chr(ord("A") + i)))
        items.append((lab, _rewrite_opt_img(m.group(1).strip())))
    widest = max(widths)
    if widest <= IMAGE_TIER4_MAX_CM:
        cols = IMAGE_GRID_4_COLS
        if len(items) == 5:
            groups = [items[:3], items[3:]]
        else:
            groups = [items[j:j + 4] for j in range(0, len(items), 4)]
        pad = 8
    elif widest <= IMAGE_TIER2_MAX_CM:
        cols = IMAGE_GRID_2_COLS
        groups = [items[j:j + 2] for j in range(0, len(items), 2)]
        pad = 4
    else:
        return None
    rows = []
    for group in groups:
        cells = []
        for lab, img in group:
            cells.extend([lab, img])
        cells.extend([""] * (pad - len(cells)))
        rows.append(" & ".join(cells))
    body = " \\\\[4pt]\n".join(rows)
    return ("\\begin{tabular}[t]{" + cols + "}\n" + body +
            "\n\\end{tabular}")


def _choices_latex(choices: list) -> str:
    if not choices:
        return ""
    texts = [tex_safe((c.get("text") or "").strip()) for c in choices]
    # an option whose figure is inlined runs off the line: always use a grid there
    has_img = any("\\includegraphics" in t for t in texts)
    if has_img:
        figs = _choices_figures_latex(choices, texts)
        if figs is not None:
            return figs
        # Mixed text/figure options or figures too wide for two columns: one
        # option per line, figure centred under its label as before.
        # Labels are written by hand so the figure column stays clear of the
        # (A)/(B) markers.
        out = [ITEMS_CHOICE_GRID]
        for lab, t in zip([c.get("label") or "" for c in choices], texts):
            body = RE_TRAIL_IMG.sub("", t).strip()
            img = RE_IMG_TOKEN.search(t)
            marker = f"\\item[{_choice_label(lab)}]"
            cells = body if body else "~"
            if img:
                # \nobreak matters: the label sits in its own paragraph, and without
                # it TeX will happily end a page there, printing "(D)" at the foot of
                # one page and its picture at the head of the next.
                cells += "\\par\\nobreak\\vspace{2pt}" + _rewrite_opt_img(img.group(0))
            out.append("  " + marker + " " + cells)
        out.append("\\end{enumerate}")
        return "\n".join(out)
    if len(texts) >= 2 and all(_choice_fits_grid(t) for t in texts):
        return _choices_grid_latex(choices, texts)
    # Long options: one per line, option label flush with the stem text and the
    # option content 1 cm after the option start.
    out = [r"\begin{enumerate}[label=(\Alph*),leftmargin=1cm,labelwidth=1cm,"
           r"labelsep=0pt,align=left,itemsep=2pt,topsep=2pt]"]
    out += [f"  \\item {t}" if t else "  \\item ~" for t in texts]
    out.append("\\end{enumerate}")
    return "\n".join(out)


def _choice_label(lab: str) -> str:
    """Normalise an option label to the printed form, e.g. ``B`` -> ``(B)``."""
    m = re.search(r"[A-Za-z]", lab or "")
    return f"({m.group(0)})" if m else "(?)"


def _cells_of(c: dict) -> list:
    """The data cells of a table-layout choice: ``text``, ``text2``, ``text3`` ..."""
    out = [(c.get("text") or "").strip()]
    for k in ("text2", "text3", "text4", "text5"):
        if k in c:
            out.append((c.get(k) or "").strip())
    return out


def _tex_plain(s: str) -> str:
    """Rough visible length of a LaTeX fragment (used to size table columns)."""
    s = re.sub(r"\$[^$]*\$", lambda m: m.group(0)[1:-1], s or "")
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)
    s = re.sub(r"[{}\\$]", "", s)
    return s


# The text block is 17.0 cm wide (2.0 cm side margins), and a question item
# sits inside an enumerate whose ``leftmargin`` of 1cm shrinks what a table can
# use.  Both are needed to decide when a table has to fall back to fixed
# paragraph columns instead of hugging its content.
TEXT_WIDTH = 17.0 * 28.4528               # 483.7pt
ITEM_INDENT = 1.0 * 28.45                 # the enumerate leftmargin, in pt


# A table hangs below the stem like just another paragraph line: the printed
# book leaves one normal paragraph gap there and starts the table at the text
# margin.  ``\par`` already supplies the baseline skip of an ordinary line, so
# only a small extra nudge is needed -- the extra white space that a ``center``
# environment (or a blank source line) would add is what made the gap too wide.
TABLE_GAP = "9pt"


def _choices_table_latex(choices: list, headers: list) -> str:
    """Render choices as a small LaTeX table (e.g. Magnitude | Direction).

    Borders: a single vertical rule between the label column and the first data
    column, and a single horizontal rule between the header row and the first
    option row that runs the full width of the table (it also underlines the
    empty top-left cell).  No outer frame, no other rules.

    Short cells are set with ``l`` columns so the table hugs its content, exactly
    as the printed book does.  Only when the columns together would run past the
    right margin -- as in the long "Before P / After P" justification tables --
    does every data column become a fixed-width paragraph column.  Either way
    the table starts at the question text's left edge (it is never centred).
    """
    headers = headers or []
    ncells = max((len(_cells_of(c)) for c in choices), default=2)
    ncol = 1 + max(2, len(headers), ncells)          # label column + data columns

    # Natural-width columns (``l``) are what the printed book uses: the table
    # hugs its content and ``Direction`` sits right after ``Magnitude``.  That is
    # only safe while the whole table fits the text block, so estimate the width
    # of each data column and fall back to fixed-width paragraph columns only
    # when the sum would run past the right margin.
    # 0.5 em per character is a good average for mixed Times text at 11pt
    def _wid(x):
        return 0.5 * 11.0 * len(_tex_plain(x))

    natural = [0.0] * ncol                          # per column, incl. the label one
    natural[0] = 22.0
    for i, h in enumerate(headers):
        if i + 1 < ncol:
            natural[i + 1] = max(natural[i + 1], _wid(str(h)))
    for c in choices:
        for i, x in enumerate(_cells_of(c)):
            if i + 1 < ncol:
                natural[i + 1] = max(natural[i + 1], _wid(x))
    # two \tabcolsep (6pt each) per column keep neighbouring cells apart
    est_total = sum(natural) + 12.0 * ncol
    wide = est_total > TEXT_WIDTH - ITEM_INDENT

    if wide:
        # Fit the data columns into the text block as seen from inside the
        # enumerate item (the ``leftmargin`` shrinks the available width).  Budget
        # for the label column and for two \tabcolsep (6pt each) of padding per
        # column -- forgetting either is what used to push the widest tables past
        # the margin.
        avail = TEXT_WIDTH - ITEM_INDENT - 22.0 - 12.0 * ncol
        each = max(2.0, avail / max(1, ncol - 1) / 28.45)   # cm per data col
        cols = ["l"] + ["p{%.2fcm}" % each] * (ncol - 1)
    else:
        cols = ["l"] * ncol
    # vertical rule only between column 1 and column 2; the outer padding is
    # removed so the table's left edge lines up with the question text.
    spec = "@{}" + cols[0] + "|" + "".join(cols[1:]) + "@{}"

    head_cells = [""] + [tex_safe(str(h)) for h in headers]
    head_cells = (head_cells + [""] * ncol)[:ncol]
    rows = [head_cells]
    for c in choices:
        cells = [f"({c.get('label', '')})"] + [tex_safe(x) for x in _cells_of(c)]
        cells = (cells + [""] * ncol)[:ncol]
        rows.append(cells)

    body_lines = []
    for i, r in enumerate(rows):
        body_lines.append(" & ".join(r) + " \\\\")
        if i == 0:
            # horizontal rule under the header row, spanning every column --
            # including the empty top-left cell of the label column
            body_lines.append("\\cline{1-%d}" % ncol)
    tab = ("\\begin{tabular}{" + spec + "}\n" + "\n".join(body_lines) +
           "\n\\end{tabular}")
    # A table hangs below the stem like just another paragraph line: the printed
    # book leaves one normal paragraph gap there and starts the table at the text
    # margin.  It stays flush left with the question text in both the natural-
    # width and the fixed-column case -- option tables are never centred.
    return ("\\par\\nobreak\\vspace{%s}\n\\noindent " % TABLE_GAP + tab +
            "\n\\par\\vspace{2pt}")


# --------------------------------------------------------------------------------------
# TeX hardening
#
# A handful of questions could not be recovered perfectly from the PDF and end up
# with cascaded scripts such as ``v^{0}^{t}^{cos}``.  KaTeX tolerates that, but a
# real TeX engine aborts with "Double superscript" and the whole export dies.
# We give every later group an empty base so the run still compiles.
# --------------------------------------------------------------------------------------

RE_DSUP_BRACE = re.compile(r"(\^\{[^{}]*\})(?=\s*\^\{)")
RE_DSUB_BRACE = re.compile(r"(\_\{[^{}]*\})(?=\s*\_\{)")
RE_DSUP_BARE = re.compile(r"(\^\{[^{}]*\}|\^\w)(?=\s*\^[^{\s])")
RE_DSUB_BARE = re.compile(r"(\_\{[^{}]*\}|\_\w)(?=\s*\_[^{\s])")


# ``v^{0}^{t}^{cos}`` -> ``v^{0 t cos}``; a real engine refuses the original.
RE_CAS_SUP = re.compile(r"\^\{([^{}]*)\}\s*\^\{([^{}]*)\}")
RE_CAS_SUB = re.compile(r"_\{([^{}]*)\}\s*_\{([^{}]*)\}")

# ``\mathrm{g}_{E} ^{\mathrm{g}}_{E}`` -- the same script marker used twice in a
# row with no base in between ("Double subscript" for TeX).  Only a *repeat* is
# rewritten, so a healthy ``v_{0}^{2}`` is never touched.
RE_REPEAT_SUB = re.compile(r"_\{[^{}]*\}\s*_")
RE_REPEAT_SUP = re.compile(r"\^\{[^{}]*\}\s*\^")


def _read_group(body: str, start: int) -> tuple[str, int] | None:
    """Read a balanced ``{...}`` beginning at ``start``."""
    if start >= len(body) or body[start] != "{":
        return None
    depth = 0
    for i in range(start, len(body)):
        if body[i] == "{":
            depth += 1
        elif body[i] == "}":
            depth -= 1
            if depth == 0:
                return body[start + 1:i], i + 1
    return None


def _fold_repeat(text: str, marker: str) -> str:
    """Collect a run of repeated sub/superscripts into one group."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == marker:
            grp = _read_group(text, i + 1)
            if grp is not None:
                pieces = [grp[0]]
                j = grp[1]
                while True:
                    k = j
                    while k < n and text[k] in " \t":
                        k += 1
                    if k < n and text[k] == marker:
                        nxt = _read_group(text, k + 1)
                        if nxt is not None:
                            pieces.append(nxt[0])
                            j = nxt[1]
                            continue
                    break
                if len(pieces) > 1:
                    out.append(marker + "{" + " ".join(p for p in pieces if p) + "}")
                else:
                    out.append(text[i:j])
                i = j
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def collapse_alternating(text: str) -> str:
    for marker in ("^", "_"):
        for _ in range(8):
            new = _fold_repeat(text, marker)
            if new == text:
                break
            text = new
    return text


# ``\frac{3}{Evaluate the $\int}`` -- the PDF put a paragraph of prose inside a
# fraction slot.  Whatever the extractor produced, an unbalanced group must never
# reach the engine, so brace it up as a last resort.
# TeX allows one ^ and one _ per base.  A formula rebuilt from a badly stacked
# PDF slice can carry several of each; every extra one is demoted to a plain
# group so the run still compiles (it is a garbled slice either way).
def demote_extra_scripts(text: str) -> str:
    out = []
    i = 0
    n = len(text)
    seen_sup = False
    seen_sub = False
    while i < n:
        ch = text[i]
        if ch in "_^":
            grp = _read_group(text, i + 1)
            if grp is not None:
                already = seen_sup if ch == "^" else seen_sub
                if ch == "^":
                    seen_sup = True
                else:
                    seen_sub = True
                if already:
                    out.append("{" + grp[0] + "}")
                else:
                    out.append(ch + "{" + grp[0] + "}")
                i = grp[1]
                continue
        if ch == "\\":
            m = re.match(r"\\[A-Za-z]+", text[i:])
            if m:
                out.append(m.group(0))
                # a new command is a new base ("\cos^{\theta}")
                seen_sup = seen_sub = False
                i += m.end()
                continue
        if ch in ")]}":
            seen_sup = seen_sub = False
        elif ch.isalnum() or ch in "([{":
            # A fresh base starts a fresh pair.  Without this, the second
            # subscripted quantity in one run -- ``v_{1} - (-v_{0})`` -- looks
            # like a second subscript on ``v`` and loses its ``_``, which prints
            # "v0" instead of v with a subscript 0.  Consecutive markers with no
            # base in between (``x_{a}_{b}``) still get demoted.
            seen_sup = seen_sub = False
        out.append(ch)
        i += 1
    return "".join(out)


def balance_braces(text: str) -> str:
    """Make a maths run brace-balanced so the engine can still typeset it.

    A ``\\frac{3}{Evaluate the $\\int} \\omega(t) 1 dt`` slice from the book ends
    up with a stray ``}``; dropping unmatched closers is enough to recover it.
    """
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
    if depth > 0:
        return text + "}" * depth
    if depth < 0:                       # more closers than openers: drop the extras
        out = []
        depth = 0
        for ch in text:
            if ch == "{":
                depth += 1
                out.append(ch)
            elif ch == "}":
                if depth > 0:
                    depth -= 1
                    out.append(ch)
                # else: stray closer, drop it
            else:
                out.append(ch)
        return "".join(out)
    return text


def collapse_script_runs(text: str) -> str:
    """Merge ``_{E} ^{g}_{E}`` -- the *same* marker twice in one run -- into a
    single exponent.  A healthy ``v_{0}^{2}`` uses each marker once and is left
    untouched, and a leading base character also disqualifies the run."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] not in "_^" or (i and text[i - 1] not in " \t"):
            out.append(text[i])
            i += 1
            continue
        run = []
        j = i
        while j < n and text[j] in "_^":
            grp = _read_group(text, j + 1)
            if grp is None:
                break
            run.append((text[j], grp[0]))
            j = grp[1]
            while j < n and text[j] in " \t":
                j += 1
        marks = [m for m, _ in run]
        if len(run) >= 2 and len(marks) != len(set(marks)):
            pieces = [v for _, v in run if v]
            out.append("^{" + " ".join(pieces) + "}")
            i = j
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


RE_MATH_SPAN = re.compile(r"\$([^$]*)\$")


RE_MATH_DOLLAR = re.compile(r"\$")


# An ordinary space is invisible in maths, so a unit that the PDF printed next
# to a number ("4 m/s 45°") would come out glued ("4 m/s45°").  Promote the
# space to an explicit one on both sides of an upright unit.
RE_SPACE_BEFORE_UNIT = re.compile(r"(?<=[0-9)\]}])\s+(?=\\mathrm\{)")
RE_UNIT_BEFORE_NUM = re.compile(
    r"(\\mathrm\{[^{}]*\}(?:\s*\^\{[^{}]*\})?)(?<!\\)[ \t]+(?=[0-9(])")


def _space_units(body: str) -> str:
    body = RE_SPACE_BEFORE_UNIT.sub(r"\\ ", body)
    return RE_UNIT_BEFORE_NUM.sub(r"\1\\ ", body)


def _safe_math_body(body: str) -> str:
    body = RE_MATH_DOLLAR.sub(" ", body)   # an inner $ would close the run early
    body = split_glued_macros(body)
    body = collapse_alternating(body)
    body = collapse_script_runs(body)
    body = upright_subscripts(body)
    body = demote_extra_scripts(body)
    body = balance_braces(body)
    body = _space_units(body)
    body = re.sub(r"\s{2,}", " ", body)
    return body.strip()


# a maths run that opens but never closes (the PDF swallowed the delimiter)
RE_OPEN_MATH = re.compile(r"\$([^$\n]*)$")


def _scan_math(text: str) -> list:
    """Split into ('text'|'math', body) pieces, honouring the delimiters found."""
    pieces = []
    buf = []
    i = 0
    in_math = False
    while i < len(text):
        if text[i] == "$":
            if in_math:
                pieces.append(("math", "".join(buf)))
                buf = []
                in_math = False
            else:
                if buf:
                    pieces.append(("text", "".join(buf)))
                    buf = []
                in_math = True
            i += 1
            continue
        if in_math and text[i] == "$":
            i += 1
            continue
        buf.append(text[i])
        i += 1
    pieces.append(("math" if in_math else "text", "".join(buf)))
    return pieces


# A bare % comments out the rest of the line in TeX, swallowing any punctuation
# and text that follows it (e.g. "90% of Earth's radius." printed as just "90").
# Escape it in both prose and maths before the delimiters are scanned.
RE_RAW_PERCENT = re.compile(r"(?<!\\)%")

# The source uses blank lines both for real paragraph breaks and for the line
# breaks around a formula that PDF extraction turned into its own text box.
# A ``$...$`` run carrying a trailing , / ; / : is inline -- part of the
# surrounding sentence -- so the blank lines around it must collapse to a space
# rather than start new paragraphs (which made the HTML preview show one
# paragraph while the PDF broke the sentence across lines).
RE_PARA_BREAK = re.compile(r"\n{2,}")
RE_INLINE_MATH_END = re.compile(r"\$[^$]*\$[,;:]$")
RE_INLINE_MATH_START = re.compile(r"\$[^$]*\$[,;:]")


def _fix_inline_breaks(text: str) -> str:
    """Collapse paragraph breaks that split an inline formula from its sentence."""
    def repl(m):
        pre = text[:m.start()].rstrip()
        post = text[m.end():].lstrip()
        if RE_INLINE_MATH_END.search(pre) or RE_INLINE_MATH_START.match(post):
            return " "
        return m.group(0)
    return RE_PARA_BREAK.sub(repl, text)


def tex_safe(text: str) -> str:
    """Make a math snippet survive a strict TeX engine.

    Delimiters are located first, then every maths body is hardened on its own so
    ordinary prose is never rewritten.  When the delimiter count is odd the
    original book slice lost a ``$`` somewhere; the safest recovery is to treat
    the whole field as one maths run and let ``balance_braces`` close it up.
    """
    if not text:
        return text
    text = RE_RAW_PERCENT.sub(r"\\%", text)
    text = _fix_inline_breaks(text)
    if text.count("$") % 2:
        return "$" + _safe_math_body(text.replace("$", " ")) + "$"
    out = []
    for kind, body in _scan_math(text):
        if kind == "math":
            out.append("$" + _safe_math_body(body) + "$")
        else:
            # a stray brace in prose is a maths leftover; it would otherwise close
            # the enclosing environment.  Braces belonging to a command argument
            # (\includegraphics{...}) are left alone.
            prose = _drop_stray_braces(body)
            if "\t" in prose:
                # TeX treats a tab as ordinary whitespace and collapses it; turn
                # it into a real horizontal gap so tab-separated items (checkbox
                # choices, etc.) keep their separation in the PDF.
                prose = prose.replace("\t", "\\hspace{" + TAB_SPACE + "}")
            out.append(prose)
    return _tighten_punct("".join(out))


# ``$ ... $ ,`` -- a space (or even the delimiter boundary) between a closing
# maths delimiter and its punctuation is a legal line-break point in TeX, so the
# comma can end up alone on the next line.  Drop any space and forbid the break:
# punctuation must hug the formula before it.
RE_PUNCT_AFTER_MATH = re.compile(r"(\$)\s*([,.;:!?\)\]])")


def _tighten_punct(text: str) -> str:
    """Glue closing punctuation to the maths run it follows."""
    prev = None
    while prev != text:
        prev = text
        text = RE_PUNCT_AFTER_MATH.sub(r"\1\\nobreak\2", text)
    return text


# ``\command{...}`` -- the braces here are structural, everything else is noise
RE_CMD_ARGS = re.compile(r"\\[A-Za-z]+\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}")


def _drop_stray_braces(text: str) -> str:
    keep = []
    out = []
    i = 0
    while i < len(text):
        m = RE_CMD_ARGS.match(text, i)
        if m:
            out.append(m.group(0))
            i = m.end()
            continue
        ch = text[i]
        if ch in "{}":
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)
    for _ in range(6):
        new = RE_CAS_SUP.sub(r"^{\1 \2}", out)
        new = RE_CAS_SUB.sub(r"_{\1 \2}", new)
        if new == out:
            break
        out = new
    for _ in range(6):
        new = RE_DSUP_BRACE.sub(r"\1\\,{}", out)
        new = RE_DSUB_BRACE.sub(r"\1\\,{}", new)
        new = RE_DSUP_BARE.sub(r"\1\\,{}", new)
        new = RE_DSUB_BARE.sub(r"\1\\,{}", new)
        if new == out:
            break
        out = new
    return out


def stem_table_latex(spec: dict) -> str:
    """A data table that belongs to the stem rather than to the options.

    The book prints these with a full grid -- a box, a rule under the header and
    a rule between every pair of rows -- so that is what this draws.  Cells are
    centred, and each one goes through ``tex_safe`` because they are maths.
    """
    headers = spec.get("headers") or []
    rows = spec.get("rows") or []
    ncol = max([len(headers)] + [len(r) for r in rows] or [1])
    if ncol < 1:
        return ""

    spec_cols = "|" + "|".join("c" * ncol) + "|"
    body = ["\\hline"]
    if headers:
        cells = [tex_safe(str(h)) for h in headers] + [""] * (ncol - len(headers))
        body.append(" & ".join(cells[:ncol]) + " \\\\")
        body.append("\\hline")
    for row in rows:
        cells = [tex_safe(str(c)) for c in row] + [""] * (ncol - len(row))
        body.append(" & ".join(cells[:ncol]) + " \\\\")
        body.append("\\hline")
    return ("\\begin{center}\n\\begin{tabular}{" + spec_cols + "}\n"
            + "\n".join(body) + "\n\\end{tabular}\n\\end{center}")


def group_title(q: dict) -> str:
    """The bold heading a bound question group prints above its shared stem.

    Stored explicitly when present; otherwise derived from the source numbers so
    older data still gets a sensible label.
    """
    title = (q.get("group_title") or "").strip()
    if title:
        return title
    numbers = q.get("group_numbers") or []
    if len(numbers) >= 2:
        return f"Questions {numbers[0]}-{numbers[-1]}"
    return "Questions"


def merge_group_member(q: dict) -> dict:
    """One member of a bound group selected on its own.

    With no group on the page there is no heading, but the shared main stem still
    has to appear.  It runs straight into the sub-question -- one paragraph, no
    blank line between the two -- and any leading figure is lifted above the item
    the way a normal leading figure is.
    """
    lead_stem = (q.get("group_stem") or "").strip()
    sub_stem = (q.get("stem") or "").strip()
    figures = []
    match = RE_LEADING_IMG.match(lead_stem)
    if match:
        figures.append(match.group(1).strip())
        lead_stem = lead_stem[match.end():].strip()
    match = RE_LEADING_IMG.match(sub_stem)
    if match:
        figures.append(match.group(1).strip())
        sub_stem = sub_stem[match.end():].strip()
    text = " ".join(part for part in (lead_stem, sub_stem) if part)
    merged = dict(q)
    merged["stem"] = "\n\n".join(figures + [text]) if figures else text
    spec = q.get("group_stem_table") or {}
    if spec:
        merged["stem_table"] = spec
    else:
        merged.pop("stem_table", None)
    return merged



#: Part-label shapes: "(a)" for a top-level part (stored as a bare letter "a"),
#: "i." for a roman sub-item, "1." for a numbered item, and a bold "Part A"
#: heading for the newer Part A/B style.  Sub-items carry the parent in the
#: label string ("c i", "Part B i") so the payload stays flat.  A legacy "a."
#: letter-dot label is normalised to "(a)" as well, so both styles print alike.
_RE_PART_HEAD = re.compile(r"^Part\s+[A-Z]$")
_RE_PART_SUB = re.compile(r"^Part\s+([A-Z])\s+([ivx]+)$")
_RE_LETTERDOT = re.compile(r"^([a-z])\.$")
_RE_LETTERDOT_SUB = re.compile(r"^([a-z])\.\s+([ivx]+)$")
_RE_SUB = re.compile(r"^([a-z])\s+([ivx]+)$")
_RE_NUM = re.compile(r"^[0-9]+$")
#: Marks where a part-level table (``part["table"]``) sits inside the prompt.
FRQ_TABLE_TOKEN = "[[TABLE]]"


def _frq_part_kind(label: str):
    """Return (kind, display) for a part label in the source's own style."""
    label = (label or "").strip()
    if _RE_PART_HEAD.fullmatch(label):
        return "part", label
    match = _RE_PART_SUB.fullmatch(label)
    if match:
        return "sub", match.group(2)
    match = _RE_LETTERDOT.fullmatch(label)
    if match:
        # Legacy "a." form: normalise to the bracketed-letter "(a)" style.
        return "letter", "(" + match.group(1) + ")"
    match = _RE_LETTERDOT_SUB.fullmatch(label)
    if match:
        return "sub", match.group(2)
    match = _RE_SUB.fullmatch(label)
    if match:
        return "sub", match.group(2)
    if _RE_NUM.fullmatch(label):
        return "num", label
    return "letter", "(" + label + ")"


def _frq_label_text(label: str) -> str:
    """Label as it reads in the answer/solution block: (a), (c)(i), Part A."""
    kind, display = _frq_part_kind(label)
    if kind == "part":
        return display
    if kind == "sub":
        tokens = (label or "").strip().split()
        if tokens[0] == "Part":
            return "Part %s(%s)" % (tokens[1], display)
        return "(%s)(%s)" % (tokens[0].rstrip("."), display)
    if kind == "num":
        return "(" + display + ")"
    if kind == "letterdot":
        return "(" + display.rstrip(".") + ")"
    return display


def _frq_allow_breaks(text: str) -> str:
    """Let option lists joined with ``\\quad`` wrap instead of running past the margin."""
    pieces = re.split(r"(\$[^$]*\$)", text)
    for i in range(0, len(pieces), 2):
        pieces[i] = pieces[i].replace("\\quad", "\\quad\\penalty0\\hspace{0pt plus 1em}")
    return "".join(pieces)


def _frq_text_with_table(raw: str, spec: dict) -> str:
    """Hardened prompt text with every ``[[TABLE]]`` replaced by the table."""
    raw = (raw or "").strip()
    if not raw:
        return ""
    if FRQ_TABLE_TOKEN not in raw:
        return _frq_allow_breaks(tex_safe(raw))
    chunks = raw.split(FRQ_TABLE_TOKEN)
    pieces = []
    for index, chunk in enumerate(chunks):
        chunk = chunk.strip("\n")
        if chunk.strip():
            pieces.append(_frq_allow_breaks(tex_safe(chunk)))
        if index < len(chunks) - 1 and spec:
            pieces.append(stem_table_latex(spec))
    return "\n\n".join(pieces)


def _frq_label_markup(label: str):
    """(kind, label text as it sits in the part's 1cm label column)."""
    kind, display = _frq_part_kind(label)
    if kind == "part":
        # A "Part A" heading is wider than 1cm and stands alone on its line.
        return kind, f"\\rlap{{\\textbf{{{display}}}}}"
    if kind in ("sub", "num"):
        return kind, f"{display}."
    return kind, display


def _frq_part_tree(parts: list) -> list:
    """Group each roman sub-item under the top-level part it belongs to."""
    roots: list = []
    for part in parts:
        label = str(part.get("label") or "").strip()
        kind, _ = _frq_part_kind(label)
        if kind == "sub" and roots:
            roots[-1][1].append((part, []))
        else:
            roots.append((part, []))
    return roots


def _frq_nodes_latex(nodes: list, out: list) -> list:
    for part, children in nodes:
        label = str(part.get("label") or "").strip()
        spec = part.get("table") or {}
        pre_raw = str(part.get("pre") or "").strip()
        prompt_raw = str(part.get("prompt") or "").strip()
        pre = _frq_text_with_table(pre_raw, spec)
        if pre:
            # Material printed ahead of the label sits at the enclosing level's
            # text indent, not at this part's deeper label column.
            out.append("")
            out.append(pre)
            out.append("")
        prompt = _frq_text_with_table(prompt_raw, spec)
        if spec and FRQ_TABLE_TOKEN not in pre_raw + prompt_raw:
            table = stem_table_latex(spec)
            prompt = (prompt + "\n\n" + table).strip() if prompt else table
        kind, markup = _frq_label_markup(label)
        out.append("\\begin{frqpart}")
        if kind == "part":
            # The heading stands on its own line; its text begins beneath it at
            # the next 1cm column, like any other level's text.
            out.append(f"\\item[{markup}]\\mbox{{}}")
            if prompt:
                out.append("")
                out.append(prompt)
        elif prompt:
            out.append(f"\\item[{markup}] {prompt}")
        else:
            # A bare parent label keeps its line even without a sentence.
            out.append(f"\\item[{markup}]\\mbox{{}}")
        if children:
            _frq_nodes_latex(children, out)
        out.append("\\end{frqpart}")
    return out


def frq_parts_latex(q: dict, show_answer: bool = False,
                    show_solution: bool = False) -> list:
    """Free-response parts: the (a)/(b)/(c) prompts and their answers.

    Labels keep the source's own form: plain "(a)" for a top-level part,
    a nested "i." for a roman sub-item, plain "1." for a numbered item and
    a bold "Part A" heading on its own line.  Every level's label takes a 1cm
    column: wrapped lines and later paragraphs of its prompt line up under the
    first line of that text, and a child item's label starts where its parent's
    text starts.  Material printed before a part's label goes in
    ``part["pre"]``; a table that belongs to the part goes in ``part["table"]``
    and is placed wherever the prompt has ``[[TABLE]]``.
    Returning a list of lines lets ``question_body`` slot them in exactly
    where options would go.
    """
    parts = q.get("frq_parts") or []
    if not parts:
        return []
    out: list = []
    _frq_nodes_latex(_frq_part_tree(parts), out)
    if show_answer:
        bits = []
        for part in parts:
            answer = tex_safe((part.get("answer") or "").strip())
            if answer:
                bits.append(f"{_frq_label_text(str(part.get('label') or ''))} {answer}")
        if bits:
            out.append("\\textbf{Answer:} " + " ".join(bits))
    if show_solution:
        solutions = [
            (_frq_label_text(str(part.get("label") or "")),
             tex_safe((part.get("solution") or "").strip()))
            for part in parts if (part.get("solution") or "").strip()
        ]
        if solutions:
            out.append("\\paragraph*{Solution.}")
            for label, solution in solutions:
                out.append(f"\\textbf{{{label}}}\\ {solution}")
    return out


def question_body(q: dict, show_answer: bool = False, show_solution: bool = False,
                  indent_choices: bool = True) -> str:
    """LaTeX snippet for a single question."""
    lines = []
    stem = tex_safe((q.get("stem") or "").strip())
    choices = q.get("choices") or []
    parts = q.get("frq_parts") or []
    is_table = (q.get("choice_layout") == "table"
                and bool(choices) and all("text2" in c for c in choices))
    if stem:
        lines.append(stem)
        # A table supplies its own leading (``\par\vspace{2pt}``); an extra
        # paragraph break on top of that is what made the stem->table gap too
        # wide, so only ordinary choices get the blank line.
        if not is_table:
            lines.append("")
    # A stem table printed after the text hangs below it like another paragraph.
    spec = q.get("stem_table") or {}
    if stem and spec and spec.get("position") == "after":
        lines.append(stem_table_latex(spec))
        lines.append("")
    if parts:
        # A free-response question is its parts, not a list of options.
        lines.extend(frq_parts_latex(q, show_answer, show_solution))
        lines.append("")
        return "\n".join(lines)
    if choices:
        if is_table:
            lines.append(_choices_table_latex(choices, q.get("table_headers") or []))
        elif indent_choices:
            lines.append(_choices_latex(choices))
        else:
            for c in choices:
                txt = tex_safe((c.get("text") or "").strip())
                lines.append(f"\\textbf{{({c.get('label','')})}}\\ {txt}\\\\[2pt]")
        lines.append("")
    if show_answer and q.get("answer"):
        lines.append(tex_safe(f"\\textbf{{Answer: {q['answer']}}}"))
        lines.append("")
    if show_solution and (q.get("solution") or "").strip():
        lines.append("\\paragraph*{Solution.} " + tex_safe(q["solution"].strip()))
        lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# paper layout: blocks, page planning
#
# A paper is a sequence of blocks: a single question or a bound group of
# sub-questions that share one main stem.  Free-response questions are set
# alone on their own page(s); multiple-choice blocks flow on and are kept
# together (a stem and its figure are never split across a page boundary).
#
# When a page has room left over that the next multiple-choice question cannot
# use, a later multiple-choice question that *does* fit is pulled up into that
# gap.  Height measurement and the greedy packing live here; they are used by
# the PDF export so the compose list can be synced with what was printed.
# --------------------------------------------------------------------------------------

#: Vertical slack kept free at the foot of every page when packing, in TeX pt.
#: The measured box heights match the real list spacing to a couple of points;
#: this keeps a planned page from tipping over into an unintended break.
PAGE_SAFETY = 4.0


def is_frq_question(q: dict) -> bool:
    """True for a free-response question (parts present, or flagged as frq)."""
    return bool(q.get("frq_parts")) or q.get("qtype") == "frq"


def ordered_questions(questions: list, group_by_topic: bool = True) -> list:
    """Order questions the way the paper prints them.

    Grouping only fixes the order; with no printed headings the numbering has to
    run straight through from 1, so there is a single list either way.
    """
    if not group_by_topic:
        return list(questions)
    groups: dict = {}
    order: list = []
    for q in questions:
        key = (q.get("unit", 0), q.get("topic", ""), q.get("topic_title", ""))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(q)
    ordered: list = []
    for key in sorted(order):
        ordered.extend(sorted(groups[key], key=lambda x: x.get("number", 0)))
    return ordered


def make_blocks(ordered: list) -> list:
    """Group the ordered questions into top-level blocks.

    A bound group is one block: its shared heading/stem is printed once and its
    selected members follow, in source order.  A lone selected member is a
    single block whose stems are merged (no heading).
    """
    blocks: list = []
    seen: set = set()
    for q in ordered:
        group_id = (q.get("group_id") or "").strip()
        if group_id:
            if group_id in seen:
                continue
            seen.add(group_id)
            members = [m for m in ordered
                       if (m.get("group_id") or "").strip() == group_id]
            members.sort(key=lambda x: x.get("number", 0))
            if len(members) == 1:
                blocks.append({"kind": "single", "merged": True, "lead": members[0],
                               "members": [members[0]],
                               "frq": is_frq_question(members[0]),
                               "samepage": False})
            else:
                blocks.append({"kind": "group", "merged": False, "lead": q,
                               "members": members,
                               "frq": any(is_frq_question(m) for m in members),
                               "samepage": False})
        else:
            blocks.append({"kind": "single", "merged": False, "lead": q,
                           "members": [q], "frq": is_frq_question(q),
                           "samepage": False})
    return blocks


class _BlockEmitter:
    """Typesets blocks into ``out`` (document body lines).

    ``start_number`` pins the first item number; every reopened list is given
    an explicit ``start=`` so numbering survives page breaks, leading figures
    and group headings without relying on enumitem's ``resume`` (whose state is
    local to a group).
    """

    def __init__(self, out: list, show_answer: bool = False,
                 show_solution: bool = False, start_number: int = 1):
        self.out = out
        self.show_answer = show_answer
        self.show_solution = show_solution
        self.list_open = False
        self.next_number = start_number

    # -- low level list handling -------------------------------------------------
    def close_list(self) -> None:
        if self.list_open:
            self.out.append("\\end{enumerate}\n")
            self.list_open = False

    def open_list(self) -> None:
        self.out.append(_items_begin(start=self.next_number) + "\n")
        self.list_open = True

    def page_break(self) -> None:
        self.close_list()
        self.out.append("\\qbpagebreak\n")

    def close(self) -> None:
        self.close_list()

    # -- pieces ------------------------------------------------------------------
    @staticmethod
    def _unbreakable(body: str) -> str:
        """Forbid page breaks between the paragraphs of an unbreakable item.

        ``\\samepage`` only raises the interline penalties inside a paragraph;
        the glue between two paragraphs is still a legal break point, so a
        multi-paragraph stem could split there.  An explicit ``\\nopagebreak``
        after every paragraph break closes that gap.
        """
        return body.rstrip().replace("\n\n", "\n\n\\nopagebreak[4]\n")

    def emit_item(self, q: dict, keep: bool = False) -> None:
        """Emit one numbered item.

        ``keep`` keeps the item (and a leading figure/table when there is one)
        on one page.
        """
        stem = q.get("stem") or ""
        m = RE_LEADING_IMG.match(stem)
        # A stem table printed before the text opens the question the same way a
        # leading figure does: on its own line above the item, so the number
        # still sits on the first line of the text.
        spec = q.get("stem_table") or {}
        table_first = bool(stem) and spec.get("position") == "before"
        leading = bool(m or table_first)
        if leading:
            self.close_list()
            # Both sit centred on the text measure, as the book sets them; the
            # number still opens the first line of the text below.
            if m:
                self.out.append("\\begin{center}" + m.group(1).strip() + "\\end{center}\n")
            if table_first:
                self.out.append(stem_table_latex(spec) + "\n")
            if keep:
                # Keep a leading figure/table with its question, but do not wrap
                # the *whole* leading block in a ``\samepage`` group: that group
                # would also contain the enumerate's end penalty, which would
                # forbid a page break before the next block (chaining all blocks
                # onto one overflowing page).  An explicit infinite penalty here
                # only ties the figure to the item below it.
                self.out.append("\\nopagebreak[4]\n")
            q2 = dict(q)
            q2["stem"] = stem[m.end():] if m else stem
            body = question_body(q2, self.show_answer, self.show_solution)
            if keep:
                body = self._unbreakable(body)
        else:
            body = question_body(q, self.show_answer, self.show_solution)
            if keep:
                body = self._unbreakable(body)
        if not self.list_open:
            self.open_list()
        if keep:
            self.out.append("  \\item {\\samepage\n" + body + "\n\\par}\n")
        else:
            self.out.append("  \\item " + body.replace("\n", "\n  "))
        self.next_number += 1

    def emit_group_header(self, lead: dict) -> None:
        """Heading and shared main stem of a bound group (printed once)."""
        self.close_list()
        self.out.append("\\textbf{" + tex_safe(group_title(lead)) + "}\\par\\vspace{4pt}\n")
        stem = (lead.get("group_stem") or "").strip()
        spec = lead.get("group_stem_table") or {}
        if stem:
            m = RE_LEADING_IMG.match(stem)
            if m:
                self.out.append("\\begin{center}" + m.group(1).strip() + "\\end{center}\n")
                stem = stem[m.end():]
            if spec.get("position") == "before":
                self.out.append(stem_table_latex(spec) + "\n")
            self.out.append(tex_safe(stem) + "\n\n")
            if spec.get("position") == "after":
                self.out.append(stem_table_latex(spec) + "\n")
        elif spec:
            self.out.append(stem_table_latex(spec) + "\n")

    def emit_block(self, block: dict) -> None:
        keep = bool(block.get("samepage"))
        if block.get("kind") == "group":
            self.emit_group_header(block["lead"])
            for member in block["members"]:
                self.emit_item(member, keep=keep)
            return
        q = merge_group_member(block["lead"]) if block.get("merged") else block["lead"]
        self.emit_item(q, keep=keep)


def _block_fragment(block: dict, show_answer: bool = False,
                    show_solution: bool = False) -> str:
    """Standalone LaTeX for one block, used to measure its height."""
    lines: list = []
    emitter = _BlockEmitter(lines, show_answer, show_solution)
    emitter.emit_block(block)
    emitter.close()
    return center_loose_figures("\n".join(lines))


def build_document(questions: list, title: str = "AP Physics C: Mechanics Practice Set",
                   subtitle: str = "", show_answer: bool = False, show_solution: bool = False,
                   group_by_topic: bool = True, instructions: str = "",
                   page_plan: dict | None = None) -> str:
    out = [_preamble(title, subtitle, xe=_engine_is_xe())]
    if instructions:
        out.append(instructions + "\n")

    if page_plan is not None:
        blocks = page_plan["blocks"]
    else:
        blocks = make_blocks(ordered_questions(questions, group_by_topic))

    emitter = _BlockEmitter(out, show_answer, show_solution)
    previous = None
    for block in blocks:
        # A free-response question starts a new page and, being alone on its
        # page(s), is followed by one as well.
        if previous is not None and (previous.get("frq") or block.get("frq")):
            emitter.page_break()
        emitter.emit_block(block)
        previous = block
    emitter.close()

    out.append(POSTAMBLE)
    return center_loose_figures("\n".join(out))


def _measure_blocks(blocks: list, show_answer: bool, show_solution: bool,
                    instructions: str) -> dict:
    """Compile a probe document that reports each MCQ block's height in pt.

    Returns ``{"ok": bool, "reason": str, "log": str, "textheight": float,
    "instr": float, "heights": {block_index: float}}``.  A block that cannot be
    measured simply stays out of ``heights`` and is treated as unsplittable
    only when it is known to fit.
    """
    lines = [_preamble("measure", "", xe=_engine_is_xe())]
    lines.append("\\newwrite\\qbout\n\\immediate\\openout\\qbout=qbheights.txt\n")
    lines.append("\\immediate\\write\\qbout{DIMS \\the\\textheight}\n")
    if instructions and instructions.strip():
        lines.append("\\setbox0=\\vbox{\\hsize=\\textwidth " + instructions + "\n\\par}\n")
        lines.append("\\immediate\\write\\qbout{INSTR \\the\\dimexpr\\ht0+\\dp0\\relax}\n")
    for i, block in enumerate(blocks):
        if block.get("frq"):
            continue
        frag = _block_fragment(block, show_answer, show_solution)
        lines.append("\\setbox0=\\vbox{\\hsize=\\textwidth " + frag + "\n\\par}\n")
        lines.append("\\immediate\\write\\qbout{H " + str(i) +
                     " \\the\\dimexpr\\ht0+\\dp0\\relax}\n")
    lines.append("\\immediate\\closeout\\qbout\n")
    lines.append("x\n" + POSTAMBLE)
    tmp = tempfile.mkdtemp(prefix="qbmeasure-")
    res = compile_pdf("\n".join(lines), workdir=tmp, jobname="measure")
    out = {"ok": True, "reason": "ok", "log": res.get("log", ""),
           "textheight": None, "instr": 0.0, "heights": {}}
    if not res.get("ok"):
        out.update(ok=False, reason=res.get("reason", "compile"))
        return out
    path = os.path.join(tmp, "qbheights.txt")
    if not os.path.exists(path):
        out.update(ok=False, reason="no-measurements")
        return out

    def _pt(token: str) -> float:
        return float(token[:-2] if token.endswith("pt") else token)

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.split()
            if not parts:
                continue
            try:
                if parts[0] == "DIMS":
                    out["textheight"] = _pt(parts[1])
                elif parts[0] == "INSTR":
                    out["instr"] = _pt(parts[1])
                elif parts[0] == "H":
                    out["heights"][int(parts[1])] = _pt(parts[2])
            except (ValueError, IndexError):
                continue
    if not out["textheight"]:
        out.update(ok=False, reason="no-measurements")
    return out


def _plan_run(run: list, heights: dict, capacity: float, first_capacity: float):
    """Greedy page filling for one contiguous run of MCQ block indices.

    Whenever the next block does not fit in the remaining space of the current
    page, the first later block in the run that *does* fit is pulled forward
    into that gap (and recorded as a move).  FRQs never occur in a run.

    A page is only ever filled to ``capacity - PAGE_SAFETY``: the bottom margin
    of a packed page has to stay at its normal size (the same visual margin as
    the top), never be eaten into by a question pulled up to fill the gap.

    Returns ``(ordered_block_indices, moves)`` where each move is
    ``{"block": moved_index, "before": blocker_index}``.
    """
    remaining = list(run)
    ordered: list = []
    moves: list = []
    cap = first_capacity
    used = 0.0
    page_started = False
    while remaining:
        b = remaining[0]
        hb = heights.get(b, float("inf"))
        if not page_started:
            if hb <= cap - PAGE_SAFETY:
                ordered.append(b)
                remaining.pop(0)
                used = hb
                page_started = True
                continue
            if cap < capacity:
                # The first page has instructions on it; start a clean page
                # rather than squeezing a block that does not fit below them.
                cap = capacity
                continue
            # A block taller than a whole page: print it on its own page and
            # let TeX break it naturally.
            ordered.append(b)
            remaining.pop(0)
            cap = capacity
            used = 0.0
            page_started = False
            continue
        if used + hb <= cap - PAGE_SAFETY:
            ordered.append(b)
            remaining.pop(0)
            used += hb
            continue
        slack = cap - PAGE_SAFETY - used
        fit_at = None
        for j in range(1, len(remaining)):
            if heights.get(remaining[j], float("inf")) <= slack:
                fit_at = j
                break
        if fit_at is not None:
            moved = remaining.pop(fit_at)
            ordered.append(moved)
            used += heights.get(moved, 0.0)
            moves.append({"block": moved, "before": b})
            continue
        # No later block fits either: close this page.
        cap = capacity
        used = 0.0
        page_started = False
    return ordered, moves


def plan_paper(questions: list, title: str = "", subtitle: str = "",
               show_answer: bool = False, show_solution: bool = False,
               group_by_topic: bool = True, instructions: str = "") -> dict:
    """Measure the blocks and decide the printed order for PDF export.

    Returns ``{"ok": True, "plan": {...}}`` or ``{"ok": False, "reason": ...,
    "log": ...}`` with ``plan = {"blocks": [...], "order_ids": [...],
    "moves": [...]}``.  ``blocks`` is the reordered list (each block carries
    ``samepage`` when it fits on a page and can be kept unbreakable);
    ``order_ids`` is every question id in printed order; ``moves`` lists the
    multiple-choice blocks pulled forward, each with the block they jumped
    ahead of.
    """
    ordered = ordered_questions(questions, group_by_topic)
    blocks = make_blocks(ordered)
    if not blocks:
        return {"ok": True, "plan": {"blocks": [], "order_ids": [], "moves": []}}
    meas = _measure_blocks(blocks, show_answer, show_solution, instructions)
    if not meas["ok"]:
        return {"ok": False, "reason": meas.get("reason", "compile"),
                "log": meas.get("log", "")}
    heights = meas["heights"]
    capacity = float(meas["textheight"])
    # First page also carries the optional instructions block.
    first_capacity = capacity - float(meas.get("instr") or 0.0)
    if first_capacity < capacity * 0.25:
        first_capacity = capacity * 0.25

    # Split the block sequence into FRQ blocks (fixed in place, each on its own
    # page) and the MCQ runs between them.
    final_indices: list = []
    moves: list = []
    i = 0
    first_run = True
    while i < len(blocks):
        if blocks[i].get("frq"):
            final_indices.append(i)
            i += 1
            first_run = True  # whatever follows starts on a fresh page
            continue
        run: list = []
        while i < len(blocks) and not blocks[i].get("frq"):
            run.append(i)
            i += 1
        starts_document = first_run and not final_indices
        page1 = first_capacity if starts_document else capacity
        run_order, run_moves = _plan_run(run, heights, capacity, page1)
        final_indices.extend(run_order)
        moves.extend(run_moves)
        first_run = False

    # A block that fits on a page can be kept whole; one taller than a page is
    # left breakable so its content flows instead of overflowing.
    for idx in final_indices:
        block = blocks[idx]
        h = heights.get(idx)
        block["samepage"] = bool(not block.get("frq") and h is not None
                                 and h <= capacity - PAGE_SAFETY)

    final_blocks = [blocks[idx] for idx in final_indices]
    block_rank = {idx: pos + 1 for pos, idx in enumerate(final_indices)}

    def block_ids(block: dict) -> list:
        if block.get("kind") == "group":
            return [m.get("id", "") for m in block["members"]]
        return [block["lead"].get("id", "")]

    def primary_id(block: dict) -> str:
        ids = block_ids(block)
        return ids[0] if ids else ""

    order_ids: list = []
    for block in final_blocks:
        order_ids.extend(block_ids(block))

    move_payload = []
    for mv in moves:
        moved_block = blocks[mv["block"]]
        move_payload.append({
            "id": primary_id(moved_block),
            "ids": block_ids(moved_block),
            "before": primary_id(blocks[mv["before"]]),
            "before_ids": block_ids(blocks[mv["before"]]),
            "from": block_rank.get(mv["block"]),  # filled below with original rank
            "to": block_rank.get(mv["block"]),
        })
    # Report positions relative to the pre-adjustment printed order.
    original_rank = {}
    rank = 0
    for idx, block in enumerate(blocks):
        rank += 1
        original_rank[idx] = rank
    for mv, payload in zip(moves, move_payload):
        payload["from"] = original_rank.get(mv["block"], 0)
        payload["to"] = block_rank.get(mv["block"], 0)

    return {"ok": True, "plan": {
        "blocks": final_blocks,
        "order_ids": order_ids,
        "moves": move_payload,
    }}


def question_tex(q: dict, show_answer: bool = True, show_solution: bool = True) -> str:
    """A standalone, compilable document for one question (used by the preview pane)."""
    head = _preamble(q.get("id", "Question"), "", xe=_engine_is_xe())
    body = question_body(q, show_answer, show_solution)
    return center_loose_figures(head + body + POSTAMBLE)


def used_media(questions: list) -> list:
    """Absolute paths of every figure referenced by the given questions."""
    found = []
    for q in questions:
        text = (q.get("stem") or "") + " " + " ".join(
            (c.get("text") or "") for c in (q.get("choices") or []))
        text += " " + (q.get("group_stem") or "")
        for part in q.get("frq_parts") or []:
            text += " " + (part.get("prompt") or "") + " " + (part.get("solution") or "")
        if (q.get("solution") or ""):
            text += " " + q["solution"]
        for rel in RE_IMG.findall(text):
            rel = rel.strip()
            cand = os.path.join(ROOT, rel) if not os.path.isabs(rel) else rel
            if os.path.exists(cand):
                found.append(cand)
    return found


# --------------------------------------------------------------------------------------
# compilation
# --------------------------------------------------------------------------------------

def find_engine() -> str | None:
    for name in ENGINES:
        if shutil.which(name):
            return name
    # a vendored tectonic (tools/) that was downloaded for local development
    local = os.path.join(ROOT, "tools", "tectonic.exe")
    if os.path.exists(local):
        return local
    local = os.path.join(ROOT, "tools", "tectonic")
    if os.path.exists(local):
        return local
    return None


def compile_pdf(tex_source: str, workdir: str | None = None, jobname: str = "document") -> dict:
    """Write `tex_source` to a temp dir and run a TeX engine on it.

    Returns {"ok": bool, "pdf": path|None, "log": str, "engine": str, "reason": str}.

    ``reason`` says *why* it did not produce a PDF, because the two cases are not
    the same thing to a teacher: ``ok`` False with ``reason`` "no-engine" means
    the tool is missing and the source was never looked at, while "compile" means
    the engine ran and rejected the LaTeX.  Reporting both as a syntax error is
    what made a perfectly good question look broken on an install without TeX.
    """
    engine = find_engine()
    if not engine:
        return {
            "ok": False, "pdf": None, "engine": None, "reason": "no-engine",
            "log": ("No TeX engine found. Install one of: " + ", ".join(ENGINES) +
                    "\nRecommended: tectonic (https://tectonic-typesetting.github.io/). "
                    "Place tectonic.exe in ./tools/ or put it on your PATH."),
        }
    tmp = workdir or tempfile.mkdtemp(prefix="qbank-")
    os.makedirs(tmp, exist_ok=True)
    tex_path = os.path.join(tmp, jobname + ".tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex_source)

    cmd = [engine, "--outdir", tmp, tex_path] if os.path.basename(engine).startswith("tectonic") \
        else [engine, "-interaction=nonstopmode", "-halt-on-error",
              "-output-directory", tmp, tex_path]
    try:
        proc = subprocess.run(cmd, cwd=tmp, capture_output=True, timeout=300,
                              text=True, errors="replace")
    except FileNotFoundError:
        return {"ok": False, "pdf": None, "engine": engine, "reason": "missing-binary",
                "log": "the engine binary could not be started (missing, or missing a DLL it needs)"}
    except OSError as exc:
        return {"ok": False, "pdf": None, "engine": engine, "reason": "missing-binary",
                "log": f"the engine binary could not be started: {exc}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "pdf": None, "engine": engine, "reason": "timeout",
                "log": "compilation timed out"}

    pdf_path = os.path.join(tmp, jobname + ".pdf")
    log = (proc.stdout or "") + (proc.stderr or "")
    # Keep the whole log (capped) -- tectonic reports genuine errors well before
    # the trailing font warnings, so a tail-only view hides them.
    if len(log) > 40000:
        log = log[:6000] + "\n... (truncated) ...\n" + log[-14000:]
    if os.path.exists(pdf_path):
        return {"ok": True, "pdf": pdf_path, "engine": os.path.basename(engine),
                "reason": "ok", "log": log}
    return {"ok": False, "pdf": None, "engine": os.path.basename(engine),
            "reason": "compile", "log": log}
