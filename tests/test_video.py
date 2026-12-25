"""Small synthetic test cases. Requires FFmpeg with libx264, libx265 and prores_ks."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video


def _ff(*args):
    return subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-n", *args],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _hash(path):
    return _ff(
        "-i",
        path,
        "-map",
        "0:a:0",
        "-c:a",
        "copy",
        "-f",
        "hash",
        "-hash",
        "sha256",
        "-",
    )


class FrameTests(unittest.TestCase):
    def test_geometry(self):
        self.assertEqual(video.output_size(2160, 3840, 720), (720, 1280))
        self.assertEqual(video.output_size(853, 479), (854, 480))
        self.assertEqual(video.output_size(1920, 1080, 2160), (3840, 2160))

    def test_disable_and_flat(self):
        frame = np.random.default_rng(30).integers(
            0, 256, (120, 160, 3), dtype=np.uint8
        )
        np.testing.assert_array_equal(
            frame, video.enhance_frame(frame, {"strength": 0})
        )
        detail = video.enhance_frame(frame, {"mode": "detail", "strength": 80})
        self.assertTrue(np.any(detail != frame))
        for dtype in (np.uint8, np.uint16):
            flat = np.full((30, 42, 3), 100, dtype=dtype)
            np.testing.assert_array_equal(
                flat, video.enhance_frame(flat, {"mode": "natural"})
            )

    def test_model_contract(self):
        class Dummy:
            @staticmethod
            def process(frame, strength, cancel):
                return np.repeat(np.repeat(frame, 2, axis=0), 2, axis=1)

        image = np.zeros((100, 120, 3), dtype=np.uint8)
        result = video.enhance_frame(image, {"mode": "onnx", "size": 200}, Dummy())
        self.assertEqual(result.shape, (200, 240, 3))
        with self.assertRaises(ValueError):
            video.enhance_frame(image, {"mode": "onnx"})

    def test_hdr_rejection(self):
        with self.assertRaises(ValueError):
            video._validate({"color_transfer": "smpte2084"})


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.pcm = cls.root / "单镜头 10bit.mov"
        cls.aac = cls.root / "对话.mp4"
        for path, args in (
            (
                cls.pcm,
                [
                    "-c:v",
                    "prores_ks",
                    "-profile:v",
                    "2",
                    "-pix_fmt",
                    "yuv422p10le",
                    "-c:a",
                    "pcm_s24le",
                ],
            ),
            (cls.aac, ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]),
        ):
            _ff(
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=320x180:rate=24000/1001:duration=0.5",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=442:sample_rate=48000:duration=0.5",
                "-ac",
                "2",
                *args,
                path,
            )

    def render(self, source, name, **kwargs):
        out = self.root / name
        events = []
        video.render(
            source,
            out,
            {"gpu": False, **kwargs},
            lambda f, _: events.append(f),
            lambda: False,
        )
        self.assertEqual(events[-1], 1)
        self.assertEqual(sorted(events), events)
        self.assertFalse(list(self.root.glob(".moli-*.partial*")))
        return out

    def test_pcm_roundtrip(self):
        self.assertEqual(video.read_frame(self.pcm, 1000).shape, (180, 320, 3))
        for codec, ext in (("h264", ".mp4"), ("hevc", ".mp4"), ("prores", ".mov")):
            out = self.render(self.pcm, codec + ext, codec=codec)
            info = video.probe(out)
            self.assertEqual(info["frames"], 12)
            self.assertAlmostEqual(info["fps"], 24000 / 1001, 4)
            self.assertEqual(info["bitdepth"], 8 if codec == "h264" else 10)
            self.assertEqual(_hash(self.pcm), _hash(out))
            self.assertEqual(video._media(out)[2][0]["channel_layout"], "stereo")

    def test_aac_and_muted(self):
        out = self.render(self.aac, "AAC.mp4")
        self.assertEqual(_hash(out), _hash(self.aac))
        muted = self.render(self.aac, "无声.mp4", audio=False, size=720)
        info = video.probe(muted)
        self.assertEqual(info["audio"], "")
        self.assertEqual((info["width"], info["height"]), (1280, 720))

    def test_mov_pcm_missing_layout(self):
        source = self.root / "无布局.mov"
        _ff(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:rate=24:duration=0.5",
            "-f",
            "lavfi",
            "-guess_layout_max",
            "0",
            "-i",
            "anullsrc=cl=2C:r=48000:d=0.5",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "pcm_s24le",
            source,
        )
        self.assertFalse(video._media(source)[2][0].get("channel_layout"))
        out = self.render(source, "补全布局.mp4")
        self.assertEqual(video._media(out)[2][0]["channel_layout"], "stereo")
        self.assertEqual(_hash(source), _hash(out))

    def test_portrait_display_matrix(self):
        src = self.root / "竖屏.mp4"
        _ff("-display_rotation", "90", "-i", self.aac, "-map", "0", "-c", "copy", src)
        self.assertEqual(video.read_frame(src, 0.25).shape, (320, 180, 3))
        out = self.render(src, "竖屏增强.mp4", size=720)
        self.assertEqual(video.read_frame(out, 0.25).shape, (1280, 720, 3))

    def test_cancel_and_no_overwrite(self):
        original = self.aac.read_bytes()
        with self.assertRaises(FileExistsError):
            self.render(self.aac, self.aac.name)
        self.assertEqual(self.aac.read_bytes(), original)
        events = [0.0]
        dst = self.root / "取消.mp4"
        with self.assertRaises(InterruptedError):
            video.render(
                self.aac,
                dst,
                {"gpu": False},
                lambda f, _: events.append(f),
                lambda: events[-1] > 0.04,
            )
        self.assertFalse(dst.exists())
        self.assertFalse(list(self.root.glob(".moli-*.partial*")))

    def test_no_overwrite_if_destination_appears(self):
        out = self.root / "另一个任务.mp4"

        def progress(p, message):
            if p > 0.95 and not out.exists():
                out.write_bytes(b"other job")

        with self.assertRaises(FileExistsError):
            video.render(self.aac, out, {"gpu": False}, progress, lambda: False)
        self.assertEqual(out.read_bytes(), b"other job")
        self.assertFalse(list(self.root.glob(".moli-*.partial*")))

    def test_vfr_rejected(self):
        src = self.root / "可变帧率.mp4"
        _ff(
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:rate=30:duration=1",
            "-vf",
            "select='not(eq(n,4))'",
            "-fps_mode",
            "vfr",
            "-c:v",
            "libx264",
            src,
        )
        with self.assertRaisesRegex(ValueError, "可变帧率"):
            self.render(src, "不能生成.mp4")
        self.assertFalse((self.root / "不能生成.mp4").exists())


if __name__ == "__main__":
    unittest.main()
