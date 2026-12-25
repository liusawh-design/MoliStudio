"""Offline tests. Set MOLI_TEST_ONNX to a trusted local model for a real run."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from model import LocalModel


class _Descriptor:
    type = "tensor(float)"
    name = "input"
    shape = [1, 3, "height", "width"]


class _Session:
    """Synthetic nearest-neighbor upscaler with an asymmetric RGB operation."""

    scale = 2
    fixed = None

    def get_inputs(self):
        d = _Descriptor()
        if self.fixed:
            d.shape = [1, 3, *self.fixed]
        return [d]

    def get_outputs(self):
        return [_Descriptor()]

    def get_providers(self):
        return ["CPUExecutionProvider"]

    def disable_fallback(self):
        pass

    def run(self, names, feeds):
        x = feeds["input"].copy()
        if self.fixed:
            assert x.shape[2:] == self.fixed
        x[:, 0] = 1.0 - x[:, 0]
        return [x.repeat(self.scale, 2).repeat(self.scale, 3)]


class ModelTests(unittest.TestCase):
    def synthetic(self, scale=2, fixed=None):
        session = _Session()
        session.scale = scale
        session.fixed = fixed
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "模型.onnx"
            path.touch()
            with patch("onnxruntime.InferenceSession", return_value=session):
                return LocalModel(path, "cpu", tile=64)

    def test_seams_padding_rgb_and_scale(self):
        rng = np.random.default_rng(42)
        for fixed in [None, (80, 64)]:
            for scale in [1, 2, 3, 4]:
                m = self.synthetic(scale, fixed)
                self.assertEqual(m.scale, scale)
                for h, w in [(1, 1), (48, 49), (99, 131), (131, 99)]:
                    src = rng.integers(0, 256, (h, w, 3), dtype=np.uint8)
                    expected = src.repeat(scale, 0).repeat(scale, 1)
                    expected[:, :, 2] = 255 - expected[:, :, 2]
                    np.testing.assert_array_equal(m.process(src), expected)

    def test_blend_and_cancel(self):
        m = self.synthetic()
        frame = np.full((110, 117, 3), (5, 17, 91), dtype=np.uint8)
        base = cv2.resize(frame, (234, 220), interpolation=cv2.INTER_CUBIC)
        np.testing.assert_array_equal(m.process(frame, 0), base)
        mixed = m.process(frame, 0.5)
        self.assertEqual(int(mixed[8, 9, 2]), 128)
        checks = iter([False, False, True])
        with self.assertRaises(InterruptedError):
            m.process(frame, cancel=lambda: next(checks))

    def test_bad_data(self):
        with self.assertRaises(ValueError):
            self.synthetic(scale=5)
        m = self.synthetic()
        with self.assertRaises(ValueError):
            m.process(np.zeros((1, 2, 4), np.uint8))
        with self.assertRaises(ValueError):
            m.process(np.zeros((1, 2, 3), np.uint8), np.nan)

    @unittest.skipUnless(os.getenv("MOLI_TEST_ONNX"), "No local model specified")
    def test_local_model(self):
        m = LocalModel(os.environ["MOLI_TEST_ONNX"], tile=128)
        src = np.random.default_rng(42).integers(0, 256, (55, 103, 3), dtype=np.uint8)
        y = m.process(src)
        self.assertEqual(y.shape, (55 * m.scale, 103 * m.scale, 3))
        self.assertEqual(y.dtype, np.uint8)
        self.assertTrue(np.any(y))
