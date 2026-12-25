"""Local SDR/CFR pipeline. Audio samples are copied, never synthesized."""

import json
import os
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time
import uuid
from fractions import Fraction
from pathlib import Path

from clarity import finish, protect
import cv2
import numpy as np

_FLAGS = getattr(sp, "CREATE_NO_WINDOW", 0)
_PIPE = sp.PIPE


def _exe(name):
    if getattr(sys, "frozen", False):
        for base in [Path(sys.executable).parent, Path(sys._MEIPASS)]:
            for sub in ("", "bin"):
                candidate = base / sub / (name + (".exe" if os.name == "nt" else ""))
                if candidate.is_file():
                    return str(candidate)
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"未找到 {name}。请将完整 FFmpeg 工具包加入 PATH。")
    return found


def _ff():
    return [_exe("ffmpeg"), "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n"]


def _stop(proc):
    if proc.poll() is None:
        proc.kill()
    proc.wait()
    for stream in (proc.stdin, proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


def _check(cancel):
    if cancel and cancel():
        raise InterruptedError("任务已取消")


def _run(args, cancel=None, timeout=60):
    deadline = time.monotonic() + timeout
    p = sp.Popen(
        args, stdin=sp.DEVNULL, stdout=_PIPE, stderr=_PIPE, creationflags=_FLAGS
    )
    try:
        while True:
            _check(cancel)
            if time.monotonic() > deadline:
                raise TimeoutError("媒体处理超时，请检查文件和磁盘连接")
            try:
                data, err = p.communicate(timeout=0.25 if cancel else timeout)
                break
            except sp.TimeoutExpired:
                continue
        if p.returncode:
            raise RuntimeError(
                err.decode("utf8", "replace").strip()[-1400:] or "媒体处理失败"
            )
        return data
    finally:
        _stop(p)


def _fp(path, *args, cancel=None, timeout=60):
    cmd = [
        _exe("ffprobe"),
        "-v",
        "error",
        "-protocol_whitelist",
        "file,pipe",
        *args,
        str(path),
    ]
    return _run(cmd, cancel, timeout)


def _rate(val):
    try:
        return Fraction(val or 0)
    except (ZeroDivisionError, ValueError):
        return Fraction(0)


def _media(path, cancel=None):
    src = Path(path).resolve(strict=True)
    data = json.loads(
        _fp(src, "-show_streams", "-show_format", "-of", "json", cancel=cancel)
    )
    tracks = data.get("streams", [])
    v = next(
        (
            t
            for t in tracks
            if t["codec_type"] == "video"
            and not t.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not v:
        raise ValueError("文件里没有可读的视频轨道")
    audio = [t for t in tracks if t["codec_type"] == "audio"]
    w, h = v["width"], v["height"]
    rotation = next(
        (a["rotation"] for a in v.get("side_data_list", []) if "rotation" in a), 0
    )
    if rotation % 90:
        raise ValueError("请先将非直角旋转应用到素材")
    if rotation % 180:
        w, h = h, w
    if not (0 < w <= 16384 and 0 < h <= 16384 and w * h <= 4096 * 8192):
        raise ValueError("不支持该视频尺寸")
    fps = float(_rate(v.get("avg_frame_rate")) or _rate(v.get("r_frame_rate")))
    if fps <= 0:
        raise ValueError("无法确定视频帧率")
    seconds = float(v.get("duration") or data.get("format", {}).get("duration") or 0)
    count = int(v.get("nb_frames") or round(seconds * fps))
    depth = re.search(
        r"(?:p|gray|gbrp|p0)(9|10|12|14|16)(?:le|be)", v.get("pix_fmt", "")
    )
    bits = int(v.get("bits_per_raw_sample") or (depth[1] if depth else 8))
    info = dict(
        width=w,
        height=h,
        fps=fps,
        frames=count,
        duration=seconds or count / fps,
        codec=v.get("codec_name", ""),
        bitdepth=bits,
        audio=", ".join(t.get("codec_name", "?") for t in audio),
    )
    return info, v, audio


def probe(path):
    """Inspect without decoding or scanning the entire file."""
    return _media(path)[0]


def _validate(v):
    if (
        v.get("color_transfer") in ("smpte2084", "arib-std-b67")
        or v.get("color_primaries") == "bt2020"
        or v.get("color_space", "").startswith("bt2020")
        or any(
            "DOVI" in sd.get("side_data_type", "") for sd in v.get("side_data_list", [])
        )
    ):
        raise ValueError("当前仅支持 SDR 素材。请先转换 HDR 色彩空间。")
    if v.get("sample_aspect_ratio") not in (None, "1:1", "0:1", "N/A"):
        raise ValueError("请先将素材转换为方形像素")
    if v.get("field_order") in ("tt", "bb", "tb", "bt"):
        raise ValueError("请先对隔行素材去隔行")


def _timing(src, v, cancel):
    # Decode order may differ from presentation order. Validate the entire
    # presentation timeline, allowing only container timestamp quantization.
    data = _fp(
        src,
        "-select_streams",
        "V:0",
        "-show_entries",
        "packet=pts",
        "-of",
        "csv=p=0",
        cancel=cancel,
        timeout=600,
    )
    stamps = np.array(
        [
            int(row.split(b",", 1)[0])
            for row in data.splitlines()
            if re.match(rb"^-?\d+(?:,|$)", row)
        ],
        dtype=np.float64,
    )
    n = len(stamps)
    if not n or (v.get("nb_frames") and int(v["nb_frames"]) != n):
        raise ValueError("无法核对输入帧数或时间戳")
    stamps.sort()
    tick = float(Fraction(v["time_base"]))
    stamps = (stamps - stamps[0]) * tick
    for name in ("r_frame_rate", "avg_frame_rate"):
        rate = _rate(v.get(name))
        if not 0 < rate <= 480:
            continue
        step = 1 / float(rate)
        tolerance = min(step * 0.20, tick * 1.05 + 1e-6)
        if (np.abs(stamps - np.arange(n) * step) <= tolerance).all():
            return n, rate
    raise ValueError("检测到可变帧率或时间戳跳变。为避免音画错位，请先转换为恒定帧率。")


def _matrix(v):
    tag = v.get("color_space")
    if tag in ("bt470bg", "smpte170m", "bt709"):
        return tag
    return "bt709" if max(v["width"], v["height"]) >= 1280 else "smpte170m"


def _decode(src, v, fmt, seek=None):
    cmd = _ff() + ["-protocol_whitelist", "file,pipe", "-threads", "4"]
    if seek is not None:
        cmd += ["-ss", f"{seek:.8f}"]
    cmd += [
        "-i",
        str(src),
        "-map",
        "0:V:0",
        "-an",
        "-sn",
        "-dn",
        "-vf",
        f"scale=in_color_matrix={_matrix(v)}:out_range=full",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        fmt,
        "-threads",
        "3",
    ]
    if seek is not None:
        cmd += ["-frames:v", "1"]
    return cmd + ["-f", "rawvideo", "pipe:1"]


def read_frame(path, seconds):
    src = Path(path).resolve(strict=True)
    info, v, _ = _media(src)
    _validate(v)
    end = max(0, info["duration"] - 1 / info["fps"])
    t = max(0, min(float(seconds), end))
    for seek in (t, max(0, t - 2 / info["fps"])):
        data = _run(_decode(src, v, "bgr24", seek))
        if len(data) == info["width"] * info["height"] * 3:
            return (
                np.frombuffer(data, np.uint8)
                .reshape(info["height"], info["width"], 3)
                .copy()
            )
    raise ValueError("未能读取指定画面")


def output_size(width, height, size=0):
    """size is the desired short edge; use even dimensions for 4:2:0."""
    factor = int(size) / min(width, height) if size else 1
    dims = tuple(max(2, int(x * factor / 2 + 0.5) * 2) for x in (width, height))
    if max(dims) > 16384 or dims[0] * dims[1] > 4096 * 8192:
        raise ValueError("目标分辨率过大，请降低输出尺寸")
    return dims


def _classic(frame, amount, detail):
    # Soft coring attenuates tiny luma fluctuations on flat surfaces.
    # Mild local contrast in the wider band, with a cap to suppress halos.
    y = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
    unit = 257.0 if frame.dtype == np.uint16 else 1.0
    low = cv2.GaussianBlur(y, (5, 5), 0.95)
    edge = cv2.subtract(y, low)
    gate = cv2.absdiff(edge, 0)
    gate *= 1.0 / (unit * (6 if detail else 10))
    np.minimum(gate, 1.0, out=gate)
    gate *= 1.15 if detail else 0.93
    gate -= 0.25 if detail else 0.45
    edge *= gate
    small = cv2.resize(
        low,
        (max(1, y.shape[1] // 4), max(1, y.shape[0] // 4)),
        interpolation=cv2.INTER_AREA,
    )
    context = cv2.resize(cv2.GaussianBlur(small, (5, 5), 1.1), y.shape[::-1])
    edge += cv2.subtract(low, context) * (0.12 if detail else 0.075)
    cap = (12 if detail else 7) * unit
    np.clip(edge, -cap, cap, out=edge)
    edge *= amount
    # Equal changes to all three channels retain chroma outside clipping.
    return cv2.add(
        frame,
        cv2.cvtColor(edge, cv2.COLOR_GRAY2BGR),
        dtype=cv2.CV_16U if frame.dtype == np.uint16 else cv2.CV_8U,
    )


def enhance_frame(frame, options, model=None, cancel=None):
    mode = options.get("mode", "natural")
    amount = min(1.0, max(0.0, float(options.get("strength", 60)) / 100))
    dims = output_size(frame.shape[1], frame.shape[0], options.get("size", 0))
    if mode == "onnx":
        if model is None:
            raise ValueError("请选择可用的本地 ONNX 模型")
        frame = model.process(frame, strength=amount, cancel=cancel)
    elif mode in ("natural", "detail"):
        if amount:
            frame = _classic(frame, amount, mode == "detail")
    else:
        raise ValueError("未知增强模式")
    if dims != frame.shape[1::-1]:
        interp = cv2.INTER_AREA if dims[0] < frame.shape[1] else cv2.INTER_LANCZOS4
        frame = cv2.resize(frame, dims, interpolation=interp)
    return np.ascontiguousarray(finish(frame, options.get("clarity", 0)))


def _encoder(codec, width, height, rate, options, cancel):
    if codec == "prores":
        return [
            "-c:v",
            "prores_ks",
            "-profile:v",
            "3",
            "-pix_fmt",
            "yuv422p10le",
            "-threads",
            "5",
        ], "ProRes 422 HQ"
    if codec not in ("h264", "hevc"):
        raise ValueError("请选择 H.264、HEVC 或 ProRes")
    hevc = codec == "hevc"
    bitrate = int(options.get("bitrate", 12))
    if not 1 <= bitrate <= 1000:
        raise ValueError("请检查目标视频码率")
    common = ["-b:v", f"{bitrate}M", "-g", str(max(1, round(rate * 2)))]
    if options.get("gpu", True):
        from hardware import encoders

        for label, gpu in encoders(codec, options):
            gpu.extend(common)
            try:
                # Test the actual requested dimensions and bit depth, not just
                # whether this FFmpeg build lists NVENC in its encoders.
                _run(
                    _ff()
                    + [
                        "-f",
                        "lavfi",
                        "-i",
                        f"color=s={width}x{height}:r={rate}",
                        "-frames:v",
                        "1",
                        *gpu,
                        "-f",
                        "null",
                        "-",
                    ],
                    cancel,
                    20,
                )
                return gpu, label
            except InterruptedError:
                raise
            except (RuntimeError, TimeoutError):
                pass
    cpu = [
        "-c:v",
        "libx265" if hevc else "libx264",
        "-preset",
        "medium",
        "-threads",
        "6",
        "-pix_fmt",
        "yuv420p10le" if hevc else "yuv420p",
        *common,
    ]
    if hevc:
        cpu += ["-x265-params", "log-level=error:pools=6"]
    return cpu, "CPU（硬件编码不可用）" if options.get("gpu", True) else "CPU"


def _encode(src, tmp, v, audio, dims, fmt, rate, encoder, codec):
    cmd = _ff() + [
        "-f",
        "rawvideo",
        "-pixel_format",
        fmt,
        "-video_size",
        f"{dims[0]}x{dims[1]}",
        "-framerate",
        str(rate),
        "-i",
        "pipe:0",
    ]
    if audio:
        cmd += [
            "-copyts",
            "-itsoffset",
            str(-float(v.get("start_time", 0))),
            "-protocol_whitelist",
            "file,pipe",
        ]
        for index, track in enumerate(audio):
            if not track.get("channel_layout") and track.get(
                "codec_name", ""
            ).startswith("pcm_"):
                layout = {1: "mono", 2: "stereo"}.get(track.get("channels"))
                if not layout:
                    raise ValueError("多声道 PCM 缺少声道布局，请先确认各声道位置")
                cmd += [f"-ch_layout:a:{index}", layout]
        cmd += ["-i", str(src), "-map", "0:v:0", "-map", "1:a", "-c:a", "copy"]
    else:
        cmd += ["-map", "0:v:0", "-an"]
    matrix = _matrix(v)
    cmd += [
        "-vf",
        f"scale=out_color_matrix={matrix}:out_range=tv",
        "-fps_mode",
        "passthrough",
        "-colorspace",
        matrix,
        "-color_range",
        "tv",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-write_tmcd",
        "0",
        *encoder,
    ]
    for name, switch in (
        ("color_transfer", "-color_trc"),
        ("color_primaries", "-color_primaries"),
    ):
        if v.get(name) not in (None, "unknown", "unspecified", "reserved"):
            cmd += [switch, v[name]]
    if codec == "hevc":
        cmd += ["-tag:v", "hvc1"]
    if codec != "prores":
        cmd += ["-movflags", "+faststart"]
    return cmd + [str(tmp)]


def _error_text(handle):
    handle.seek(max(0, handle.tell() - 1400))
    return handle.read().decode("utf8", "replace").strip()


def _stream(
    cmd_in,
    cmd_out,
    count,
    shape,
    dtype,
    options,
    model,
    progress,
    cancel,
    name,
    cmd_ref=None,
):
    frame_bytes = int(np.prod(shape)) * np.dtype(dtype).itemsize
    with tempfile.TemporaryFile() as log_in, tempfile.TemporaryFile() as log_out:
        dec = sp.Popen(
            cmd_in, stdout=_PIPE, stderr=log_in, stdin=sp.DEVNULL, creationflags=_FLAGS
        )
        ref = None
        try:
            if cmd_ref:
                ref = sp.Popen(
                    cmd_ref,
                    stdout=_PIPE,
                    stderr=log_in,
                    stdin=sp.DEVNULL,
                    creationflags=_FLAGS,
                )
            enc = sp.Popen(
                cmd_out,
                stdin=_PIPE,
                stdout=sp.DEVNULL,
                stderr=log_out,
                creationflags=_FLAGS,
            )
            try:
                last = 0

                def frames():
                    for index in range(count):
                        _check(cancel)
                        chunk = dec.stdout.read(frame_bytes)
                        if len(chunk) != frame_bytes:
                            raise RuntimeError(
                                f"视频解码中断，第 {index + 1} 帧。{_error_text(log_in)}"
                            )
                        yield np.frombuffer(chunk, dtype).reshape(shape)

                if options.get("mode") == "flash":
                    outputs = model.stream(frames(), count, options, progress, cancel)
                else:
                    outputs = (
                        enhance_frame(
                            f,
                            dict(options, clarity=0) if ref else options,
                            model,
                            cancel,
                        )
                        for f in frames()
                    )
                written = 0
                for index, output in enumerate(outputs):
                    written += 1
                    if ref:
                        original = ref.stdout.read(frame_bytes)
                        if len(original) != frame_bytes:
                            raise RuntimeError("原片参考帧读取失败")
                        output = protect(
                            np.frombuffer(original, dtype).reshape(shape), output
                        )
                    if ref or options.get("mode") == "flash":
                        output = finish(output, options.get("clarity", 0))
                    _check(cancel)
                    if output.dtype != dtype or output.shape[2:] != (3,):
                        raise ValueError("增强结果的像素格式不匹配")
                    enc.stdin.write(memoryview(output).cast("B"))
                    now = time.monotonic()
                    if now - last > 0.15 or index == count - 1:
                        progress(
                            0.025 + 0.91 * (index + 1) / count,
                            f"{name}  ·  {index + 1} / {count} 帧",
                        )
                        last = now
                if ref and (ref.stdout.read(1) or ref.wait(timeout=60)):
                    raise RuntimeError("原片参考帧数量不符")
                if written != count:
                    raise RuntimeError("增强后的帧数不匹配")
                if dec.stdout.read(1):
                    raise RuntimeError("解码帧数超过时间戳数量，已停止保存")
                if dec.wait(timeout=60):
                    raise RuntimeError("解码失败。" + _error_text(log_in))
                enc.stdin.close()
                progress(0.94, "写入封装索引")
                while enc.poll() is None:
                    _check(cancel)
                    time.sleep(0.08)
                if enc.returncode:
                    raise RuntimeError("编码或音轨封装失败。" + _error_text(log_out))
            except BrokenPipeError as exc:
                raise RuntimeError("编码器提前结束。" + _error_text(log_out)) from exc
            finally:
                _stop(enc)
        finally:
            if ref:
                _stop(ref)
            _stop(dec)


def _verify(tmp, source_v, source_a, dims, count, rate, codec, cancel):
    info, v, audio = _media(tmp, cancel)
    if (
        (info["width"], info["height"]) != dims
        or info["codec"] != codec
        or info["frames"] != count
        or abs(info["fps"] - float(rate)) > 0.001
        or abs(info["duration"] - float(count / rate)) > 0.5 / float(rate)
    ):
        raise RuntimeError("导出视频的帧数、帧率、尺寸或时长与目标不一致")
    if len(source_a) != len(audio):
        raise RuntimeError("音轨数量有变化，已停止保存")
    for before, after in zip(source_a, audio):
        if any(
            before.get(key) != after.get(key)
            for key in ("codec_name", "channels", "sample_rate")
        ):
            raise RuntimeError("音轨格式发生变化")
        if "duration" in before and "duration" in after:
            if abs(float(before["duration"]) - float(after["duration"])) > 0.05:
                raise RuntimeError("音轨长度发生变化")
        start = float(before.get("start_time", 0)) - float(
            source_v.get("start_time", 0)
        )
        if abs(start - float(after.get("start_time", 0))) > 0.05:
            raise RuntimeError("音轨起始时间发生变化")
    # Decode all output frames. Container frame counts alone can include corrupt packets.
    _run(
        _ff()
        + [
            "-threads",
            "6",
            "-i",
            str(tmp),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-f",
            "null",
            "-",
        ],
        cancel,
        max(600, 3 * info["duration"]),
    )


def render(src, dst, options, progress, cancel, model=None, *, picture=None):
    """Render one file and only publish a fully verified, non-overwriting result."""
    _check(cancel)
    src = Path(src).resolve(strict=True)
    dst = Path(dst).absolute()
    if os.path.lexists(dst):
        raise FileExistsError(f"已存在同名文件，未覆盖。{dst.name}")
    codec = options.get("codec", "h264")
    ext = ".mov" if codec == "prores" else ".mp4"
    if dst.suffix.lower() != ext:
        raise ValueError(f"所选编码需要 {ext} 文件")
    progress(0.001, "读取视频和音轨")
    info, v, tracks = _media(src, cancel)
    _validate(v)
    audio = tracks if options.get("audio", True) else []
    progress(0.01, "核对输入帧数与时间戳")
    count, rate = _timing(src, v, cancel)
    width, height = info["width"], info["height"]
    dims = output_size(width, height, options.get("size", 0))
    encoder, label = _encoder(codec, *dims, rate, options, cancel)
    high = (
        info["bitdepth"] > 8
        and codec != "h264"
        and options.get("mode") not in ("onnx", "flash")
        and picture is None
    )
    fmt, dtype = ("bgr48le", np.uint16) if high else ("bgr24", np.uint8)
    dst.parent.mkdir(exist_ok=True, parents=True)
    tmp = dst.with_name(f".moli-{uuid.uuid4().hex}.partial{ext}")
    dv = v
    if picture:
        layer, dv, _ = _media(picture, cancel)
        if (layer["width"], layer["height"], layer["frames"]) != (
            width,
            height,
            count,
        ) or abs(layer["fps"] - float(rate)) > 0.001:
            raise ValueError("DLSS 中间层与原片尺寸、帧率或帧数不一致")
    decode = _decode(picture or src, dv, fmt)
    encode = _encode(src, tmp, v, audio, dims, fmt, rate, encoder, codec)
    try:
        progress(0.025, f"准备编码  ·  {label}")
        _stream(
            decode,
            encode,
            count,
            (height, width, 3),
            dtype,
            options,
            model,
            progress,
            cancel,
            label,
            _decode(src, v, fmt) if picture else None,
        )
        _check(cancel)
        progress(0.96, "核对帧数、音轨与完整解码")
        _verify(tmp, v, audio, dims, count, rate, codec, cancel)
        _check(cancel)
        # A competing render may have created the destination during our job.
        if os.name == "nt":
            os.rename(tmp, dst)
        else:
            os.link(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)
    progress(1.0, "导出完成")
    return str(dst)
