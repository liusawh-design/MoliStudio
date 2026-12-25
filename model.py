"""Offline, single-frame ONNX enhancement. Use trusted model files only.

One input and one output, NCHW RGB in [0,1], float32 or float16. Spatial
dimensions may be fixed or dynamic. The output must be an integer 1–4×
multiple of the input. One instance belongs to one inference worker.
"""

import math
import os
from pathlib import Path

import cv2
import numpy as np


def _axis(length, size):
    # Preserve the phase of pixel-unshuffle networks across adjacent tiles.
    border = 16 if size >= 96 else 8
    core = size - border * 2
    overlap = 8 if core >= 32 else 4
    stride = core - overlap
    count = max(0, (length - core + stride - 1) // stride)
    return border, core, overlap, range(0, count * stride + 1, stride)


def _crossfade(dest, previous, axis):
    n = dest.shape[axis]
    weights = (np.arange(n, dtype=np.float32) + 0.5) / n
    weights = weights.reshape((1, n, 1) if axis == 1 else (n, 1, 1))
    dest[:] = np.rint(previous * (1 - weights) + dest * weights)


def _check_cancel(cancel):
    if cancel is not None and cancel():
        raise InterruptedError("已取消模型处理")


class LocalModel:
    """Run a trusted local RGB model with cropped, feathered overlapping tiles."""

    def __init__(self, path, device="auto", tile=256):
        path = Path(path)
        if not path.is_file() or path.suffix.lower() != ".onnx":
            raise ValueError("请选择有效的本地 .onnx 模型文件")
        if not isinstance(tile, int) or not 32 <= tile <= 1024 or tile % 8:
            raise ValueError("分块尺寸应为 32 到 1024 范围内的 8 的倍数")
        import onnxruntime as ort

        device = device.lower()
        device = {"gpu": "dml", "directml": "dml"}.get(device, device)
        adapter = None
        if device.startswith("dml:"):
            adapter = int(device.split(":")[1])
            device = "dml"
        if device not in {"auto", "cpu", "dml"}:
            raise ValueError("请选择 auto、cpu 或 dml")
        cpu, gpu = "CPUExecutionProvider", "DmlExecutionProvider"
        if device == "dml" and gpu not in ort.get_available_providers():
            raise RuntimeError(
                "当前环境没有 DirectML，请安装 onnxruntime-directml 或选择 CPU"
            )

        options = ort.SessionOptions()
        options.intra_op_num_threads = min(6, os.cpu_count() or 1)
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.enable_mem_pattern = False  # Required by DirectML.
        providers = [cpu]
        if device != "cpu" and gpu in ort.get_available_providers():
            providers.insert(
                0, gpu if adapter is None else (gpu, {"device_id": adapter})
            )
        try:
            self._session = ort.InferenceSession(
                str(path), options, providers=providers
            )
        except Exception:
            if device != "auto" or len(providers) < 2:
                raise
            self._session = ort.InferenceSession(str(path), options, providers=[cpu])
        self.provider = self._session.get_providers()[0]
        if device == "dml" and self.provider != gpu:
            raise RuntimeError("DirectML 初始化失败，未切换到 CPU")
        self._session.disable_fallback()
        inputs = self._session.get_inputs()
        outputs = self._session.get_outputs()
        if len(inputs) != 1 or len(outputs) != 1:
            raise ValueError("仅支持单输入、单输出的 ONNX 图像模型")
        dtypes = {"tensor(float)": np.float32, "tensor(float16)": np.float16}
        for desc in (inputs[0], outputs[0]):
            shape = desc.shape
            if (
                desc.type not in dtypes
                or not shape
                or len(shape) != 4
                or (isinstance(shape[0], int) and shape[0] != 1)
                or (isinstance(shape[1], int) and shape[1] != 3)
            ):
                raise ValueError("模型必须使用 RGB 三通道 NCHW 浮点张量")
        self._name = inputs[0].name
        self._dtype = dtypes[inputs[0].type]
        self._dims = inputs[0].shape[2:]
        if any(isinstance(n, int) and not 32 <= n <= 1024 for n in self._dims):
            raise ValueError("固定分块尺寸超出支持范围（32 至 1024 像素）")
        self.tile = tile
        # A real probe catches unsupported operators and ambiguous symbolic shapes.
        h, w = [n if isinstance(n, int) else min(tile, 64) for n in self._dims]
        result = self._infer(np.zeros((h, w, 3), dtype=np.uint8))
        self.scale = result.shape[0] // h
        if self.scale not in (1, 2, 3, 4) or result.shape != (
            h * self.scale,
            w * self.scale,
            3,
        ):
            raise ValueError("仅支持等比例 1×、2×、3× 或 4× 的图像模型")

    def _infer(self, bgr):
        tensor = np.ascontiguousarray(
            bgr[:, :, ::-1].transpose(2, 0, 1), dtype=np.float32
        )
        tensor *= np.float32(1.0 / 255)
        y = self._session.run(
            None, {self._name: tensor[None].astype(self._dtype, copy=False)}
        )[0]
        if y.ndim != 4 or y.shape[:2] != (1, 3):
            raise ValueError("模型输出不是单帧 RGB NCHW 图像")
        if not np.isfinite(y).all():
            raise ValueError("模型输出含有无效数值，已停止处理")
        # Convert contiguous planes directly. In particular, avoid traversing
        # an RGB-reversed float view once for every output pixel at 4×.
        rgb = np.clip(y[0].astype(np.float32, copy=False), 0, 1)
        return cv2.merge([cv2.convertScaleAbs(plane, alpha=255) for plane in rgb[::-1]])

    def process(self, frame_bgr_uint8, strength=1.0, cancel=None):
        """Return a BGR uint8 image. A true cancel() raises InterruptedError."""
        frame = frame_bgr_uint8
        if (
            not isinstance(frame, np.ndarray)
            or frame.dtype != np.uint8
            or frame.ndim != 3
            or frame.shape[2] != 3
            or not frame.size
        ):
            raise ValueError("模型输入必须为 BGR 8 位三通道图像")
        if not math.isfinite(strength) or not 0 <= strength <= 1:
            raise ValueError("模型强度必须介于 0 和 1 之间")
        _check_cancel(cancel)
        h, w = frame.shape[:2]
        s = self.scale
        if h * w * s * s > 160_000_000:
            raise ValueError("模型原生输出超过 1.6 亿像素，请降低输入尺寸或模型倍率")
        if strength < 1:
            base = (
                frame.copy()
                if s == 1
                else cv2.resize(frame, (w * s, h * s), interpolation=cv2.INTER_CUBIC)
            )
            if strength == 0:
                return base

        th, tw = [
            n if isinstance(n, int) else min(self.tile, (dim + 63) // 32 * 32)
            for n, dim in zip(self._dims, (h, w))
        ]
        top, ch, oh, ys = _axis(h, th)
        left, cw, ow, xs = _axis(w, tw)
        padded = cv2.copyMakeBorder(
            frame,
            top,
            ys[-1] + th - top - h,
            left,
            xs[-1] + tw - left - w,
            cv2.BORDER_REFLECT_101,
        )
        output = np.empty((h * s, w * s, 3), dtype=np.uint8)
        for y in ys:
            rows = min(ch, h - y) * s
            strip = np.empty((rows, w * s, 3), dtype=np.uint8)
            for x in xs:
                _check_cancel(cancel)
                tile = self._infer(padded[y : y + th, x : x + tw])
                if tile.shape != (th * s, tw * s, 3):
                    raise ValueError("模型输出倍率在处理过程中发生变化")
                cols = min(cw, w - x) * s
                crop = tile[top * s : top * s + rows, left * s : left * s + cols]
                if x:
                    _crossfade(crop[:, : ow * s], strip[:, x * s : (x + ow) * s], 1)
                strip[:, x * s : x * s + cols] = crop
            if y:
                _crossfade(strip[: oh * s], output[y * s : (y + oh) * s], 0)
            output[y * s : y * s + rows] = strip
        _check_cancel(cancel)
        if strength < 1:
            cv2.addWeighted(output, strength, base, 1.0 - strength, 0, dst=output)
        return output
