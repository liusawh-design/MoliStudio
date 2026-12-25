"""Build the single launcher from the repo root with Python 3.12 and FFmpeg."""
import os
import subprocess
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))
from examples.make_demo import make_demo

out = root / "dist"
out.mkdir(exist_ok=True)
payload = out / "payload.zip"
sample = out / "Solstice.mp4"
if not sample.exists():
    make_demo(sample)
with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as z:
    for f in ("art.py", "clarity.py", "hardware.py", "model.py", "stack.py",
              "studio.py", "video.py", "visual.py", "languages.json", "LICENSE",
              "NOTICE.md", "MODELS.md", "LICENSE-Real-ESRGAN.txt", "requirements.txt"):
        z.write(f)
    z.write("windows/check_runtime.py", "check_runtime.py")
    z.write(sample, "Solstice.mp4")
compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
subprocess.run([
    str(compiler), "/nologo", "/codepage:65001", "/platform:x64", "/target:winexe",
    "/optimize+", "/win32icon:moli.ico", r"/out:dist\MoliStudio-Windows-x64.exe",
    r"/resource:dist\payload.zip,payload", r"/resource:windows\packages.lock,packages",
    "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
    "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll",
    r"windows\Start.cs", r"windows\Setup.cs"
], check=True)
