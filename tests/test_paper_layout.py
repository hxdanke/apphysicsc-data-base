"""Paper layout rules for PDF export.

Free-response questions start on their own page.  Multiple-choice questions are
packed: when the next question does not fit in what is left of the page, a
later question that does fit is pulled forward, and the compose list is synced
with that printed order (the plan is sent back with the PDF).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import latex  # noqa: E402


def mcq(number: int, **overrides) -> dict:
    q = {
        "id": f"AP1-U1-1.1-Q{number}", "unit": 1, "unit_title": "U",
        "topic": "1.1", "topic_title": "T", "number": number, "qtype": "mcq",
        "stem": f"Question {number}?", "choices": [], "answer": "",
        "solution": "", "images": [], "difficulty": "", "tags": [],
        "layout": "inline", "needs_review": False,
    }
    q.update(overrides)
    return q


def frq(number: int, **overrides) -> dict:
    q = mcq(number, **overrides)
    q.update(
        id=f"AP1-U4-4.2-PQ{number}", qtype="frq", choices=[],
        stem="A free-response question.",
        frq_parts=[
            {"label": "a", "prompt": "Explain.", "answer": "Because.",
             "solution": "It follows."},
        ],
    )
    return q


class FreeResponsePageBreakTest(unittest.TestCase):
    def test_each_frq_starts_a_new_page_and_is_followed_by_one(self) -> None:
        tex = latex.build_document(
            [mcq(1), frq(2), frq(3), mcq(4)],
            show_answer=False, show_solution=False, group_by_topic=False)
        body = tex.split("\\begin{document}", 1)[1]
        self.assertEqual(body.count("\\qbpagebreak\n"), 3)

    def test_a_lone_frq_does_not_open_with_a_break(self) -> None:
        tex = latex.build_document([frq(1)], group_by_topic=False)
        body = tex.split("\\begin{document}", 1)[1]
        self.assertEqual(body.count("\\qbpagebreak\n"), 0)

    def test_two_mcqs_are_never_split_by_a_page_break(self) -> None:
        tex = latex.build_document([mcq(1), mcq(2)], group_by_topic=False)
        body = tex.split("\\begin{document}", 1)[1]
        self.assertEqual(body.count("\\qbpagebreak\n"), 0)


class PackingTest(unittest.TestCase):
    def test_a_later_question_that_fits_is_pulled_into_the_gap(self) -> None:
        order, moves = latex._plan_run(
            [0, 1, 2, 3, 4],
            {0: 500.0, 1: 300.0, 2: 100.0, 3: 250.0, 4: 50.0},
            capacity=700.0, first_capacity=700.0)
        # Page 1: 0, then 1 does not fit (slack 200): 2 (100) is pulled up,
        # then 4 (50) is pulled up; page 2: 1, 3.
        self.assertEqual(order, [0, 2, 4, 1, 3])
        self.assertEqual(moves, [{"block": 2, "before": 1}, {"block": 4, "before": 1}])

    def test_nothing_moves_when_no_later_question_fits(self) -> None:
        order, moves = latex._plan_run(
            [0, 1, 2],
            {0: 600.0, 1: 300.0, 2: 200.0},
            capacity=700.0, first_capacity=700.0)
        self.assertEqual(order, [0, 1, 2])
        self.assertEqual(moves, [])

    def test_the_first_page_carries_the_instructions_block(self) -> None:
        order, moves = latex._plan_run(
            [0, 1],
            {0: 500.0, 1: 300.0},
            capacity=700.0, first_capacity=450.0)
        # 0 does not fit under the instructions, so both go on a fresh page.
        self.assertEqual(order, [0, 1])
        self.assertEqual(moves, [])

    def test_pulling_a_question_up_leaves_the_bottom_margin_intact(self) -> None:
        # Capacity 700 with the 4pt safety reserve: after 600pt used only 96pt
        # remain, so a 97pt later question must not be squeezed into the gap.
        order, moves = latex._plan_run(
            [0, 1, 2],
            {0: 600.0, 1: 150.0, 2: 97.0},
            capacity=700.0, first_capacity=700.0)
        self.assertEqual(order, [0, 1, 2])
        self.assertEqual(moves, [])


class LeadingFigureGroupingTest(unittest.TestCase):
    def test_a_leading_figure_is_not_wrapped_together_with_the_list(self) -> None:
        q = mcq(1, stem="\\includegraphics[width=0.3\\linewidth]{media/a.png}\n\nA stem.")
        blocks = latex.make_blocks([q])
        blocks[0]["samepage"] = True
        tex = latex.build_document([q], show_answer=False, show_solution=False,
                                   group_by_topic=False,
                                   page_plan={"blocks": blocks})
        body = tex.split("\\begin{document}", 1)[1]
        # The figure stays tied to its item by an infinite penalty, not by an
        # enclosing samepage group (which used to chain all following blocks
        # onto one overflowing page and leave page 1 blank).
        self.assertIn("\\nopagebreak[4]", body)
        self.assertNotIn("{\\samepage\n\\begin{center}", body)
        self.assertIn("{\\samepage", body)


class PlanPaperTest(unittest.TestCase):
    def _plan(self, questions, heights, capacity=700.0):
        fake = {"ok": True, "reason": "ok", "log": "", "textheight": capacity,
                "instr": 0.0, "heights": heights}
        with patch.object(latex, "_measure_blocks", return_value=fake):
            return latex.plan_paper(questions, show_answer=False,
                                    show_solution=False, group_by_topic=False)

    def test_plan_reorders_questions_and_reports_who_moved(self) -> None:
        qs = [mcq(i) for i in range(1, 6)]
        res = self._plan(qs, {0: 500.0, 1: 300.0, 2: 100.0, 3: 250.0, 4: 50.0})
        self.assertTrue(res["ok"])
        plan = res["plan"]
        self.assertEqual(plan["order_ids"],
                         ["AP1-U1-1.1-Q1", "AP1-U1-1.1-Q3", "AP1-U1-1.1-Q5",
                          "AP1-U1-1.1-Q2", "AP1-U1-1.1-Q4"])
        moves = [(m["id"], m["before"]) for m in plan["moves"]]
        self.assertEqual(moves, [("AP1-U1-1.1-Q3", "AP1-U1-1.1-Q2"),
                                 ("AP1-U1-1.1-Q5", "AP1-U1-1.1-Q2")])
        self.assertTrue(all(b["samepage"] for b in plan["blocks"]))

    def test_frqs_are_never_moved_and_mcq_moves_do_not_cross_them(self) -> None:
        qs = [mcq(1), frq(9), mcq(2), mcq(3)]
        res = self._plan(qs, {0: 500.0, 1: 300.0, 2: 100.0})
        plan = res["plan"]
        self.assertEqual(plan["order_ids"],
                         ["AP1-U1-1.1-Q1", "AP1-U4-4.2-PQ9",
                          "AP1-U1-1.1-Q2", "AP1-U1-1.1-Q3"])
        self.assertEqual(plan["moves"], [])
        frq_blocks = [b for b in plan["blocks"] if b["frq"]]
        self.assertEqual(len(frq_blocks), 1)
        self.assertFalse(frq_blocks[0]["samepage"])

    def test_a_block_taller_than_a_page_is_left_breakable(self) -> None:
        qs = [mcq(1)]
        res = self._plan(qs, {0: 760.0}, capacity=700.0)
        self.assertFalse(res["plan"]["blocks"][0]["samepage"])

    def test_plan_builds_the_document_in_the_reordered_sequence(self) -> None:
        qs = [mcq(i) for i in range(1, 6)]
        res = self._plan(qs, {0: 500.0, 1: 300.0, 2: 100.0, 3: 250.0, 4: 50.0})
        tex = latex.build_document(qs, show_answer=False, show_solution=False,
                                   group_by_topic=False, page_plan=res["plan"])
        positions = [tex.index(f"Question {n}?") for n in (1, 3, 5, 2, 4)]
        self.assertEqual(positions, sorted(positions))


class ComposeSyncContractTest(unittest.TestCase):
    def test_the_export_reads_the_plan_header_and_compose_applies_it(self) -> None:
        api_js = (ROOT / "web" / "js" / "api.js").read_text(encoding="utf-8")
        compose_js = (ROOT / "web" / "js" / "compose.js").read_text(encoding="utf-8")
        self.assertIn("X-Paper-Adjust", api_js)
        self.assertIn("decodeURIComponent", api_js)
        self.assertIn("applyAdjustment(", compose_js)
        self.assertIn("moved up", compose_js)

    def test_the_server_sends_the_plan_with_the_pdf(self) -> None:
        main_py = (ROOT / "server" / "main.py").read_text(encoding="utf-8")
        self.assertIn("X-Paper-Adjust", main_py)
        self.assertIn("plan_paper", main_py)


if __name__ == "__main__":
    unittest.main()
