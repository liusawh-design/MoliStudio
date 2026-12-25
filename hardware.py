"""List DXGI adapters in the order used by ONNX Runtime DirectML."""

import ctypes as c
import os, uuid
from pathlib import Path


class Desc(c.Structure):
    _fields_ = [
        ("name", c.c_wchar * 128),
        ("vendor", c.c_uint),
        ("device", c.c_uint),
        ("subsystem", c.c_uint),
        ("revision", c.c_uint),
        ("dedicated", c.c_size_t),
        ("system", c.c_size_t),
        ("shared", c.c_size_t),
        ("luid", c.c_longlong),
        ("flags", c.c_uint),
    ]


def cards():
    if os.name != "nt":
        return []
    ptr = c.c_void_p

    def call(obj, slot, *args):
        types = [type(x) for x in args]
        method = c.WINFUNCTYPE(c.c_long, ptr, *types)(
            c.cast(obj, c.POINTER(c.POINTER(ptr)))[0][slot]
        )
        return method(obj, *args)

    factory = ptr()
    guid = c.create_string_buffer(
        uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le
    )
    if (
        c.WinDLL("dxgi", winmode=0x800).CreateDXGIFactory1(
            c.byref(guid), c.byref(factory)
        )
        != 0
    ):
        return []
    found = []
    try:
        for n in range(32):
            adapter = ptr()
            if call(factory, 12, c.c_uint(n), c.pointer(adapter)) != 0:
                break
            try:
                info = Desc()
                if call(adapter, 10, c.pointer(info)) == 0 and not info.flags & 2:
                    found.append(
                        dict(
                            luid=info.luid,
                            id=n,
                            name=info.name,
                            vendor=info.vendor,
                            gb=round(info.dedicated / (1024**3), 1),
                        )
                    )
            finally:
                call(adapter, 2)
    finally:
        call(factory, 2)
    return found


def layers(base, adapters):
    base = Path(base)
    nr = (base / "Professional/MoliDLSS.exe").exists() and any(
        "RTX" in a["name"].upper() and a["vendor"] == 0x10DE for a in adapters
    )
    f = base / "FlashVSR"
    flash = (
        nr
        and (f / "runtime/Scripts/python.exe").is_file()
        and all(
            (f / "models" / n).is_file()
            for n in (
                "posi_prompt.pth",
                "diffusion_pytorch_model_streaming_dmd.safetensors",
                "TCDecoder.ckpt",
                "LQ_proj_in.ckpt",
            )
        )
        and any(
            a["vendor"] == 0x10DE
            and a["gb"] >= 12
            and any(
                x in a["name"].upper()
                for x in ["RTX 30", "RTX 40", "RTX 50", "RTX A", "ADA", "BLACKWELL"]
            )
            for a in adapters
        )
    )
    return nr, flash


def encoders(codec, options):
    backends = {
        "nvenc": ["-preset", "p5", "-rc", "vbr"],
        "amf": ["-quality", "balanced"],
        "qsv": ["-preset", "medium"],
    }
    for key in options.get("backends", ["nvenc"]):
        if key in backends:
            yield (
                key.upper(),
                [
                    "-c:v",
                    codec + "_" + key,
                    *backends[key],
                    "-pix_fmt",
                    (
                        "p010le"
                        if codec == "hevc"
                        else ("yuv420p" if key == "nvenc" else "nv12")
                    ),
                ],
            )


def order(adapters, device):
    preferred = int(device[4:]) if device.startswith("dml:") else -1
    selected = sorted(adapters, key=lambda a: a["id"] != preferred)
    ids = {0x10DE: "nvenc", 0x1002: "amf", 0x8086: "qsv"}
    return list(
        dict.fromkeys(ids[a["vendor"]] for a in selected if a["vendor"] in ids)
    ) or ["nvenc", "amf", "qsv"]
