# Solstice · 1080p export test

The test uses a synthetic moving pattern with fine lines, lettering and noise. It measures elapsed time for one short export. The Beicheng clips in the gallery came from the creator's production workflow and are outside this test.

| Mode | Time (s) | GPU start (MiB) | GPU peak sample (MiB) |
| --- | ---: | ---: | ---: |
| Sharpen | 9.128 | 2,667 | 2,832 |
| Denoise | 9.924 | 2,666 | 2,901 |
| Real-ESR General x4v3 dn50 | 33.676 | 2,753 | 3,676 |
| Real-ESRGAN x2plus | 93.525 | 3,009 | 4,100 |

- Intel Core i9-10850K, NVIDIA RTX 5060 Ti 16 GB, Windows x64. One fresh Python 3.12.10 process per row. Source environment with FFmpeg 9.0.2 full, ONNX Runtime DirectML 1.24.4. The Windows launcher downloads FFmpeg 9.1 Essentials.
- 960 × 540 H.264, 24 fps, 48 frames, no audio. Output 1920 × 1080 H.264, software encoder, 24 Mb/s setting. Strength 100%, clarity 60%, tile size 384. Both model sessions used DmlExecutionProvider. CPU filters used no model.
- Wall time starts before model construction and ends after export validation. It excludes starting Python, importing modules and generating the sample. The higher native scale of x4v3 does not indicate how much work its smaller network does.
- GPU 0 sampled via nvidia-smi, sleeping 250 ms between queries. These are whole-device readings including other applications. Short spikes may be missed. Even CPU runs saw background fluctuations. Do not use this as a minimum VRAM specification.

## Repeat locally

Use the [source setup](../README.md#run-from-source). Generate Solstice once. Place the two [optional files](../MODELS.md) in models for ONNX tests. Choose one command per run. Each creates a new output file. The script prints elapsed time and frame rate. To track GPU memory, run nvidia-smi in a second terminal.

~~~powershell
python examples/make_demo.py
python examples/benchmark.py sharp
python examples/benchmark.py dn
python examples/benchmark.py x4
python examples/benchmark.py x2
~~~

## 中文说明

用自带的 2 秒测试片逐档实测，各运行一次。计时包含模型加载、逐帧处理、H.264 软件编码和成片检查。测试参数为强度 100%、清晰度 60%、目标 1080p、码率设置 24 Mb/s。采样记录整张显卡的使用量，其他软件会影响结果，瞬时峰值也可能漏采。首页《背城》对比视频由创作者提供，未纳入此测试。
