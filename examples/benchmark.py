"""Run one timed Solstice export with the desktop application's video pipeline."""
import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import video
from model import LocalModel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=["sharp", "dn", "x4", "x2"])
    key = parser.parse_args().preset
    src = ROOT / "Solstice.mp4"
    if not src.is_file():
        parser.error("First run python examples/make_demo.py from the repository root.")
    dst = ROOT / f"Solstice-{key}-{time.time_ns()}.mp4"
    mode = {"sharp": "detail", "dn": "natural"}.get(key, "onnx")
    weights = {"x2": "realesrgan-x2plus.onnx", "x4": "realesr-general-x4v3-dn50.onnx"}
    options = dict(mode=mode, device="dml", strength=100, clarity=60, size=1080,
                   codec="h264", gpu=False, bitrate=24, audio=False)
    start = time.perf_counter()
    model = LocalModel(ROOT / "models" / weights[key], "dml", 384) if key in weights else None
    video.render(src, dst, options, lambda *_: None, lambda: False, model)
    elapsed = time.perf_counter() - start
    frames = video.probe(dst)["frames"]
    print(key, model.provider if model else "CPU", f"{elapsed:.3f}s",
          f"{frames / elapsed:.2f} fps", dst.name)


if __name__ == "__main__":
    main()
