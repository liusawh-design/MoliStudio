"""Strict two-pass rendering. The first pass never supplies audio."""

import ctypes
import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

import video


def launch(cmd, folder, log, progress, cancel, worker=False):
    env = dict(os.environ, PYTHONUTF8="1", PYINSTALLER_RESET_ENVIRONMENT="1")
    for envkey in ("PYTHONHOME", "PYTHONPATH"):
        env.pop(envkey, None)
    frozen = os.name == "nt" and getattr(sys, "frozen", False)
    with log.open("wb") as out:
        if frozen:
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        try:
            proc = sp.Popen(
                cmd,
                cwd=folder,
                env=env,
                stdout=out,
                stderr=sp.STDOUT,
                stdin=sp.DEVNULL,
                creationflags=video._FLAGS,
            )
        finally:
            if frozen:
                ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
        try:
            with log.open("rb") as f:
                while proc.poll() is None:
                    if cancel():
                        if worker:
                            (log.parent / "cancel").touch()
                            try:
                                proc.wait(timeout=15)
                            except sp.TimeoutExpired:
                                pass
                        raise InterruptedError("已取消")
                    for raw in f:
                        msg = raw.decode("utf8", errors="replace").strip()
                        if worker and msg.startswith("MOLI "):
                            _, pct, text = msg.split(" ", 2)
                            progress(0.26 + 0.73 * float(pct), text)
                        elif not worker and re.fullmatch(r"[0-1]\.\d+", msg):
                            progress(
                                0.01 + 0.24 * float(msg),
                                "第 1 层  ·  DLSS-NR  ·  "
                                + str(round(100 * float(msg)))
                                + "%",
                            )
                    time.sleep(0.12)
        finally:
            video._stop(proc)
    report = log.read_text(encoding="utf8", errors="replace")
    if proc.returncode:
        if not worker and (log.parent / "dl.log").exists():
            report += (
                "\n"
                + (log.parent / "dl.log").read_text(encoding="utf8", errors="replace")[
                    -1400:
                ]
            )
        layer = "FlashVSR" if worker else "DLSS-NR"
        raise RuntimeError(f"{layer} 失败 ({proc.returncode})。" + report[-1000:])
    return report


def check_dl(text, count):
    for marker in [
        "[nr-model] runtime=NVIDIA-original-",
        "snippet CreateFeature id=18 result=0x1 ",
        "[graph] initialized ",
        " sr=0 nr=1 fg=0 ",
        "[export-counts]",
        f" source={count} generated=0 hold=0 output={count} multiplier=1 ",
        "output decoded and verified, output saved",
    ]:
        if marker not in text:
            raise RuntimeError("未通过 DLSS-NR 检查，已停止导出。缺少记录 " + marker)


def render(base, src, dst, opts, progress, cancel, model=None):
    src = Path(src).resolve(strict=True)
    dst = Path(dst).absolute()
    if os.path.lexists(dst):
        raise FileExistsError(str(dst))
    base = Path(base).resolve()
    if opts.get("pipeline", "strict") == "compat":
        if opts["mode"] == "flash":
            raise RuntimeError("FlashVSR requires DLSS-NR")
        return video.render(src, dst, opts, progress, cancel, model)
    cli = base / "Professional" / "MoliDLSS.exe"
    home = base / "FlashVSR"
    runtime = home / "runtime" / "Scripts" / "python.exe"
    flash = opts["mode"] == "flash"
    if not cli.is_file():
        raise RuntimeError("缺少 Professional/MoliDLSS.exe，DLSS-NR 为必需层")
    if flash:
        for f in [
            runtime,
            home / "worker.py",
            *[
                home / "models" / n
                for n in [
                    "diffusion_pytorch_model_streaming_dmd.safetensors",
                    "TCDecoder.ckpt",
                    "LQ_proj_in.ckpt",
                    "posi_prompt.pth",
                ]
            ],
        ]:
            if not f.is_file():
                raise FileNotFoundError("FlashVSR 组件缺失。" + str(f))
    info, v, _ = video._media(src, cancel)
    video._validate(v)
    count, rate = video._timing(src, v, cancel)
    dims = video.output_size(info["width"], info["height"], opts["size"])
    if flash and dims[0] * dims[1] > 9000000:
        raise RuntimeError("FlashVSR 当前上限为 900 万像素")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".moli-", dir=dst.parent) as d:
        tmp = Path(d)
        picture = tmp / "dl.mp4"
        log = tmp / "dl.log"
        result = tmp / ("result" + dst.suffix)
        video._check(cancel)
        progress(0.01, "第 1 层  ·  初始化 NVIDIA DLSS-NR")
        launch(
            [str(cli), str(src), str(picture), str(log)],
            cli.parent,
            tmp / "cli.txt",
            progress,
            cancel,
        )
        check_dl(log.read_text(encoding="utf8", errors="replace"), count)
        video._check(cancel)
        if flash:
            progress(0.26, "第 2 层  ·  载入 FlashVSR 1.1")
            report = launch(
                [
                    str(runtime),
                    "-u",
                    str(home / "worker.py"),
                    str(src),
                    str(result),
                    str(picture),
                    json.dumps(opts),
                ],
                tmp,
                tmp / "worker.log",
                progress,
                cancel,
                True,
            )
            if "FLASH_READY 1.1" not in report or "FLASH_DONE " not in report:
                raise RuntimeError("FlashVSR 1.1 推理未通过完成检查")
        else:
            video.render(
                src,
                result,
                opts,
                lambda f, t: progress(0.26 + 0.73 * f, "第 2 层  ·  " + t),
                cancel,
                model,
                picture=picture,
            )
        video._check(cancel)
        finished = video.probe(result)
        if finished["frames"] != count or abs(finished["fps"] - float(rate)) > 0.001:
            raise RuntimeError("叠加渲染结果时序不符")
        if os.name == "nt":
            os.rename(result, dst)
        else:
            os.link(result, dst)
    progress(1.0, "叠加导出完成")
    return str(dst)


def preview(base, src, seconds, opts, model, cancel):
    if opts.get("pipeline") == "compat":
        return video.enhance_frame(video.read_frame(src, seconds), opts, model, cancel)
    info = video.probe(src)
    fps = info["fps"]
    idx = round(seconds * fps)
    start = max(0, min(idx - 10, info["frames"] - 21))
    with tempfile.TemporaryDirectory(prefix="moli-preview-") as folder:
        clip = Path(folder) / "context.mp4"
        target = Path(folder) / "pair.mp4"
        video._run(
            video._ff()
            + [
                "-ss",
                f"{start / fps:.9f}",
                "-i",
                str(src),
                "-map",
                "0:V:0",
                "-frames:v",
                "21",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "0",
                "-pix_fmt",
                "yuv420p",
                str(clip),
            ],
            cancel,
        )
        render(
            base,
            clip,
            target,
            dict(opts, codec="h264", bitrate=80, audio=False),
            lambda *args: None,
            cancel,
            model,
        )
        return video.read_frame(target, (idx - start) / fps)
