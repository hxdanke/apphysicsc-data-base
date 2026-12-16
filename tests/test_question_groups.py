"""Bound question groups and free-response structure.

Some Practice Questions come bound: several sub-questions share one main stem
(and its figure or table).  Selecting one has to bring the shared material into
the paper exactly once, with the sub-questions numbered on their own; selecting
both must not print the main stem twice.

A free-response question has no options.  Its structure is the list of parts,
each with a prompt, an answer and a worked solution.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import latex  # noqa: E402


def question(**overrides) -> dict:
    q = {
        "id": "T-1", "unit": 4, "unit_title": "U", "topic": "4.2", "topic_title": "T",
        "number": 1, "qtype": "mcq",
        "stem": "Stem.", "choices": [], "answer": "", "solution": "",
        "images": [], "difficulty": "", "tags": [], "layout": "inline",
        "needs_review": False,
    }
    q.update(overrides)
    return q


SHARED = "Cart X collides with cart Y, which was initially at rest."
TABLE = {
    "position": "before",
    "headers": ["Scenario", "Final velocity of X", "Final velocity of Y"],
    "rows": [["1", "0", "$v_{Y1}$"], ["2", "$v_{X2}$", "$v_{Y2}$"]],
}


def group_member(number: int, stem: str, **overrides) -> dict:
    return question(
        id=f"AP1-U4-4.2-PQ{number}", number=number, stem=stem,
        group_id="G-AP1-U4-4.2-PQ24-25",
        group_title="Questions 24-25",
        group_numbers=[24, 25],
        group_members=["AP1-U4-4.2-PQ24", "AP1-U4-4.2-PQ25"],
        group_stem=SHARED,
        group_stem_table=TABLE,
        **overrides,
    )


class BoundGroupTest(unittest.TestCase):
    def test_the_heading_and_main_stem_are_printed_once_for_both(self) -> None:
        q24 = group_member(24, "Sub-question 24?")
        q25 = group_member(25, "Sub-question 25?")
        tex = latex.build_document([q24, q25])
        self.assertEqual(tex.count("Questions 24-25"), 1)
        self.assertEqual(tex.count("Cart X collides"), 1)
        self.assertEqual(tex.count("Scenario & Final velocity"), 1)
        self.assertEqual(tex.count("Sub-question 24?"), 1)
        self.assertEqual(tex.count("Sub-question 25?"), 1)

    def test_the_heading_is_bold_and_comes_first(self) -> None:
        q24 = group_member(24, "Sub-question 24?")
        q25 = group_member(25, "Sub-question 25?")
        tex = latex.build_document([q24, q25])
        head = tex.index("\\textbf{Questions 24-25}")
        self.assertLess(head, tex.index("Cart X collides"))
        self.assertLess(head, tex.index("Scenario & Final velocity"))
        self.assertLess(tex.index("Scenario & Final velocity"), tex.index("Sub-question 24?"))

    def test_a_single_selected_member_has_no_heading_and_joins_the_stems(self) -> None:
        tex = latex.build_document([group_member(25, "Sub-question 25?")])
        self.assertNotIn("Questions 24-25", tex)
        self.assertIn(SHARED, tex)
        self.assertIn("Sub-question 25?", tex)
        # The main stem and the sub-question form one paragraph: no blank line.
        self.assertIn(SHARED + " Sub-question 25?", tex)
        self.assertNotIn("Sub-question 24?", tex)

    def test_a_manual_reorder_keeps_the_group_in_source_order(self) -> None:
        q24 = group_member(24, "Sub-question 24?")
        q25 = group_member(25, "Sub-question 25?")
        tex = latex.build_document([q25, q24], group_by_topic=False)
        self.assertLess(tex.index("Sub-question 24?"), tex.index("Sub-question 25?"))

    def test_a_leading_figure_in_the_main_stem_is_centred(self) -> None:
        q = group_member(24, "Sub-question 24?")
        q["group_stem"] = "\\includegraphics[width=0.5\\linewidth]{media/x.png}\n\n" + SHARED
        tex = latex.build_document([q])
        self.assertIn("\\begin{center}\\includegraphics", tex)
        self.assertLess(tex.index("\\begin{center}\\includegraphics"), tex.index(SHARED))


class FreeResponseTest(unittest.TestCase):
    def frq(self, **overrides) -> dict:
        return question(
            id="AP1-U4-4.2-PQ41", qtype="frq", choices=[], answer="",
            stem="A figure and some material.",
            frq_parts=[
                {"label": "a", "prompt": "Were the carts released at t = 0?",
                 "answer": "No.", "solution": "No. The momentum is non-zero at t = 0."},
                {"label": "b", "prompt": "Calculate the force.",
                 "answer": "0.06 N", "solution": "F = 0.06 N."},
            ],
            **overrides,
        )

    def test_the_parts_are_the_question_structure(self) -> None:
        tex = latex.build_document([self.frq()])
        self.assertIn("(a)", tex)
        self.assertIn("Were the carts released at t = 0?", tex)
        self.assertIn("(b)", tex)
        self.assertIn("Calculate the force.", tex)

    def test_answers_and_solutions_are_opt_in(self) -> None:
        hidden = latex.build_document([self.frq()])
        self.assertNotIn("\\textbf{Answer:}", hidden)
        self.assertNotIn("\\paragraph*{Solution.}", hidden)
        shown = latex.build_document([self.frq()], show_answer=True, show_solution=True)
        self.assertIn("\\textbf{Answer:}", shown)
        self.assertIn("0.06 N", shown)
        self.assertIn("\\paragraph*{Solution.}", shown)

    def test_an_frq_does_not_get_an_mcq_answer_box(self) -> None:
        tex = latex.build_document([self.frq()], show_answer=True)
        self.assertNotIn("Answer: A", tex)

    def test_frq_parts_latex_is_empty_without_parts(self) -> None:
        self.assertEqual(latex.frq_parts_latex(question()), [])


class GroupTitleTest(unittest.TestCase):
    def test_stored_title_wins(self) -> None:
        self.assertEqual(latex.group_title({"group_title": "Questions 4-5"}), "Questions 4-5")

    def test_numbers_build_the_title(self) -> None:
        self.assertEqual(latex.group_title({"group_numbers": [24, 25]}), "Questions 24-25")


if __name__ == "__main__":
    unittest.main()
