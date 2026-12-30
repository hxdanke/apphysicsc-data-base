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
\usepackage[left=0.72in,right=0.72in,top=0.70in,bottom=0.80in]{geometry}
\usepackage{amsmath}
\usepackage{graphicx}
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
\newcommand{\fig}[2][0.5]{\begin{center}\includegraphics[width=#1\linewidth]{#2}\end{center}}
% Centre a loose figure on the full page text measure, cancelling any list
% indentation (enumerate / frqpart) so it lands under \begin{center} figures.
\makeatletter
\newcommand{\cfig}[1]{\hspace*{-\@totalleftmargin}\makebox[\textwidth]{#1}}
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
                and not line.lstrip().startswith("\\newcommand")):
            line = RE_IMG_TOKEN.sub(
                lambda m: "\\cfig{" + m.group(0) + "}", line)
        out.append(line)
    return "\n".join(out)

# choices that fit on one line are set inline, just like in the printed book
INLINE_CHOICE_MAX = 34

#: Vertical space between adjacent paragraphs (both at top level and inside the
#: question / part lists).  Line spacing *within* a paragraph is the class
#: default and is deliberately left untouched.
PARAGRAPH_GAP = "12pt"

# question list: the number occupies a 1cm column flush with the left margin,
# so the stem starts 1cm in and every wrapped line lines up under it.
ITEMS_BEGIN = (r"\begin{enumerate}[leftmargin=1cm,labelwidth=1cm,labelsep=0pt,"
               r"align=left,itemsep=8pt,parsep=" + PARAGRAPH_GAP + r",topsep=2pt]")


def _items_begin(resume: bool = False) -> str:
    """Open the question list.

    ``resume`` continues the counter after a figure that had to be typeset
    *outside* the list, so the numbering still runs 1, 2, 3, ... straight
    through (see ``build_document``).
    """
    opts = "resume," if resume else ""
    return (r"\begin{enumerate}[" + opts +
            r"leftmargin=1cm,labelwidth=1cm,labelsep=0pt,"
            r"align=left,itemsep=8pt,parsep=" + PARAGRAPH_GAP + r",topsep=2pt]")


# A figure printed *above* a question opens its stem.  The image has to be set
# on its own line above the item, otherwise the number would land on the
# image's line instead of on the stem line (the rule the user asked us to keep).
RE_LEADING_IMG = re.compile(
    r"^\s*(\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\})\s*\n*\s*")

# option text is one logical column; a figure that belongs to an option sits in
# a second column (2in) so it does not push the paragraph spacing around
ITEMS_CHOICE_GRID = (r"\begin{enumerate}[label=(\Alph*),labelwidth=1.35em,labelsep=0.45em,"
                     r"leftmargin=1.85em,itemindent=0cm,listparindent=0pt,parsep=0pt,"
                     r"itemsep=1pt,topsep=2pt]")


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


def _choices_latex(choices: list) -> str:
    if not choices:
        return ""
    texts = [tex_safe((c.get("text") or "").strip()) for c in choices]
    # an option whose figure is inlined runs off the line: always use a grid there
    has_img = any("\\includegraphics" in t for t in texts)
    inline = (not has_img and len(texts) >= 2
              and all(len(t) <= INLINE_CHOICE_MAX for t in texts))
    if inline:
        out = ["\\begin{enumerate*}[label=(\\Alph*),itemjoin=\\quad,after=\\strut]"]
        out += [f"  \\item {t}" if t else "  \\item ~" for t in texts]
        out.append("\\end{enumerate*}")
        return "\n".join(out)
    if has_img:
        # option text in one column with its figure right underneath, so a tall
        # image cannot leave a gap after the last option.  Labels are written by
        # hand so the figure column stays clear of the (A)/(B) markers.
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
                cells += "\\par\\nobreak\\vspace{2pt}" + img.group(0)
            out.append("  " + marker + " " + cells)
        out.append("\\end{enumerate}")
        return "\n".join(out)
    out = ["\\begin{enumerate}[label=(\\Alph*),itemsep=2pt,topsep=2pt,leftmargin=2.4em]"]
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


# The text block is A4 (595.3pt) minus the two 0.72in margins, and a question
# item sits inside an enumerate whose ``leftmargin`` of 1cm shrinks what a table
# can use.  Both are needed to decide when a table has to fall back to fixed
# paragraph columns instead of hugging its content.
TEXT_WIDTH = 595.3 - 2 * 0.72 * 72        # 491.6pt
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
    does every data column become a fixed-width paragraph column and the table
    get centred.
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
    # vertical rule only between column 1 and column 2
    spec = cols[0] + "|" + "".join(cols[1:])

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
    # margin.  Only a genuinely over-wide table is centred, and since ``center``
    # brings its own \topsep on top of our nudge, that extra space is cancelled
    # back out so both kinds of table sit the same distance below the stem.
    if wide:
        return ("\\par\\nobreak\\vspace{%s}\\vspace{-10pt}\n\\begin{center}\n"
                % TABLE_GAP + tab + "\n\\end{center}\\vspace{2pt}")
    # Centre short tables too, on the text measure, without the extra vertical
    # skip a ``center`` environment would add above the nudge.
    return ("\\par\\nobreak\\vspace{%s}\n{\\centering " % TABLE_GAP + tab
            + "\\par}\\vspace{2pt}")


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
            out.append(_drop_stray_braces(body))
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


def build_document(questions: list, title: str = "AP Physics C: Mechanics Practice Set",
                   subtitle: str = "", show_answer: bool = False, show_solution: bool = False,
                   group_by_topic: bool = True, instructions: str = "") -> str:
    out = [_preamble(title, subtitle, xe=_engine_is_xe())]
    if instructions:
        out.append(instructions + "\n")

    # grouping only fixes the order; with no printed headings the numbering has
    # to run straight through from 1, so there is a single list either way
    if group_by_topic:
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
    else:
        ordered = list(questions)

    list_open = False
    opened_before = False

    # A question whose stem opens with a figure gets that figure set on its own
    # line *above* the item; the list is closed for the figure and resumed
    # afterwards, so the number stays on the first line of the stem.
    def emit_item(q: dict) -> None:
        nonlocal list_open, opened_before
        stem = q.get("stem") or ""
        m = RE_LEADING_IMG.match(stem)
        # A stem table printed before the text opens the question the same way a
        # leading figure does: on its own line above the item, so the number
        # still sits on the first line of the text.
        spec = q.get("stem_table") or {}
        table_first = bool(stem) and spec.get("position") == "before"
        if m or table_first:
            if list_open:
                out.append("\\end{enumerate}\n")
                list_open = False
            # Both sit centred on the text measure, as the book sets them; the
            # number still opens the first line of the text below.
            if m:
                out.append("\\begin{center}" + m.group(1).strip() + "\\end{center}\n")
            if table_first:
                out.append(stem_table_latex(spec) + "\n")
            q2 = dict(q)
            q2["stem"] = stem[m.end():] if m else stem
            body = question_body(q2, show_answer, show_solution)
        else:
            body = question_body(q, show_answer, show_solution)
        if not list_open:
            out.append(_items_begin(resume=opened_before) + "\n")
            list_open = True
            opened_before = True
        out.append("  \\item " + body.replace("\n", "\n  "))

    # A bound question group shares one main stem (and its figures or table).
    # The heading and the main stem are set once, above the sub-questions; each
    # sub-question is then numbered on its own, so selecting both members never
    # prints the shared material twice.
    def emit_group_header(lead: dict) -> None:
        nonlocal list_open
        if list_open:
            out.append("\\end{enumerate}\n")
            list_open = False
        out.append("\\textbf{" + tex_safe(group_title(lead)) + "}\\par\\vspace{4pt}\n")
        stem = (lead.get("group_stem") or "").strip()
        spec = lead.get("group_stem_table") or {}
        if stem:
            m = RE_LEADING_IMG.match(stem)
            if m:
                out.append("\\begin{center}" + m.group(1).strip() + "\\end{center}\n")
                stem = stem[m.end():]
            if spec.get("position") == "before":
                out.append(stem_table_latex(spec) + "\n")
            out.append(tex_safe(stem) + "\n\n")
            if spec.get("position") == "after":
                out.append(stem_table_latex(spec) + "\n")
        elif spec:
            out.append(stem_table_latex(spec) + "\n")

    rendered_groups: set = set()
    for q in ordered:
        group_id = (q.get("group_id") or "").strip()
        if group_id:
            if group_id in rendered_groups:
                continue
            rendered_groups.add(group_id)
            # Collect every selected member so the group stays together and the
            # sub-questions keep their source order even after a manual reorder.
            members = [m for m in ordered
                       if (m.get("group_id") or "").strip() == group_id]
            members.sort(key=lambda x: x.get("number", 0))
            if len(members) == 1:
                # Sole member on the page: no heading, but the shared main stem
                # still prints, joined to the sub-question without a break.
                emit_item(merge_group_member(members[0]))
            else:
                emit_group_header(q)
                for member in members:
                    emit_item(member)
            continue
        emit_item(q)
    if list_open:
        out.append("\\end{enumerate}\n")

    out.append(POSTAMBLE)
    return center_loose_figures("\n".join(out))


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
