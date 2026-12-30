"""Multiple-choice option layout in the printed paper.

* option tables are flush left with the question text (never centred);
* short options sit in fixed columns: labels at 1 / 5 / 9 / 13 cm and their
  contents 1 cm later, with five options split 3 + 2 over two rows;
* long options are one per line, label at the stem text edge and content 1 cm
  after the option start.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import latex  # noqa: E402


def choices(*texts: str) -> list[dict]:
    return [{"label": chr(ord("A") + i), "text": t} for i, t in enumerate(texts)]


class ShortChoiceGridTest(unittest.TestCase):
    def test_four_short_options_are_in_one_fixed_column_row(self) -> None:
        tex = latex._choices_latex(choices("2 N", "4 N", "6 N", "8 N"))
        self.assertIn("\\begin{tabular}[t]{" + latex.CHOICE_GRID_COLS + "}", tex)
        self.assertIn("(A) & 2 N & (B) & 4 N & (C) & 6 N & (D) & 8 N", tex)
        self.assertNotIn("enumerate*", tex)

    def test_five_short_options_split_three_plus_two(self) -> None:
        tex = latex._choices_latex(choices("1 m/s", "2 m/s", "3 m/s", "4 m/s", "5 m/s"))
        rows = [ln for ln in tex.splitlines()
                if ln.startswith("(")]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].count("&"), 7)
        self.assertEqual(rows[1].count("&"), 7)
        self.assertIn("(A) & 1 m/s & (B) & 2 m/s & (C) & 3 m/s &", rows[0])
        self.assertIn("(D) & 4 m/s & (E) & 5 m/s", rows[1])

    def test_the_grid_column_spec_pins_the_requested_positions(self) -> None:
        # item already starts at 1 cm: label column 1 cm -> content at 2 cm;
        # each next label 4 cm later -> 5, 9, 13 cm; contents at 6, 10, 14 cm.
        self.assertIn("@{}p{1cm}@{}p{3cm}@{}p{1cm}@{}p{3cm}", latex.CHOICE_GRID_COLS)
        self.assertIn("@{}p{1cm}@{}p{3cm}@{}p{1cm}@{}p{3cm}", latex.CHOICE_GRID_COLS)
        self.assertTrue(latex.CHOICE_GRID_COLS.endswith("@{}p{1cm}@{}p{3.3cm}@{}"))


class LongChoiceTest(unittest.TestCase):
    def test_long_options_are_one_per_line_at_the_stem_edge(self) -> None:
        long_text = "A long option that certainly does not fit in a 3 cm column, no way."
        tex = latex._choices_latex(choices(long_text, long_text, long_text, long_text))
        self.assertIn("leftmargin=1cm,labelwidth=1cm,labelsep=0pt,align=left", tex)
        self.assertIn("\\begin{enumerate}", tex)
        self.assertNotIn("\\begin{tabular}", tex)

    def test_option_figures_use_the_same_label_and_content_columns(self) -> None:
        tex = latex._choices_latex(choices(
            "text\\includegraphics[width=0.3\\linewidth]{media/a.png}"))
        self.assertIn(latex.ITEMS_CHOICE_GRID, tex)
        self.assertIn("leftmargin=1cm,labelwidth=1cm,labelsep=0pt,align=left",
                      latex.ITEMS_CHOICE_GRID)


class OptionTableTest(unittest.TestCase):
    def table(self) -> str:
        ch = [
            {"label": "A", "text": "Yes", "text2": "Up"},
            {"label": "B", "text": "No", "text2": "Down"},
        ]
        return latex._choices_table_latex(ch, ["Magnitude", "Direction"])

    def test_the_table_is_flush_left_with_the_question_text(self) -> None:
        tex = self.table()
        self.assertIn("\\noindent \\begin{tabular}", tex)
        self.assertNotIn("\\centering", tex)
        self.assertNotIn("\\begin{center}", tex)

    def test_no_outer_tabcolsep_shifts_the_left_edge(self) -> None:
        self.assertIn("@{}l|", self.table())

    def test_the_table_still_has_its_header_rule(self) -> None:
        self.assertIn("\\cline{1-3}", self.table())


class QuestionBodyIntegrationTest(unittest.TestCase):
    def test_short_choices_appear_in_the_question_body_as_a_grid(self) -> None:
        q = {
            "id": "T-1", "qtype": "mcq", "stem": "Pick one.",
            "choices": choices("2 N", "4 N", "6 N", "8 N"),
            "answer": "A", "solution": "", "frq_parts": [],
        }
        body = latex.question_body(q, False, False)
        self.assertIn("\\begin{tabular}[t]{", body)
        self.assertIn("(A) & 2 N", body)


if __name__ == "__main__":
    unittest.main()
