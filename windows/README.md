# Moli Studio · Windows x64

[Download v0.2.0](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Windows-x64.exe) · [中文使用说明](../README.zh-CN.md) · [Files and SHA-256 values](packages.lock)

Save the launcher in a short, writable local path on Windows 10/11 x64 with .NET Framework 4.8. Keep 2 GB available for setup, plus space for exports. The EXE is unsigned. You can inspect [Start.cs](Start.cs) and [Setup.cs](Setup.cs) or [run the Python source](../README.md#run-from-source). If a dependency reports a missing VC++ DLL, use Microsoft's [Visual C++ x64 redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe).

### Verify the published EXE / 核对启动器

In PowerShell, run the command in the download folder. Compare the printed value with the full digest below. Stop if they differ.

~~~powershell
(Get-FileHash .\MoliStudio-Windows-x64.exe -Algorithm SHA256).Hash
~~~

~~~text
3d718c9478d6e9f586b21eef8ce4d0e329e723a1abe688fee4ac9d2a1d53bb84
~~~

在下载目录运行上面的 PowerShell 命令，核对完整的 SHA-256 值。如果不一致，请停止使用。启动器未进行代码签名。也可直接检查启动器源码或按中文首页说明运行 Python 源码。

### First launch

- The launcher carries the application code and a silent generated test clip. **Download & launch** fetches embedded Python 3.12.10, FFmpeg 9.1 Essentials from Gyan, and pinned Windows wheels from PyPI. Optional [ONNX models](../MODELS.md) come from Hugging Face. Each file must match its pinned size and SHA-256 before extraction. Component licenses remain in the runtime or downloaded archives.
- This is an online bootstrapper. Startup after setup works offline. Nothing is added to the system PATH. Installation files live in Moli-0.2.0 next to the launcher. The app saves preferences using Windows QSettings. To move the working installation, move the EXE and that folder together.
- Retry reuses validated files. If the model download fails, select built-in filters and retry. You can load trusted ONNX files later. DLSS-NR and FlashVSR need [additional components](../docs/advanced.md).
- Keep exports and custom models outside the runtime folder. For a clean setup, close the app, back up any files you saved there, and start a copy of the launcher from a new empty folder.

### Build

With the [source environment](../README.md#run-from-source) active, use the .NET Framework x64 C# compiler on Windows. The build generates Solstice if it is missing from dist. Build in a clean checkout.

~~~powershell
python windows/build.py
~~~

The output is dist/MoliStudio-Windows-x64.exe. Independent builds can have different hashes. The --self-test flag exercises the basic pipeline in a new folder. In a separate new folder, --direct-test selects the small model and first DirectML adapter. Both flags perform setup automatically, including network access, when the runtime is absent. An exit code of zero indicates that the five-frame preview and export check passed.
