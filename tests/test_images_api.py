"""HTTP surface for looking at a figure closely and moving its crop boundary.

The point of these is the promise the viewer makes: a crop is measured against
the *source*, never against the file it produced, so a boundary can be moved
back out again and nothing is lost by trying.
"""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from test_courses_api import CourseApiMixin  # noqa: E402

try:
    from PIL import Image
except Exception:  # noqa: BLE001
    Image = None


def make_png(path: str, size=(240, 160)) -> None:
    """A picture with a dark band near each edge, so a crop can be inspected."""
    img = Image.new("RGB", size, "white")
    for x in range(size[0]):
        img.putpixel((x, 4), (0, 0, 0))
        img.putpixel((x, size[1] - 5), (0, 0, 0))
    img.save(path)


@unittest.skipIf(Image is None, "Pillow is not installed")
class ImageCropApiTest(CourseApiMixin):
    def setUp(self) -> None:
        super().setUp()
        self.media = Path(self.data_dir) / "media"
        make_png(str(self.media / "fig.png"))

    def meta(self, path: str = "media/fig.png") -> dict:
        res = self.client.get("/api/images/meta", params={"path": path})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def test_a_fresh_figure_is_uncropped_and_its_source_is_kept(self) -> None:
        payload = self.meta()
        self.assertEqual(payload["source_width"], 240)
        self.assertEqual(payload["source_height"], 160)
        self.assertEqual(payload["crop"], [0, 0, 240, 160])
        self.assertTrue((self.media / "_source" / "fig.png").exists())

    def test_the_source_endpoint_serves_the_whole_picture(self) -> None:
        res = self.client.get("/api/images/source", params={"path": "media/fig.png"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Image.open(io.BytesIO(res.content)).size, (240, 160))

    def test_cropping_shrinks_the_visible_file(self) -> None:
        res = self.client.post("/api/images/crop",
                               json={"path": "media/fig.png",
                                     "crop": [20, 10, 200, 150]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual((res.json()["width"], res.json()["height"]), (180, 140))
        with Image.open(self.media / "fig.png") as img:
            self.assertEqual(img.size, (180, 140))
        # the source is untouched, so the crop can be described again later
        with Image.open(self.media / "_source" / "fig.png") as img:
            self.assertEqual(img.size, (240, 160))
        self.assertEqual(self.meta()["crop"], [20, 10, 200, 150])

    def test_a_crop_can_be_widened_again_because_it_is_measured_on_the_source(self) -> None:
        self.client.post("/api/images/crop",
                         json={"path": "media/fig.png", "crop": [60, 40, 160, 120]})
        self.assertEqual(self.meta()["crop"], [60, 40, 160, 120])
        # asking for more than the visible file holds must still work
        res = self.client.post("/api/images/crop",
                               json={"path": "media/fig.png",
                                     "crop": [0, 0, 240, 160]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual((res.json()["width"], res.json()["height"]), (240, 160))

    def test_reset_puts_the_whole_picture_back(self) -> None:
        self.client.post("/api/images/crop",
                         json={"path": "media/fig.png", "crop": [40, 30, 180, 130]})
        res = self.client.post("/api/images/crop/reset", json={"path": "media/fig.png"})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(self.meta()["crop"], [0, 0, 240, 160])

    def test_a_crop_outside_the_picture_is_clamped_rather_than_refused(self) -> None:
        res = self.client.post("/api/images/crop",
                               json={"path": "media/fig.png",
                                     "crop": [-50, -50, 9999, 9999]})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["crop"], [0, 0, 240, 160])

    def test_a_sliver_of_a_crop_is_refused(self) -> None:
        res = self.client.post("/api/images/crop",
                               json={"path": "media/fig.png", "crop": [10, 10, 20, 20]})
        self.assertEqual(res.status_code, 400)
        self.assertIn("at least", res.json()["error"])

    def test_something_that_is_not_a_figure_is_refused(self) -> None:
        res = self.client.get("/api/images/meta", params={"path": "media/../bank.json"})
        self.assertEqual(res.status_code, 400)
        res = self.client.post("/api/images/crop",
                               json={"path": "media/../bank.json", "crop": [0, 0, 10, 10]})
        self.assertEqual(res.status_code, 400)

    def test_a_missing_figure_reports_not_found(self) -> None:
        res = self.client.get("/api/images/meta", params={"path": "media/nope.png"})
        self.assertEqual(res.status_code, 404)

    def test_cropping_is_recorded_in_the_activity_log(self) -> None:
        self.client.post("/api/images/crop",
                         json={"path": "media/fig.png", "crop": [20, 10, 200, 150]})
        log = self.client.get("/api/activity", params={"action": "image.crop"}).json()
        self.assertEqual([item["action"] for item in log["activity"]], ["image.crop"])


@unittest.skipIf(Image is None, "Pillow is not installed")
class ImageWidthApiTest(CourseApiMixin):
    """Scaling a figure's printed width, without resampling the picture."""

    def setUp(self) -> None:
        super().setUp()
        self.media = Path(self.data_dir) / "media"
        make_png(str(self.media / "fig.png"), (240, 160))
        make_png(str(self.media / "other.png"), (200, 100))
        make_png(str(self.media / "figb.png"), (180, 120))

        bank_path = Path(self.data_dir) / "banks" / "ap1" / "bank.json"
        bank = json.loads(bank_path.read_text(encoding="utf-8"))
        q = bank["questions"][0]
        q["stem"] = ("A pipe \\includegraphics[width=0.36\\linewidth]{media/fig.png} "
                     "and \\includegraphics[width=0.5\\linewidth]{media/other.png}")
        q["choices"] = [{"label": "A",
                         "text": "\\includegraphics[width=0.30\\linewidth]{media/fig.png}"}]
        q["frq_parts"] = [{"label": "a",
                           "pre": "\\includegraphics[width=0.40\\linewidth]{media/fig.png}",
                           "prompt": "Explain.", "answer": "A", "solution": "Because."}]
        q["group_stem"] = "\\includegraphics[width=0.45\\linewidth]{media/fig.png}"
        q["images"] = [
            {"file": "fig.png", "rel": "media/fig.png", "width": 0.36},
            {"file": "other.png", "rel": "media/other.png", "width": 0.5},
        ]
        bank_path.write_text(json.dumps(bank, ensure_ascii=False, indent=1),
                             encoding="utf-8")

        # The same picture is used by another course; changing it in ap1 must
        # not reach across.
        ap2_path = Path(self.data_dir) / "banks" / "ap2" / "bank.json"
        ap2 = json.loads(ap2_path.read_text(encoding="utf-8"))
        ap2["questions"][0]["stem"] = "\\includegraphics[width=0.6\\linewidth]{media/fig.png}"
        ap2["questions"][0]["images"] = [
            {"file": "fig.png", "rel": "media/fig.png", "width": 0.6}]
        ap2_path.write_text(json.dumps(ap2, ensure_ascii=False, indent=1),
                            encoding="utf-8")

    def _bank(self, course: str = "ap1") -> dict:
        path = Path(self.data_dir) / "banks" / course / "bank.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def meta(self, path: str, course: str = "ap1") -> dict:
        res = self.client.get("/api/images/meta",
                              params={"path": path, "course": course})
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()

    def set_width(self, path: str, width: float, course: str = "ap1"):
        return self.client.post("/api/images/width",
                                params={"course": course},
                                json={"path": path, "width": width})

    def test_meta_reports_the_printed_width_in_the_current_course(self) -> None:
        self.assertEqual(self.meta("media/fig.png")["width"], 0.36)
        self.assertEqual(self.meta("media/fig.png")["width_references"], 4)
        self.assertEqual(self.meta("media/fig.png", "ap2")["width"], 0.6)
        self.assertIsNone(self.meta("media/fig.png", "apc-mech")["width"])

    def test_scaling_rewrites_every_reference_and_leaves_other_figures_alone(self) -> None:
        res = self.set_width("media/fig.png", 0.2)
        self.assertEqual(res.status_code, 200, res.text)
        payload = res.json()
        self.assertEqual(payload["width"], 0.2)
        self.assertEqual(payload["references"], 4)
        self.assertEqual(payload["questions"], ["AP1-Q1"])

        q = self._bank("ap1")["questions"][0]
        self.assertEqual(q["stem"].count("width=0.2\\linewidth"), 1)
        self.assertIn("\\includegraphics[width=0.5\\linewidth]{media/other.png}", q["stem"])
        self.assertEqual(q["choices"][0]["text"],
                         "\\includegraphics[width=0.2\\linewidth]{media/fig.png}")
        self.assertEqual(q["frq_parts"][0]["pre"],
                         "\\includegraphics[width=0.2\\linewidth]{media/fig.png}")
        self.assertEqual(q["group_stem"],
                         "\\includegraphics[width=0.2\\linewidth]{media/fig.png}")
        widths = {im["file"]: im["width"] for im in q["images"]}
        self.assertEqual(widths, {"fig.png": 0.2, "other.png": 0.5})
        self.assertEqual(self.meta("media/fig.png")["width"], 0.2)

    def test_scaling_does_not_change_the_picture_file_or_its_resolution(self) -> None:
        before = (self.media / "fig.png").read_bytes()
        with Image.open(self.media / "fig.png") as img:
            size_before = img.size
        res = self.set_width("media/fig.png", 0.17)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual((self.media / "fig.png").read_bytes(), before)
        with Image.open(self.media / "fig.png") as img:
            self.assertEqual(img.size, size_before)
        self.assertFalse((self.media / "_source" / "fig.png").exists())

    def test_scaling_one_course_leaves_the_other_course_alone(self) -> None:
        self.set_width("media/fig.png", 0.25, "ap1")
        other = self._bank("ap2")["questions"][0]
        self.assertEqual(other["stem"],
                         "\\includegraphics[width=0.6\\linewidth]{media/fig.png}")
        self.assertEqual(other["images"][0]["width"], 0.6)
        self.assertEqual(self.meta("media/fig.png", "ap2")["width"], 0.6)

    def test_width_is_clamped_to_the_allowed_range(self) -> None:
        res = self.set_width("media/fig.png", 5.0)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["width"], 1.0)
        res = self.set_width("media/fig.png", 0.0001)
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["width"], 0.01)

    def test_a_figure_not_placed_in_the_course_is_refused(self) -> None:
        res = self.set_width("media/figb.png", 0.3)
        self.assertEqual(res.status_code, 404)
        self.assertIn("not placed", res.json()["error"])

    def test_scaling_a_figure_in_a_hand_authored_block_keeps_the_block_in_sync(self) -> None:
        bank_path = Path(self.data_dir) / "banks" / "ap1" / "bank.json"
        bank = json.loads(bank_path.read_text(encoding="utf-8"))
        q = bank["questions"][0]
        q["stem_blocks"] = [{"type": "image", "path": "media/fig.png",
                             "width": 0.36, "caption": ""}]
        bank_path.write_text(json.dumps(bank, ensure_ascii=False, indent=1),
                             encoding="utf-8")
        res = self.set_width("media/fig.png", 0.22)
        self.assertEqual(res.status_code, 200, res.text)
        q = self._bank("ap1")["questions"][0]
        self.assertEqual(q["stem_blocks"][0]["width"], 0.22)

    def test_scaling_is_recorded_in_the_activity_log(self) -> None:
        self.set_width("media/fig.png", 0.2)
        log = self.client.get("/api/activity", params={"action": "image.width"}).json()
        self.assertEqual([item["action"] for item in log["activity"]], ["image.width"])
        self.assertIn("20%", log["activity"][0]["summary"])


if __name__ == "__main__":
    unittest.main()
