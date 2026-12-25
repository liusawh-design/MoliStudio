"""Manual setup only. Nothing in the GUI invokes this downloader."""

import hashlib
import subprocess
from pathlib import Path

HF = "https://huggingface.co/JunhaoZhuang/FlashVSR-v1.1/resolve/main/"
GIT = "https://raw.githubusercontent.com/OpenImagingLab/FlashVSR/0d403ee351905cb1d5eb802855cc4c1f0f4cf929/examples/WanVSR/prompt_tensor/"
FILES = {
    "TCDecoder.ckpt": (
        HF,
        "e224bdcf2f52745cbf4d393ff5374c2ba09e90285d5d19062d2bf63b915b6161",
    ),
    "LQ_proj_in.ckpt": (
        HF,
        "d6d011cdaaba6a52645086caa08fa04124e746f6ca568140a24007591142bfd2",
    ),
    "diffusion_pytorch_model_streaming_dmd.safetensors": (
        HF,
        "bd28180edcf3446c028e32fc6b731a80bf7e4da2ab4caac3186b9499964d37be",
    ),
    "posi_prompt.pth": (
        GIT,
        "4601107a11e4e11a936a6b79df579e54dbc99872132bf542151f0ffd65b4b1ef",
    ),
}

if __name__ == "__main__":
    home = Path(__file__).resolve().parent / "models"
    home.mkdir(exist_ok=True)
    for name, (url, digest) in FILES.items():
        path = home / name
        file = path if path.exists() else home / (name + ".part")
        if file != path:
            subprocess.run(
                [
                    "curl.exe",
                    "--fail",
                    "--location",
                    "--retry",
                    "5",
                    "--continue-at",
                    "-",
                    "--output",
                    str(file),
                    url + name,
                ],
                check=True,
            )
        with file.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch: {file}")
        if file != path:
            file.rename(path)
        print("Verified", name)
