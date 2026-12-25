# Optional GPU integrations

Start with [the basic app](../README.md#quick-start) and run its self-test before adding any of these components. A source checkout should show Compatibility mode.

## ONNX on DirectML or CPU

Choose ONNX and browse for a trusted model or place one in `models/`. See [tested examples and SHA-256 values](../MODELS.md). Moli expects a single floating-point RGB input and output in NCHW layout, scaled by 1× to 4×. It probes a small tile before processing. Select a DXGI adapter to request DirectML explicitly, or choose CPU. The automatic setting permits CPU fallback.

## Experimental DLSS-NR and FlashVSR 1.1

This is a developer integration. The matching native build, NVIDIA components, Python runtime and model weights are separate. A different native build may report different log markers and be rejected by `stack.check_dl`. The reference build used an existing Veyra 2.2.1 development environment. Rebuilding the native component from scratch on another computer is unverified.

1. In a separate copy of the matching [Veyra](https://github.com/Likely7/Veyra-NRVideo) source tree, put `firstpass.cpp` and `MoliDLSS.cmake` together at the root. Include `MoliDLSS.cmake` after the upstream `veyra_engine` target. Configure the upstream dependencies, then build target `MoliDLSS` with CMake in Release mode.
2. Put the resulting headless `MoliDLSS.exe`, matching runtime libraries, shaders and separately obtained NVIDIA components in `Professional/`. No other desktop UI is launched. Verify the first pass before adding the second.
3. For [FlashVSR 1.1](https://huggingface.co/JunhaoZhuang/FlashVSR-v1.1), install the separate CUDA environment below. The last command fetches and verifies about 6.45 GB of model files from Hugging Face and GitHub. Review the upstream notices and [fetch script](../FlashVSR/fetch.py) before downloading.

```powershell
py -3.12 -m venv FlashVSR/runtime
.\FlashVSR\runtime\Scripts\python.exe -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.\FlashVSR\runtime\Scripts\python.exe -m pip install -r FlashVSR/requirements.txt
.\FlashVSR\runtime\Scripts\python.exe FlashVSR/check_windows.py
python FlashVSR/fetch.py
```

The UI checks for a compatible RTX class and at least 12 GB VRAM for the FlashVSR path. The tested card has 16 GB. This is a heuristic. CUDA BF16 support, driver compatibility and free VRAM still matter. Preview a short clip first.

The first pass creates a temporary HEVC video at the input dimensions. FlashVSR uses a Windows adaptation of [Tiny Long](https://github.com/OpenImagingLab/FlashVSR) with masked PyTorch attention, overlapping time windows and tiled processing. Moli uses the aligned original frame to limit changes in regions where restoration disagrees with the source. It then applies the detail control and copies audio from the original if requested. Use a destination with room for the intermediate and final files.

For a packaged build, put the FlashVSR directory beside the app, copy `video.py`, `hardware.py` and `clarity.py` into that directory and create the inference environment in its final location. Do not redistribute third-party binaries without checking their terms.

