# 本地模型

本仓库不收录权重。将符合约定的可信 ONNX 模型放在 models 文件夹内，再启动工作台。两个已验证模型都由第三方从 [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) 导出。原项目作者为 Xintao Wang 等，保留 [BSD 3-Clause 许可](LICENSE-Real-ESRGAN.txt)。

| 模型与来源 | 文件 | SHA-256 |
| --- | --- | --- |
| [Real-ESRGAN x2plus](https://huggingface.co/swyrocks/unfade-realesrgan-x2plus-onnx) | realesrgan-x2plus.onnx | 4f17d96ebe9ece84257464c574d93a3cc3e7604da2097815e02952a1c84c1cb9 |
| [Real-ESR General x4v3](https://huggingface.co/techycoder/realesrgan-general-x4v3) | realesr-general-x4v3-dn50.onnx | 152a44621a7906878d0a580c0347e8bcce78bafeb949af99383fba13e81f253a |

小模型的推理速度可能更快，但 4 倍中间画面需要更多缓冲区。高分辨率输入先试 2 倍。模型强度先从 40% 到 60% 比较，尤其留意快速运动时的边缘与人脸。

使用 PowerShell 核对文件。若校验值不同，应重新确认文件来源和版本。

```powershell
Get-FileHash -Algorithm SHA256 .\models\*.onnx
```
