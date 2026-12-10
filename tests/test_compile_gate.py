"""A missing TeX engine must never look like a broken question.

This is the bug these tests exist for: on an install without a TeX engine every
compile answered "no engine", the editor read that as "does not build", blanked
the preview and told the teacher their LaTeX was wrong.  A tool that is not
installed is not a syntax error, and saying so is now part of the contract.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from test_courses_api import CourseApiMixin  # noqa: E402

VALID_STEM = "A block slides down a ramp. What is its speed?"


class WithoutEngineMixin(CourseApiMixin):
    """Run every test with `find_engine` answering "there is nothing here"."""

    def setUp(self) -> None:
        super().setUp()
        from server import latex
        self._real_find_engine = latex.find_engine
        latex.find_engine = lambda: None

    def tearDown(self) -> None:
        from server import latex
        latex.find_engine = self._real_find_engine
        super().tearDown()


class PreviewWithoutEngineTest(WithoutEngineMixin):
    def test_the_preview_still_renders_and_says_it_was_not_checked(self) -> None:
        res = self.client.post("/api/questions/preview", json={
            "stem": VALID_STEM,
            "choices": [{"label": "A", "text": "$2\\ \\mathrm{m/s}$"}],
            "answer": "A", "solution": "Use energy conservation.",
        })
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["ok"], "a missing engine must not reject the source")
        self.assertTrue(body.get("unavailable"))
        self.assertIn("TeX engine", body["log"])
        self.assertNotIn("Does not build", body["log"])

    def test_the_single_formula_gate_does_not_revert_the_edit(self) -> None:
        res = self.client.post("/api/questions/AP1-Q1/validate?course=ap1", json={
            "field": "solution", "value": "$v_{0} + at$",
        })
        self.assertEqual(res.status_code, 200, res.text)
        body = res.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body.get("unavailable"))

    def test_exporting_a_pdf_says_the_engine_is_missing(self) -> None:
        res = self.client.post("/api/export/pdf", json={
            "ids": ["AP1-Q1"], "course": "ap1", "filename": "no-engine",
        })
        self.assertEqual(res.status_code, 501)
        body = res.json()
        self.assertFalse(body["ok"])
        self.assertTrue(body.get("unavailable"))
        self.assertIn("TeX engine", body["error"])


class BrokenBinaryTest(CourseApiMixin):
    """The binary exists but cannot be started -- e.g. a missing DLL."""

    def setUp(self) -> None:
        super().setUp()
        from server import latex
        self._real_find_engine = latex.find_engine
        latex.find_engine = lambda: str(Path(self._temp.name) / "not-there" / "tectonic.exe")

    def tearDown(self) -> None:
        from server import latex
        latex.find_engine = self._real_find_engine
        super().tearDown()

    def test_it_is_reported_as_unavailable_not_as_bad_latex(self) -> None:
        res = self.client.post("/api/questions/preview", json={"stem": VALID_STEM})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json().get("unavailable"))

    def test_the_reason_says_the_binary_could_not_be_started(self) -> None:
        from server import latex
        result = latex.compile_pdf("\\documentclass{article}\\begin{document}x\\end{document}")
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "missing-binary")


class LogReadingTest(unittest.TestCase):
    """Warnings are not errors -- a question that builds must not be rejected."""

    def setUp(self) -> None:
        import conftest
        conftest.reload_server_modules()
        from server.main import _log_has_errors
        self.has_errors = _log_has_errors

    def test_a_clean_tectonic_log_is_clean(self) -> None:
        log = ("note: Running TeX ...\n"
               "note: downloading geometry.sty\n"
               "note: Writing `document.pdf` (12 KiB)\n")
        self.assertFalse(self.has_errors(log))

    def test_an_overfull_box_is_only_a_warning(self) -> None:
        log = ("note: Running TeX ...\n"
               "warning: doc.tex:26: Overfull \\hbox (99.5pt too wide) in paragraph at lines 25--26\n"
               " []\\TU/TimesNewRoman(0)/m/n/11 Undefined control sequence\n"
               "note: Writing `doc.pdf` (4 KiB)\n")
        self.assertFalse(self.has_errors(log), "a warning that quotes text is not a failure")

    def test_a_real_error_is_still_an_error(self) -> None:
        log = ("note: Running TeX ...\n"
               "error: doc.tex:36: Undefined control sequence\n"
               "! Undefined control sequence.\n")
        self.assertTrue(self.has_errors(log))

    def test_a_latex_error_line_is_an_error(self) -> None:
        self.assertTrue(self.has_errors("! LaTeX Error: \\begin{document} ended by \\end{itemize}."))


class EngineReasonTest(unittest.TestCase):
    def setUp(self) -> None:
        import conftest
        conftest.reload_server_modules()

    def test_no_engine_names_itself(self) -> None:
        from server import latex
        real = latex.find_engine
        latex.find_engine = lambda: None
        try:
            result = latex.compile_pdf("anything")
            self.assertEqual(result["reason"], "no-engine")
            self.assertIsNone(result["engine"])
        finally:
            latex.find_engine = real


if __name__ == "__main__":
    unittest.main()
