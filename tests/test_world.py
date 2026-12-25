import unittest, json
from pathlib import Path
import numpy as np
import hardware, clarity
from unittest.mock import patch
import video


class World(unittest.TestCase):
    def test_languages(self):
        catalog = json.loads(
            (Path(__file__).resolve().parents[1] / "languages.json").read_text(
                encoding="utf8"
            )
        )
        self.assertGreaterEqual(len(catalog["names"]), 45)
        data = catalog["data"]
        self.assertEqual(set(data), set(catalog["names"]))
        for k, items in data.items():
            self.assertEqual(set(data["en"]), set(items))
            self.assertTrue(all(x.strip() for x in items.values()), k)

    def test_clarity(self):
        for dtype in [np.uint8, np.uint16]:
            scale = 257 if dtype == np.uint16 else 1
            f = np.full((80, 95, 3), 90 * scale, dtype)
            np.testing.assert_array_equal(clarity.finish(f, 90), f)
            f[:, 50:] = 150 * scale
            np.testing.assert_array_equal(clarity.finish(f, 0), f)
            g = clarity.finish(f, 60)
            self.assertFalse(np.array_equal(g, f))
            self.assertEqual(g.dtype, f.dtype)
            self.assertTrue(np.all(g[:, :, 0] == g[:, :, 2]))

    def test_chip_order(self):
        a = [dict(vendor=0x1002, id=0), dict(vendor=0x8086, id=1)]
        self.assertEqual(hardware.order(a, "dml:1"), ["qsv", "amf"])
        self.assertEqual(hardware.order(a, "auto"), ["amf", "qsv"])
        self.assertFalse(hardware.layers(Path("."), [])[0])

    def test_encode_probe(self):
        with patch.object(video, "_run", side_effect=[RuntimeError("no GPU"), b""]):
            args, tag = video._encoder(
                "h264", 640, 360, 25, dict(backends=["amf", "qsv"]), lambda: False
            )
            self.assertEqual(tag, "QSV")
            self.assertIn("h264_qsv", args)
        with patch.object(video, "_run", side_effect=RuntimeError("no GPU")):
            args, tag = video._encoder(
                "hevc", 640, 360, 25, dict(backends=["amf", "qsv"]), lambda: False
            )
            self.assertIn("libx265", args)

    def test_no_legacy_launch(self):
        root = Path(__file__).resolve().parents[1]
        for f in root.glob("*.py"):
            self.assertNotIn("veyra_qml_ui", f.read_text(encoding="utf-8"))


class SourceProtection(unittest.TestCase):
    def test_displaced_shape(self):
        a = np.full((120, 120, 3), 160, np.uint8)
        a[40:55, 31:92] = 50
        b = np.roll(a, 13, axis=0)
        safe = clarity.protect(a, b)
        self.assertLess(np.max(np.abs(a.astype("f") - safe)), 11)
        self.assertLess(
            np.mean(np.abs(a.astype("f") - safe)),
            np.mean(np.abs(a.astype("f") - b)) * 0.15,
        )

    def test_scaled_reference(self):
        a = np.full((90, 160, 3), 100, np.uint8)
        b = np.full((180, 320, 3), 100, np.uint8)
        np.testing.assert_array_equal(clarity.protect(a, b), b)
