"""HTTP surface for looking at a figure closely and moving its crop boundary.

The point of these is the promise the viewer makes: a crop is measured against
the *source*, never against the file it produced, so a boundary can be moved
back out again and nothing is lost by trying.
"""

from __future__ import annotations

import io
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


if __name__ == "__main__":
    unittest.main()
