"""Local FlashVSR 1.1 video worker, isolated from Qt and DirectML."""

from pathlib import Path
import sys, json, math
import torch
import numpy as np
import cv2
from tiny import Flash

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
import video


def grid(length, edge):
    if length <= edge:
        return [(0, length, 0, 0)]
    intervals = math.ceil((length - edge) / (edge - 128))
    starts = [round(i * (length - edge) / intervals) for i in range(intervals + 1)]
    return [
        (
            s,
            s + edge,
            (starts[i - 1] + edge - s if i else 0),
            (s + edge - starts[i + 1] if i < intervals else 0),
        )
        for i, s in enumerate(starts)
    ]


def weights(n, before, after):
    v = np.ones(n, np.float32)
    if before:
        v[:before] = np.linspace(0, 1, before)
    if after:
        v[-after:] = np.linspace(1, 0, after)
    return v


class Restore:
    def __init__(self):
        self.model = Flash(ROOT / "models")
        print("FLASH_READY 1.1", torch.cuda.get_device_name(), flush=True)

    def window(self, frames, cancel, tick):
        n = len(frames)
        h, w = frames[0].shape[:2]
        slots = max(25, 8 * math.ceil((n + 3) / 8) + 1)
        ex, ey = (1280, 768) if w >= h else (768, 1280)
        xs, ys = grid(w, ex), grid(h, ey)
        tiles = len(xs) * len(ys)
        if tiles > 1:
            total = np.zeros((n, h, w, 3), np.float32)
            alpha = np.zeros((h, w), np.float32)
        done = 0
        for y, b, up, down in ys:
            for x, r, left, right in xs:
                video._check(cancel)
                th, tw = b - y, r - x
                ph, pw = (-th) % 128, (-tw) % 128
                padded = np.empty((slots, th + ph, tw + pw, 3), np.uint8)
                for i, f in enumerate(frames):
                    padded[i] = cv2.copyMakeBorder(
                        f[y:b, x:r, ::-1], 0, ph, 0, pw, cv2.BORDER_REFLECT_101
                    )
                padded[n:] = padded[n - 1]
                pred = self.model.run(padded, lambda t: tick((done + t) / tiles))[
                    :n, :th, :tw, ::-1
                ]
                if len(pred) != n:
                    raise RuntimeError("FlashVSR 输出不足")
                if tiles == 1:
                    return np.ascontiguousarray(pred)
                weight = (
                    weights(th, up, down)[:, None] * weights(tw, left, right)[None, :]
                )
                alpha[y:b, x:r] += weight
                for i in range(n):
                    total[i, y:b, x:r] += pred[i] * weight[:, :, None]
                done += 1
        if alpha.min() <= 0:
            raise RuntimeError("分块覆盖不足")
        for i in range(n):
            total[i] /= alpha[:, :, None]
        return np.rint(total, out=total).astype(np.uint8)

    def stream(self, frames, count, options, progress, cancel):
        amount = options["strength"] / 100
        if not 0 < amount <= 1:
            raise ValueError("FlashVSR 强度应在 1–100%")
        buf = []
        past = None
        offset = 0
        limit = 29
        while offset < count:
            while len(buf) < min(limit, count - offset):
                f = next(frames)
                w, h = video.output_size(f.shape[1], f.shape[0], options["size"])
                if w * h > 9000000:
                    raise ValueError("FlashVSR 当前上限为 900 万像素")
                if w * h > 2073600:
                    limit = 21
                if (w, h) != f.shape[1::-1]:
                    f = cv2.resize(
                        f,
                        (w, h),
                        interpolation=cv2.INTER_CUBIC
                        if w > f.shape[1]
                        else cv2.INTER_AREA,
                    )
                buf.append(f)
            n = len(buf)
            end = offset + n
            keep = 0 if end == count else 8

            def tick(t):
                video._check(cancel)
                progress(
                    0.025 + 0.91 * (offset + t * (n - keep)) / count,
                    f"FlashVSR 1.1  ·  {offset + 1}–{end} / {count} 帧  ·  {t:.0%}",
                )

            pred = self.window(buf, cancel, tick)
            for i in range(n - keep):
                out = pred[i]
                if past is not None and i < len(past):
                    f = (i + 1) / (len(past) + 1)
                    out = cv2.addWeighted(past[i], 1 - f, out, f, 0)
                yield cv2.addWeighted(buf[i], 1 - amount, out, amount, 0)
            past = pred[-keep:].copy() if keep else None
            del pred
            buf = buf[-keep:] if keep else []
            offset = end - keep


def main():
    src, dst, dl, opts = sys.argv[1:]

    last = 0.0

    def report(f, t):
        nonlocal last
        f = last = max(last, f)
        print("MOLI", f, t, flush=True)

    report(0, "载入 FlashVSR 1.1")
    model = Restore()
    video.render(
        src,
        dst,
        json.loads(opts),
        report,
        (Path(dst).parent / "cancel").exists,
        model,
        picture=dl,
    )
    print("FLASH_DONE", torch.cuda.max_memory_allocated(), flush=True)


if __name__ == "__main__":
    main()
