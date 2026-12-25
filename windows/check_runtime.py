"""Preflight the isolated Windows runtime before marking it ready."""
from pathlib import Path
import subprocess

import cv2
import numpy
import studio
import onnxruntime

for tool in ("ffmpeg", "ffprobe"):
    subprocess.run(
        [str(Path.cwd() / "bin" / (tool + ".exe")), "-version"],
        stdout=subprocess.DEVNULL, check=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW
    )
