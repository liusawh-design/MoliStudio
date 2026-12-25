"""Render a two-second, silent video test pattern. No downloads or camera required."""

from pathlib import Path
import subprocess
import cv2
import numpy as np


def make_demo(target):
    w, h = 960, 540
    y, x = np.mgrid[0:h, 0:w].astype("f")
    rng = np.random.default_rng(2026)
    rgb = np.zeros((h, w, 3), "f")
    rgb[:] = (12, 12, 32)
    glow = np.exp(-((x - 524) ** 2 + (y - 226) ** 2) / (305**2))
    rgb += glow[..., None] * [96, 52, 130]
    for i in range(540):
        x1, y1 = rng.integers([w, h])
        cv2.circle(rgb, (int(x1), int(y1)), int(i % 11 == 0), (184, 181, 216), -1)
    r = np.hypot(x - 484, y - 263)
    sun = np.clip((y - 70) / 338, 0, 1)[..., None]
    rgb[r < 181] = ((1 - sun) * [255, 227, 166] + sun * [240, 61, 135])[r < 181]
    for i in range(9):
        yy = 270 + 20 * i
        rgb[(r < 182) & (y >= yy) & (y < yy + 2 + i)] = [66, 32, 105]
    cv2.circle(rgb, (484, 263), 200, (248, 202, 221), 1)
    for i in range(118):
        a = i * np.pi / 59
        b = 213 if i % 5 else 221

        def point(t):
            return int(484 + t * np.cos(a)), int(263 + t * np.sin(a))

        cv2.line(rgb, point(208), point(b), (218, 186, 250), 1)
    for i in range(3):
        ridge = (
            329
            + 46 * i
            + 40 * np.sin(x * 0.015 + i * 0.2)
            + 16 * np.sin(0.033 * x + i)
            + 5 * np.sin(0.102 * x)
            + 1.5 * np.sin(0.8 * x)
        )
        rgb[y >= ridge] = [[83, 40, 130], [44, 29, 92], [21, 17, 55]][i]
        rgb[(y >= ridge) & (y < ridge + 2)] = [192 - i * 50, 120 - i * 38, 212 - i * 40]
    for n in range(13):
        cv2.line(rgb, (0, 470 + n * 5), (960, 470 + n * 5), (49, 39, 82), 1)
    rgb = rgb.astype(np.uint8)
    cv2.putText(
        rgb,
        "SOLSTICE",
        (54, 78),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.05,
        (254, 236, 228),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        rgb,
        "MOLI   /   01",
        (54, 107),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.47,
        (217, 198, 237),
        1,
        cv2.LINE_AA,
    )
    bgr = np.ascontiguousarray(rgb[:, :, ::-1], dtype=np.uint8)
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{w}x{h}",
            "-framerate",
            "24",
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            str(target),
        ],
        stdin=subprocess.PIPE,
    ) as p:
        for frame in range(48):
            shot = cv2.warpAffine(
                bgr, cv2.getRotationMatrix2D((480, 270), 0, 1 + frame / 480.0), (w, h)
            )
            pixels = cv2.GaussianBlur(shot, (5, 5), 0.85)
            noise = rng.normal(0, 4, pixels.shape[:2]).astype("f")
            p.stdin.write(
                np.clip(pixels + noise[..., None], 0, 255).astype("uint8").tobytes()
            )
    if p.returncode:
        raise RuntimeError("FFmpeg failed. Check libx264 and the output path.")


if __name__ == "__main__":
    output = Path("Solstice.mp4")
    if output.exists():
        raise SystemExit("Solstice.mp4 already exists. Move it before running again.")
    make_demo(output)
    print(output.resolve())
