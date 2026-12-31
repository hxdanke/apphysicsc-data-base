"""Guards for the front-end behaviours that have regressed before.

These read the browser sources as text, in the same spirit as the reference
project's UI tests: a mistake here is invisible to the Python suite but breaks
the page, and the failure mode ("the menu never closes") is the kind that gets
reported by a teacher rather than caught by a test.

The rule being enforced: an element is hidden with the ``hidden`` *attribute*,
and that only works while nothing in ``app.css`` outranks the browser's own
``[hidden] { display: none }``.  A component rule such as ``display: flex`` does
exactly that, which is why the sheet re-asserts ``[hidden]`` with ``!important``.
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CSS_SOURCE = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
# Comments quote example rules such as `[hidden] { display: none }`, which would
# otherwise be picked up as if they were real declarations.
CSS = re.sub(r"/\*.*?\*/", "", CSS_SOURCE, flags=re.DOTALL)
COURSES_JS = (ROOT / "web" / "js" / "courses.js").read_text(encoding="utf-8")
APP_JS = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
EDIT_JS = (ROOT / "web" / "js" / "edit.js").read_text(encoding="utf-8")
BROWSE_JS = (ROOT / "web" / "js" / "browse.js").read_text(encoding="utf-8")
MAIN_PY = (ROOT / "server" / "main.py").read_text(encoding="utf-8")
BANK_PY = (ROOT / "server" / "bank.py").read_text(encoding="utf-8")
RENDER_JS = (ROOT / "web" / "js" / "render.js").read_text(encoding="utf-8")
COMPOSE_JS = (ROOT / "web" / "js" / "compose.js").read_text(encoding="utf-8")


def css_rule(selector: str) -> str:
    """The body of the first rule matching `selector`, or ''."""
    match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", CSS)
    return match.group(1) if match else ""


class HiddenAttributeTest(unittest.TestCase):
    def test_hidden_is_reasserted_over_component_display_rules(self) -> None:
        self.assertIn("[hidden] { display: none !important; }", CSS,
                      "app.css must re-assert [hidden]: a `display: flex` rule "
                      "otherwise beats the browser default and hidden stops working")

    def test_every_element_hidden_with_display_set_in_css_is_covered(self) -> None:
        """No component may set `display` and rely on `hidden` without the guard."""
        guarded = "!important" in css_rule("[hidden]")
        self.assertTrue(guarded)
        # `.course-menu` and `.user-chip` are the known cases: both are flex and
        # both are toggled with the hidden attribute.
        for selector in (".course-menu", ".user-chip"):
            body = css_rule(selector)
            self.assertIn("display:", body, f"{selector} should still be styled")
        # and both are toggled via `hidden` in the markup / JS
        self.assertIn("hidden", (ROOT / "web" / "index.html").read_text(encoding="utf-8"))


class CourseSwitcherTest(unittest.TestCase):
    def test_the_menu_starts_hidden(self) -> None:
        self.assertIn('class="course-menu" id="course-menu" hidden', COURSES_JS)

    def test_the_toggle_stops_the_click_reaching_the_document_handler(self) -> None:
        # Without this, the same click would toggle open and immediately close.
        self.assertIn("event.stopPropagation()", COURSES_JS)

    def test_clicking_an_option_closes_the_menu(self) -> None:
        self.assertIn("menu.hidden = true", COURSES_JS)

    def test_outside_clicks_and_escape_close_the_menu(self) -> None:
        self.assertIn('document.addEventListener("keydown"', COURSES_JS)
        self.assertIn('event.key !== "Escape"', COURSES_JS)
        self.assertIn('document.addEventListener("click"', COURSES_JS)

    def test_the_outside_click_handler_is_installed(self) -> None:
        self.assertIn("courses.installOutsideClick()", APP_JS)


class SourceProvenanceTest(unittest.TestCase):
    """Questions do not advertise which file they were imported from.

    The card used to carry an "EB3 p.1" badge.  It told a teacher nothing useful
    and it is not wanted back, so the field is gone from the data and from every
    code path that would have recorded it.
    """

    def test_no_question_in_the_bank_has_a_source_field(self) -> None:
        for name in ("data/bank.json", "data/banks/apc-em/bank.json",
                     "data/banks/ap1/bank.json", "data/banks/ap2/bank.json"):
            bank = json.loads((ROOT / name).read_text(encoding="utf-8"))
            strays = [q["id"] for q in bank["questions"] if "source" in q]
            self.assertEqual(strays, [], f"{name} still carries a source tag")

    def test_the_card_does_not_render_a_source_badge(self) -> None:
        self.assertNotIn("q.source", BROWSE_JS)
        self.assertNotIn("book_page", BROWSE_JS)

    def test_new_questions_are_not_stamped_with_a_source(self) -> None:
        self.assertNotIn('item["source"]', MAIN_PY)
        self.assertNotIn('"source": {}', MAIN_PY)
        self.assertNotIn('"source": {}', BANK_PY)

    def test_upsert_strips_any_source_that_reaches_it(self) -> None:
        # The extractor still tracks pages for its own use; the bank must not.
        self.assertIn('q.pop("source", None)', BANK_PY)


class StemTablePreviewTest(unittest.TestCase):
    """The preview has to draw a stem table, not just the PDF."""

    def test_the_renderer_exposes_a_stem_table(self) -> None:
        self.assertIn("export function renderStemTable", RENDER_JS)
        self.assertIn("export function stemTableFor", RENDER_JS)

    def test_both_previews_draw_it(self) -> None:
        self.assertIn('stemTableFor(q.stem_table, "before")', BROWSE_JS)
        self.assertIn('stemTableFor(q.stem_table, "after")', BROWSE_JS)
        self.assertIn("stemTableFor(spec,", EDIT_JS)

    def test_it_respects_the_printed_side(self) -> None:
        self.assertIn('(spec.position || "before") === when', RENDER_JS)


class ChoiceTableHeaderPreviewTest(unittest.TestCase):
    """The header row of an option table holds maths too ("Magnitude of $F_2$").

    It used to be escaped as prose, so the preview printed the dollar signs while
    the PDF, which typesets the same source, looked right.
    """

    def test_headers_go_through_the_renderer(self) -> None:
        self.assertIn("renderLatex(headers[i]", BROWSE_JS)
        self.assertNotIn("escapeHtml(headers[i]", BROWSE_JS)


class WholeEditorPreservesColumnsTest(unittest.TestCase):
    """The editor shows one line per option, so it must not drop the other columns.

    Saving through it used to wipe `text2`, silently turning a two-column option
    table into a single column of duplicated-looking answers.
    """

    def test_extra_columns_are_merged_back_on_save(self) -> None:
        self.assertIn("function keepExtraColumns", EDIT_JS)
        self.assertIn("keepExtraColumns(parsed.choices, q.choices)", EDIT_JS)

    def test_the_merge_covers_every_extra_column(self) -> None:
        for key in ("text2", "text3", "text4"):
            self.assertIn(f'"{key}"', EDIT_JS)

    def test_the_preview_shows_the_extra_columns(self) -> None:
        self.assertIn("choice-extra", EDIT_JS)


class WholeEditorTest(unittest.TestCase):
    """The whole-question editor previews live and saves without validating."""

    def test_the_editor_has_a_preview_pane(self) -> None:
        self.assertIn('class="qedit-preview"', EDIT_JS)
        self.assertIn("qedit-split", EDIT_JS)

    def test_typing_redraws_the_preview(self) -> None:
        self.assertIn('area.addEventListener("input"', EDIT_JS)
        self.assertIn("drawNow()", EDIT_JS)

    def test_a_broken_source_blanks_the_preview(self) -> None:
        self.assertIn("preview.innerHTML = \"\"", EDIT_JS)

    def test_the_real_engine_is_consulted_once_typing_settles(self) -> None:
        self.assertIn("api.preview(", EDIT_JS)
        self.assertIn("setTimeout(", EDIT_JS)

    def test_a_stale_reply_cannot_overwrite_a_newer_edit(self) -> None:
        # Each request carries a sequence number; a late reply is discarded.
        self.assertIn("requestSeq", EDIT_JS)

    def test_saving_does_not_validate(self) -> None:
        # The old flow ran a validate pass on save; the live preview replaces it.
        self.assertNotIn("validateWhole", EDIT_JS)
        self.assertNotIn("Validating…", EDIT_JS)
        self.assertIn("No validation step", EDIT_JS)

    def test_the_single_formula_popup_still_validates(self) -> None:
        # Only the whole-question editor changed: a single formula is still
        # compile-checked before it is committed.
        self.assertIn("api.validate(id, field, value)", EDIT_JS)


class BoundGroupFrontendTest(unittest.TestCase):
    """A bound group prints its shared main stem once, and offers its partners.

    The paper side lives in ``server/latex.py``; these pin the browser half: the
    heading and main stem are drawn above the sub-question, and picking one
    member asks before pulling the others into the paper.
    """

    def test_the_renderer_exposes_the_group_and_frq_helpers(self) -> None:
        self.assertIn("export function groupHeaderHtml", RENDER_JS)
        self.assertIn("export function mergedStemHtml", RENDER_JS)
        self.assertIn("export function frqPartsHtml", RENDER_JS)

    def test_both_previews_draw_the_group_header(self) -> None:
        self.assertIn("groupHeaderHtml(q)", BROWSE_JS)
        self.assertIn("groupHeaderHtml(q)", COMPOSE_JS)

    def test_a_lone_group_member_merges_the_stems_in_the_paper(self) -> None:
        self.assertIn("mergedStemHtml(q)", COMPOSE_JS)
        self.assertIn("groupMembers.length < 2", COMPOSE_JS)

    def test_adding_a_bound_question_offers_its_partners(self) -> None:
        self.assertIn("group_members", BROWSE_JS)
        self.assertIn("Add the bound question(s) too?", BROWSE_JS)


class NoUploadChannelTest(unittest.TestCase):
    """A question enters a bank by being written in the form, and no other way.

    The Import tab (upload a PDF, extract, review, commit) was removed on
    request: it was a second door into the bank, and the only one whose routes
    were not behind the session check.  The extractor itself stays for offline
    seeding, so these assertions pin the *browser-facing* half: a reintroduced
    tab or route has to delete a test rather than slip back in.
    """

    def test_there_is_no_import_tab_or_view(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('data-view="import"', html)
        self.assertNotIn('id="view-import"', html)

    def test_the_import_view_module_is_gone(self) -> None:
        self.assertFalse((ROOT / "web" / "js" / "import.js").exists())
        self.assertNotIn("import.js", APP_JS)

    def test_the_frontend_cannot_call_an_ingest_route(self) -> None:
        api_js = (ROOT / "web" / "js" / "api.js").read_text(encoding="utf-8")
        self.assertNotIn("/api/ingest", api_js)

    def test_the_server_has_no_ingest_route(self) -> None:
        self.assertNotIn("/api/ingest", MAIN_PY)
        self.assertFalse((ROOT / "server" / "ingest.py").exists())

    def test_authoring_is_still_the_way_in(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-view="author"', html)
        self.assertIn("@app.post(\"/api/questions\")", MAIN_PY)

    def test_tabs_in_prompts_render_as_a_spacer_in_the_preview(self) -> None:
        render_js = (ROOT / "web" / "js" / "render.js").read_text(encoding="utf-8")
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn('class="qtab"', render_js)
        self.assertIn(".qtab { display: inline-block; width: 2em; }", css)


class FigureWidthFrontendTest(unittest.TestCase):
    """Scaling a figure from the viewer changes its printed width, not pixels."""

    def test_the_viewer_has_a_drag_slider_and_a_percent_input(self) -> None:
        iv = (ROOT / "web" / "js" / "imageview.js").read_text(encoding="utf-8")
        self.assertIn('class="iv-range" type="range"', iv)
        self.assertIn('class="iv-width-input" type="number"', iv)
        self.assertIn("api.setImageWidth", iv)
        self.assertIn("img.style.width = `${pct}%`", iv)

    def test_the_api_posts_to_the_width_endpoint(self) -> None:
        api_js = (ROOT / "web" / "js" / "api.js").read_text(encoding="utf-8")
        self.assertIn("/api/images/width", api_js)
        self.assertIn("setImageWidth", api_js)

    def test_the_server_exposes_the_width_route(self) -> None:
        self.assertIn('@app.post("/api/images/width")', MAIN_PY)
        self.assertIn("imaging_mod.set_width", MAIN_PY)

    def test_the_width_controls_are_styled(self) -> None:
        self.assertIn(".iv-width-box", CSS)
        self.assertIn(".iv-range", CSS)

    def test_preview_zooms_in_tens_and_starts_at_one_hundred_percent(self) -> None:
        iv = (ROOT / "web" / "js" / "imageview.js").read_text(encoding="utf-8")
        self.assertIn("ZOOM_STEP = 0.1", iv)
        self.assertIn("zoomStep(1)", iv)
        self.assertIn("zoomStep(-1)", iv)
        self.assertIn("defaultView();", iv)
        self.assertIn("state.scale = 1;", iv)

    def test_the_width_change_resizes_the_preview_in_sync(self) -> None:
        iv = (ROOT / "web" / "js" / "imageview.js").read_text(encoding="utf-8")
        self.assertIn("function viewScale()", iv)
        self.assertIn("previewWidth(", iv)
        self.assertIn("state.width / state.baseWidth", iv)


if __name__ == "__main__":
    unittest.main()
