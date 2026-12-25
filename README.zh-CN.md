# 茉莉 Moli Studio

在 Windows 本地增强视频。先看清一帧，再决定整批怎么导出。

[**下载 Windows 64 位启动器**](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Windows-x64.exe) · [下载 30 秒动态对比](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Beicheng-1080p.mp4) · [English](README.md) · [源码](https://github.com/liusawh-design/MoliStudio/archive/refs/tags/v0.2.0.zip)

[![《背城》动态对比，上排全景，下排局部](docs/beicheng-preview.webp)](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Beicheng-1080p.mp4)

*《背城》创作者提供的原片和最终成片。左侧 480p，右侧 4K，下排放大同一区域。茉莉的独立实测见下方[导出用时](#导出用时)。*

## 快速开始

1. 把 [MoliStudio-Windows-x64.exe](https://github.com/liusawh-design/MoliStudio/releases/download/v0.2.0/MoliStudio-Windows-x64.exe) 保存到单独的可写文件夹，双击后点「下载并启动」。无需单独安装 Python 或 FFmpeg。
2. 初次体验可选轻量模型 Real-ESR General x4v3。也可选「仅用内置滤镜」。模型下载失败时切换到内置滤镜重试，已校验的组件会保留。
3. 测试片 Solstice 自动打开后，点「渲染预览」查看太阳周围的刻度。轮廓有白边时，调低细节清晰度。到「导出设置」选尺寸，点「批量导出」。默认保存到原片旁的 Moli 文件夹。

首次需联网下载约 300 MB 组件，选装模型另需 5 或 67 MB。预留 2 GB 空间，之后将启动器和 Moli-0.2.0 文件夹放在一起即可离线使用。启动器未签名，可查看[校验值及安装源码](windows/README.md)。[从源码运行](#构建与测试) · [反馈显卡测试结果](https://github.com/liusawh-design/MoliStudio/issues/new?template=hardware.md)

## 导出用时

| 处理方式 | 48 帧总耗时 | 平均帧/秒 | 整卡显存增量 |
| --- | ---: | ---: | ---: |
| 细节锐化 · CPU | 9.1 秒 | 5.26 | — |
| 自然降噪 · CPU | 9.9 秒 | 4.84 | — |
| Real-ESR General x4v3 · DirectML | 33.7 秒 | 1.43 | +923 MiB |
| Real-ESRGAN x2plus · DirectML | 93.5 秒 | 0.51 | +1,091 MiB |

使用 i9-10850K 和 RTX 5060 Ti 16 GB，每档各测一次。将 2 秒、24 帧/秒的 Solstice 从 960 × 540 导出至 1920 × 1080，计入模型加载、H.264 软件编码和成片检查。显存增量取整张显卡采样峰值减起始值，含其他程序的波动。长视频速度可能不同。[完整测试方法](docs/benchmark.md)

## 更多同帧对比

![《背城》第2集，七七 · 面部与发丝，左侧 480p 原片与右侧 4K 成片](docs/beicheng-qiqi.jpg)

**《背城》原片与成片对比**　左侧为 856 × 480 原始素材，右侧为 3840 × 2160 最终成片。先看七七的发丝和眼睫，再对照下排金框区域的放大细节。

这 15 组同帧图由《背城》创作者提供，统一放在茉莉风格的展示框中。右侧取自已有的 4K 成片，未用当前版本重新渲染。[剧照说明](NOTICE.md)

**第 66 集 · 暮色万家**　对照薄翼上的接缝、远处的楼顶和街灯。点击图片可查看大图。

![《背城》第66集，暮色万家，左侧 480p 原片与右侧 4K 成片](docs/beicheng-dusk.jpg)

<details>
<summary>人物、机械与局部细节 · 5 张</summary>

**02   ·   阿野 · 眼神与肤质　／　第 2 集**

![《背城》第2集，阿野 · 眼神与肤质，左侧 480p 原片与右侧 4K 成片](docs/beicheng-aye.jpg)

**03   ·   机械臂 · 金属关节　／　第 2 集**

![《背城》第2集，机械臂 · 金属关节，左侧 480p 原片与右侧 4K 成片](docs/beicheng-arm.jpg)

**04   ·   机车 · 镜片与管线　／　第 1 集**

![《背城》第1集，机车 · 镜片与管线，左侧 480p 原片与右侧 4K 成片](docs/beicheng-mech.jpg)

**05   ·   垂天兽 · 鳞片与翼膜　／　第 1 集**

![《背城》第1集，垂天兽 · 鳞片与翼膜，左侧 480p 原片与右侧 4K 成片](docs/beicheng-dragon.jpg)

**06   ·   高架桥 · 城市远景　／　第 2 集**

![《背城》第2集，高架桥 · 城市远景，左侧 480p 原片与右侧 4K 成片](docs/beicheng-viaduct.jpg)

</details>

<details>
<summary>云端交通与深蓝机舱 · 4 张</summary>

**08   ·   云上飞驰　／　第 73 集**

![《背城》第73集，云上飞驰，左侧 480p 原片与右侧 4K 成片](docs/beicheng-race.jpg)

**09   ·   跨城车队　／　第 68 集**

![《背城》第68集，跨城车队，左侧 480p 原片与右侧 4K 成片](docs/beicheng-convoy.jpg)

**10   ·   深蓝机舱　／　第 30 集**

![《背城》第30集，深蓝机舱，左侧 480p 原片与右侧 4K 成片](docs/beicheng-blue.jpg)

**11   ·   悬空环轨　／　第 73 集**

![《背城》第73集，悬空环轨，左侧 480p 原片与右侧 4K 成片](docs/beicheng-rail.jpg)

</details>

<details>
<summary>重甲、飞跃与云海 · 4 张</summary>

**12   ·   重甲出动　／　第 66 集**

![《背城》第66集，重甲出动，左侧 480p 原片与右侧 4K 成片](docs/beicheng-armor.jpg)

**13   ·   高空飞跃　／　第 38 集**

![《背城》第38集，高空飞跃，左侧 480p 原片与右侧 4K 成片](docs/beicheng-jump.jpg)

**14   ·   风暴航线　／　第 73 集**

![《背城》第73集，风暴航线，左侧 480p 原片与右侧 4K 成片](docs/beicheng-storm.jpg)

**15   ·   云海之城　／　第 64 集**

![《背城》第64集，云海之城，左侧 480p 原片与右侧 4K 成片](docs/beicheng-sky.jpg)

</details>

## 第一次使用

1. 将视频拖入窗口，或点击左侧的加号。文件夹按钮会导入该目录的视频，跳过子目录和重复项。左侧可选择当前查看的片段，移除任务不会删除文件。
2. 右侧先选择处理方式和增强模型，拖动下方时间轴找到有眼睛、头发或小字的一帧。移动时间轴会使上次预览失效。
3. 点击“渲染预览”。第一次加载模型需要等待，结果出来前只显示原片。渲染完成会自动放大到两倍，左右显示同一位置，拖动任意一侧可以同步平移。上方的“原片”“对比”“增强后”可以分别查看，点“对比”可拖动分割线。“放大对比”回到并排视图。滚轮可以调节缩放比例。
4. 增强强度控制模型结果的混合比例。细节清晰度控制最后的局部锐化，默认为 60%，设为 0 可关闭。渲染后拖动清晰度可以马上查看变化。人像偏硬时可试 25% 到 40%。双层模式会参照同一帧原片限制大幅改动，仍需检查口型、人脸和字幕。不能保证还原拍摄时不存在的细节。
5. 打开右侧“导出设置”。默认保持原片尺寸，要把 720p 放大到 1080p，请在此选择 1080p。H.264 适合分享，HEVC 更省空间，ProRes 适合后期。勾选保留原声直接复制音轨。默认输出到原片旁的 Moli 子目录，遇到重名自动编号。
6. 点击批量导出或按 Ctrl+Enter。进度条显示整个队列的进度。取消后已完成的文件仍会保留。失败请打开“任务记录”。
7. 按 F1 打开可搜索指南。把鼠标放在按钮上可看提示，问号可以直接跳到对应说明。右上角地球图标旁可切换语言，保留当前素材和设置。导出时语言和参数会暂时锁定。

### 用内置锐化试跑

启动器自带测试片。源码用户可运行 [测试片脚本](examples/make_demo.py) 生成 Solstice.mp4，导入后选择细节锐化，点击“渲染预览”。拖动分割线，检查太阳周围的细线和文字。这个例子无需下载模型。

## 设备与性能

- 双层增强按 DLSS-NR → FlashVSR 1.1 Tiny Long → 原片校准和清晰度处理 → 封装的顺序工作。检测到符合条件的 RTX 和完整组件时默认启用。第一层必须成功，不会在运行失败时自动跳过。后台由无界面的 MoliDLSS.exe 执行，无需安装或打开旧版界面。也可自行切换第二层的算法。
- 如果未检测到 RTX 或本机缺少第一层，工作台会明确选择兼容模式。兼容模式不执行 DLSS 或 FlashVSR。可通过 ONNX 选用 DirectML，手工指定 Windows DXGI 适配器编号，或使用 CPU。自然降噪和细节锐化直接用 CPU。DirectML 需要驱动和支持相应算子的设备。自动选择时允许使用 CPU，指定显卡时初始化失败会提示。
- 硬件编码按检测到的设备试编一帧，支持 NVIDIA NVENC、AMD AMF 和 Intel QSV 路径。最终硬件编码不可用时使用软件编码。显卡编码与模型推理互相独立。本机验证了 RTX 5060 Ti 的 NVIDIA 路径、DirectML 和 CPU。AMD 和 Intel 尚未真机实测，不能保证所有显卡、驱动、模型及尺寸的组合都能工作。
- FlashVSR 使用 CUDA BF16。为限制显存风险，界面根据型号和显存初筛可用设备，建议使用 16 GB 或更大显存，部分移动显卡或多卡机器可能需要兼容模式。未对全部型号进行实机验证。此实现用 PyTorch 分块计算注意力，保留 128 token 块掩码，未使用官方稀疏 CUDA 算子。720p 短片也可能需要数分钟。按目标分辨率处理，最多 900 万像素，分块融合，时间窗口重叠 8 帧，末帧补齐后按实际帧数裁切。预览使用局部片段，和整片处理有差异。
- 限制为恒定帧率、逐行扫描、方形像素的 SDR 视频。双层路径含 HEVC 中间文件，处理为 8 位，需要预留空间。默认复制原声，不复制字幕轨和时间码。用高位深编码器无法恢复中间失去的精度。
- 语言包覆盖主工作台、按钮和操作指南。部分译文来自本地机器翻译，已做术语修订和完整性检查，尚未逐项经过母语审校。系统文件对话框、外部工具、诊断原文和日志可能保留原语言。显示个别文字可能需要系统语言字体。

## 语言列表

简体中文、繁體中文、English、日本語、한국어、Español、Français、Deutsch、Português、Italiano、Русский、العربية、हिन्दी、Türkçe、Bahasa Indonesia、ไทย、Tiếng Việt、Bahasa Melayu、Nederlands、Polski、Українська、فارسی、עברית、Svenska、Dansk、Norsk、Suomi、Ελληνικά、Čeština、Magyar、Română、বাংলা、اردو、தமிழ்、తెలుగు、मराठी、Kiswahili、Български、Hrvatski、Slovenčina、Српски、Català、Lietuvių、Eesti、Latviešu

## 构建与测试

源码版需要 Python 3.12 x64 和完整 FFmpeg，确保 ffmpeg 和 ffprobe 都在 PATH 中。也可解压源码后双击 Start-Moli.cmd，首次启动联网安装 Python 依赖。

使用 Python 3.12、Windows x64 和完整 FFmpeg 及 ffprobe，将二者加入 PATH。本机使用 FFmpeg 9.0.2。兼容模式可直接从源码运行，无需额外的 DLSS 或 FlashVSR 运行时。要使用 ONNX，将可信模型放到 models/，参考 [模型说明](MODELS.md)。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe studio.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller MoliWorld.spec
~~~

可选的真实模型测试使用环境变量 MOLI_TEST_ONNX 指向可信 ONNX。打包后把模型放在 dist/MoliWorld/models 下。MoliWorld.exe --compat-test 使用 CPU 和 ONNX。--direct-test 使用第一个 DirectML 适配器和 ONNX。--self-test 使用默认模式渲染并导出合成短片，退出码为零代表成功。

## 额外配置双层模式

### 原生第一层

使用具备 NR 支持的 [Veyra](https://github.com/Likely7/Veyra-NRVideo) 2.2.1 对应源码和匹配的本地运行环境。本机以已有的 2.2.1 测试构建进行验证。在该工程的独立构建副本中将 firstpass.cpp 放到根目录，并在定义 veyra_engine 后引入随附的 MoliDLSS.cmake。按上游方式设置依赖和构建目录，执行以下命令。

```powershell
cmake --build <已有构建目录> --config Release --target MoliDLSS
```

把 MoliDLSS.exe 放在 Professional/ 下，与匹配的 Veyra 运行库、着色器及依法取得的 NVIDIA 组件同目录。不要复制旧版图形程序。该辅助程序根据现有版本日志严格校验，升级引擎时需复核 stack.py 中的标记。未在全新电脑上复现该原生构建。

### 推理环境

```powershell
python -m venv FlashVSR/runtime
.\FlashVSR\runtime\Scripts\python.exe -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.\FlashVSR\runtime\Scripts\python.exe -m pip install -r FlashVSR/requirements.txt
python FlashVSR/fetch.py
.\.venv\Scripts\python.exe studio.py
```

fetch.py 仅手动执行，从上游下载并校验四个文件。额外的 ONNX 方案见 [MODELS.md](MODELS.md)。


打包后要把 FlashVSR 源码目录复制到 dist/MoliWorld/，并将 video.py、hardware.py、clarity.py 一起放入其 FlashVSR/ 子目录。在最终目录创建独立运行环境并校验权重。Professional/ 只需要原生第一层及其依赖。新的运行目录不得放入旧版界面程序。

仓库不附带模型权重、完整原片、FFmpeg 或 NVIDIA 组件。主工作台采用 GNU GPL v3，第三方代码见 NOTICE.md。发布二进制前需单独核对分发条件。尚未在全新电脑上重建外部原生组件。
