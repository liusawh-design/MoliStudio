import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stack


class TestStack(unittest.TestCase):
    def test_require_nr(self):
        text = """[nr-model] runtime=NVIDIA-original-RTX50
snippet CreateFeature id=18 result=0x1 ok
[graph] initialized src=1280x720 sr=0 nr=1 fg=0 nvof=1
[export-counts] source=12 generated=0 hold=0 output=12 multiplier=1 backend=DLSS
output decoded and verified, output saved"""
        stack.check_dl(text, 12)
        for key in ("nr=1", "result=0x1", "generated=0", "output=12", "output saved"):
            with self.assertRaises(RuntimeError):
                stack.check_dl(text.replace(key, "missing"), 12)
        with self.assertRaises(RuntimeError):
            stack.check_dl(text, 11)

    def test_missing_binary_stops(self):
        here = Path(__file__).parent
        for mode in ("flash", "detail", "natural", "onnx"):
            with self.assertRaisesRegex(RuntimeError, "DLSS-NR"):
                stack.render(
                    here,
                    __file__,
                    here / "never.mp4",
                    dict(mode=mode),
                    print,
                    lambda: False,
                )
