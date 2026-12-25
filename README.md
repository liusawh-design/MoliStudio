<div align="center">

# Moli Studio · 茉莉

**Enhance video locally on Windows. Check one frame before exporting a batch.**

[**Download for Windows x64**](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Windows-x64.exe) · [30-second MP4](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Beicheng-1080p.mp4) · [简体中文](README.zh-CN.md) · [Source](https://github.com/liusawh-design/MoliStudio/archive/refs/tags/v0.2.0.zip)

![Windows x64](https://img.shields.io/badge/Windows-x64-37344f) ![UI languages](https://img.shields.io/badge/UI_languages-45-58417a) [![License](https://img.shields.io/badge/license-GPLv3-37344f)](LICENSE)

</div>

[![Beicheng · 480p source and 4K master in motion, detail crops below](docs/beicheng-preview.webp)](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Beicheng-1080p.mp4)

*Beicheng · 480p source on the left, finished 4K master on the right. The creator supplied both versions. See the [Solstice test](#export-times) for Moli's measured results.*

## Quick start

1. Save [MoliStudio-Windows-x64.exe](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Windows-x64.exe) in its own writable folder. Double-click it and select **Download & launch**. No separate Python or FFmpeg installation is needed.
2. Try **Real-ESR General x4v3** for a lightweight AI model. Choose **Built-in filters only** to skip model downloads. If the model host is unreachable, switch to filters and retry.
3. In the included *Solstice* clip, click **Render preview**. Compare the ticks around the sun. Lower **Detail clarity** if you see bright edges. Choose **Output** to change resolution, then **Export queue**. By default files go into a new Moli folder beside the source.

**First run** requires internet for about 300 MB of components plus 5 or 67 MB for the optional model. Allow 2 GB free. Keep the EXE beside the Moli-0.2.0 folder for offline use. The launcher is unsigned. [Verify the download](windows/README.md) · [Run from source](#run-from-source) · [Share a GPU test](https://github.com/liusawh-design/MoliStudio/issues/new?template=hardware.md)

Moli Studio is a local Windows video enhancer for editors who need to check faces, captions and fine edges before committing to a batch. Drop in a clip, pick a frame and render a preview. Pan both views together to spot over-sharpened skin, broken letters or halos.

- **Keep footage on your PC.** Processing runs locally. The app requires no account and does not upload clips.
- **Compare the same pixels.** Use a split view or synchronized side-by-side crops. Adjust detail clarity on a cached preview without running the model again.
- **Protect the original.** Exports use new filenames. Moli checks timing, frame counts, selected audio tracks and output decoding before saving.
- **Work in your language.** Switch between [45 interface languages](README.zh-CN.md#语言列表). Press F1 for searchable guidance.

## Export times

| Processing | 48 frames | Frames/s | GPU memory change¹ |
| --- | ---: | ---: | ---: |
| Sharpen · CPU | 9.1 s | 5.26 | — |
| Denoise · CPU | 9.9 s | 4.84 | — |
| Real-ESR General x4v3 · DirectML | 33.7 s | 1.43 | +923 MiB |
| Real-ESRGAN x2plus · DirectML | 93.5 s | 0.51 | +1,091 MiB |

One run per mode on an i9-10850K and RTX 5060 Ti 16 GB. Each export of the 2-second Solstice test pattern goes from 960 × 540 to 1920 × 1080. Timings include model setup, software H.264 encoding and output checks. Longer clips may perform differently.

¹ Peak sampled **whole GPU** use minus its starting value, including other applications. [Method and settings](docs/benchmark.md)

## Beicheng frame gallery

![Beicheng, episode 2 · Qiqi · Face and hair · 480p source at left and 4K master at right](docs/beicheng-qiqi.jpg)

**Beicheng (《背城》) · Source and final master**

Compare the 856 × 480 source on the left with the 3840 × 2160 master on the right. The lower row enlarges the gold boxes so you can inspect Qiqi’s hair and eyelashes.

The creator of *Beicheng* supplied these 15 frame comparisons. The 4K panels come from the finished production and were not re-rendered with this release. [Image credits](NOTICE.md)

**Episode 66 · City lights at dusk** — Follow the seams in the canopy, then compare the distant rooftops and streetlights. Open any image for a closer look.

![Beicheng, episode 66 · City lights at dusk · 480p source at left and 4K master at right](docs/beicheng-dusk.jpg)

<details>
<summary>Faces, machinery and detail crops · 5 images</summary>

**02   ·   Aye · Eyes and skin   ·   Ep. 02**

![Beicheng, episode 2 · Aye · Eyes and skin · 480p source at left and 4K master at right](docs/beicheng-aye.jpg)

**03   ·   Mechanical arm · Metal joints   ·   Ep. 02**

![Beicheng, episode 2 · Mechanical arm · Metal joints · 480p source at left and 4K master at right](docs/beicheng-arm.jpg)

**04   ·   Mech · Lenses and cables   ·   Ep. 01**

![Beicheng, episode 1 · Mech · Lenses and cables · 480p source at left and 4K master at right](docs/beicheng-mech.jpg)

**05   ·   Sky dragon · Scales and wings   ·   Ep. 01**

![Beicheng, episode 1 · Sky dragon · Scales and wings · 480p source at left and 4K master at right](docs/beicheng-dragon.jpg)

**06   ·   Viaduct · Distant architecture   ·   Ep. 02**

![Beicheng, episode 2 · Viaduct · Distant architecture · 480p source at left and 4K master at right](docs/beicheng-viaduct.jpg)

</details>

<details>
<summary>Skyways and the underwater chamber · 4 images</summary>

**08   ·   Racing above the clouds   ·   Ep. 73**

![Beicheng, episode 73 · Racing above the clouds · 480p source at left and 4K master at right](docs/beicheng-race.jpg)

**09   ·   Cross-city convoy   ·   Ep. 68**

![Beicheng, episode 68 · Cross-city convoy · 480p source at left and 4K master at right](docs/beicheng-convoy.jpg)

**10   ·   Deep blue chamber   ·   Ep. 30**

![Beicheng, episode 30 · Deep blue chamber · 480p source at left and 4K master at right](docs/beicheng-blue.jpg)

**11   ·   Skyway loop   ·   Ep. 73**

![Beicheng, episode 73 · Skyway loop · 480p source at left and 4K master at right](docs/beicheng-rail.jpg)

</details>

<details>
<summary>Heavy armor, the jump and the cloud city · 4 images</summary>

**12   ·   Heavy armor   ·   Ep. 66**

![Beicheng, episode 66 · Heavy armor · 480p source at left and 4K master at right](docs/beicheng-armor.jpg)

**13   ·   High-altitude jump   ·   Ep. 38**

![Beicheng, episode 38 · High-altitude jump · 480p source at left and 4K master at right](docs/beicheng-jump.jpg)

**14   ·   Storm route   ·   Ep. 73**

![Beicheng, episode 73 · Storm route · 480p source at left and 4K master at right](docs/beicheng-storm.jpg)

**15   ·   City above the clouds   ·   Ep. 64**

![Beicheng, episode 64 · City above the clouds · 480p source at left and 4K master at right](docs/beicheng-sky.jpg)

</details>

## Run from source

For development, use Windows x64. The built-in filters run without model weights or a dedicated GPU. Install [Python 3.12](https://www.python.org/downloads/windows/) and a [full FFmpeg build](https://ffmpeg.org/download.html#build-windows) with both `ffmpeg` and `ffprobe` on PATH. We tested FFmpeg 9.0.2 with libx264, libx265 and prores_ks.

[Download the source ZIP](https://github.com/liusawh-design/MoliStudio/archive/refs/heads/main.zip), extract it and double-click **Start-Moli.cmd**. On first run it creates a local Python environment and fetches the packages listed in [requirements.txt](requirements.txt). You can also run the equivalent commands in PowerShell.

```powershell
git clone https://github.com/liusawh-design/MoliStudio.git
cd MoliStudio
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py
```

## Try the demo

The launcher includes Solstice.mp4. From a source checkout, generate a moving test pattern with fine lines, small text and controlled noise. No sample download or personal footage is needed.

```powershell
.\.venv\Scripts\python.exe examples\make_demo.py
.\.venv\Scripts\python.exe studio.py Solstice.mp4
```

1. Select **Sharpen** and click **Render preview**. Before rendering, the viewer only shows the source.
2. Click **Compare** and drag across the sun. Check the fine tick marks at its rim. Try lowering **Detail clarity** until the outlines look natural.
3. Pick **Output** to change the resolution. The default preserves the source dimensions. **Export queue** saves to a nearby `Moli` folder unless you choose another location.

## Choose a processing path

| Path | What it does | What you need |
| --- | --- | --- |
| Built-in filters | Denoise or sharpen, adjust clarity and resize | CPU and FFmpeg |
| Local ONNX | Frame-by-frame restoration with a model of your choice | [Compatible ONNX file](MODELS.md), CPU or DirectML |
| DLSS-NR + FlashVSR 1.1 | Temporal restoration with source-guided detail protection | [Separate native helper, NVIDIA runtime, CUDA and weights](docs/advanced.md) |

Hardware video encoding is independent of model inference. Moli probes NVENC, AMF or Quick Sync as applicable and tries software encoding if the requested configuration is unavailable. **NVIDIA and CPU paths have been tested locally. AMD and Intel hardware reports are welcome.** A successful first pass is mandatory in dual mode.

### What to expect

- Input is limited to progressive, constant-frame-rate SDR with square pixels. Export H.264, HEVC or ProRes HQ. Audio can be copied if the container supports it. Subtitle tracks and timecode are omitted.
- The experimental dual path works in 8-bit and needs temporary disk space. A 120-frame 720p60 clip took about 160 seconds end to end on one RTX 5060 Ti 16 GB. This includes model startup and validation. Longer clips and larger frames can take substantially more time.
- A short preview can differ from the final export. Check expressions, text and motion. A model can invent texture. Translations are partly machine-assisted and still need native review.

## Help improve Moli

A repeatable hardware report is especially useful. Try **Solstice** and [post your GPU, driver, mode, timing and result](https://github.com/liusawh-design/MoliStudio/issues/new?template=hardware.md). You can also [correct an interface translation](CONTRIBUTING.md) or [report a bug](https://github.com/liusawh-design/MoliStudio/issues/new?template=bug.md). If Moli helps with your footage, a star makes the project easier to find again.

[Development and tests](CONTRIBUTING.md) · [Advanced setup](docs/advanced.md) · [Project notices](NOTICE.md) · [GPL v3](LICENSE)

Moli builds on [FFmpeg](https://ffmpeg.org/), [ONNX Runtime](https://onnxruntime.ai/), [Veyra](https://github.com/Likely7/Veyra-NRVideo) and [FlashVSR](https://github.com/OpenImagingLab/FlashVSR). Third-party code retains its own notices. This repository does not include proprietary runtimes, pretrained weights or the full source footage.
