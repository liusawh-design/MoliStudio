# 第三方说明

主工作台使用 Python、[PySide6 / Qt](https://doc.qt.io/qtforpython-6/licenses.html)、[OpenCV](https://github.com/opencv/opencv)、[NumPy](https://numpy.org/)、[ONNX Runtime](https://github.com/microsoft/onnxruntime) 和 [DirectML](https://github.com/microsoft/DirectML)。发行构建工具为 [PyInstaller](https://pyinstaller.org/)。各项依赖的许可与通知以其具体发行版本为准。

[FFmpeg](https://ffmpeg.org/legal.html) 与 ffprobe 通过独立进程执行，用户单独安装。本源码仓库不附带 FFmpeg、Qt、GPU 驱动、编解码器或模型二进制。模型说明和署名见 MODELS.md。

DLSS 第一层的 firstpass.cpp 基于 [Veyra](https://github.com/Likely7/Veyra-NRVideo) 2.2.1 的 tools/export_probe，按 GPLv3 提供。MoliDLSS 与匹配的外部运行组件只用于双层模式。此源码包不随附 NVIDIA NGX、DLSS 模型、Veyra 二进制、第三方 QML 或运行时。

FlashVSR/ 下的 wan.py、tiny.py、utils.py、TCDecoder.py 源自 [OpenImagingLab/FlashVSR](https://github.com/OpenImagingLab/FlashVSR/tree/0d403ee351905cb1d5eb802855cc4c1f0f4cf929)，保留 [Apache 2.0 许可](FlashVSR/LICENSE-FlashVSR.txt)。修改包括精简推理路径、PyTorch SDPA 掩码实现、独立加载模型、视频分窗和流式编码接入。模型来自 [JunhaoZhuang/FlashVSR-v1.1](https://huggingface.co/JunhaoZhuang/FlashVSR-v1.1) 与对应提交中的提示张量。推理依赖 PyTorch、einops、safetensors 及 tqdm。下载工具使用系统 curl，程序不会自动下载。


语言包的部分译文在开发阶段通过 [MADLAD-400](https://huggingface.co/google/madlad400-3b-mt)、CTranslate2 和 OpenCC 生成，并进行编辑。应用内不包含翻译模型，也不会调用翻译服务。

## 《背城》剧照 / Beicheng stills

`docs/beicheng-*.jpg`、首页动态预览和发布页演示视频中的《背城》画面由创作者提供，用于对照原始素材和最终成片，相关画面权利归原权利人所有。软件的 GPL 许可不涵盖这些影视画面。仓库不含完整原片。

The film imagery from *Beicheng* in `docs/beicheng-*.jpg`, the animated preview and release demo videos was supplied by the creator to compare the source footage with the final master. Rights remain with the respective rights holders. The software's GPL license does not cover this imagery. Full source videos are excluded.
