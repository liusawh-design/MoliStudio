# Contributing to Moli Studio

Small fixes with a reproducible example are welcome. For a new feature, open an issue explaining the editing problem and how someone can tell the change worked.

## Three ways to help

1. **Try a new GPU.** Generate [Solstice](README.md#try-the-demo) and use the hardware report template. Include the selected inference device and the final encoder separately. A successful encode alone does not establish GPU model inference.
2. **Review your language.** Open `languages.json`, find the language under `data`, and update the affected strings without renaming keys. Check the compact window, the F1 guide and any long labels. Please describe the before and after wording.
3. **Reproduce an export bug.** Give the input frame rate, codec, audio type and steps. Use a synthetic clip when possible. Remove private paths, credentials and personal footage from reports and screenshots.

## Run checks

Use the [Windows setup](README.md#run-from-source). Run these commands in the project root.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe studio.py --self-test
```

The optional real-model test uses `MOLI_TEST_ONNX` set to an absolute path to a trusted local model. The desktop self-test creates a five-frame test clip and exercises preview, the clarity slider, export and validation. With a model installed, `--compat-test` selects CPU ONNX and `--direct-test` requests the first available adapter. Check which devices are available before interpreting results.

For the first-run launcher, follow [these build steps](windows/README.md). For the basic desktop build, install PyInstaller in the same environment and run `python -m PyInstaller MoliWorld.spec` with that interpreter. The packaged application still needs FFmpeg on PATH. For other dependencies, see [advanced setup](docs/advanced.md).

Keep pull requests focused. Do not include weights, private footage, build directories, third-party runtime files or generated videos. Include test results and note any hardware you could not test. Contributions should be compatible with the [project license](LICENSE) and preserve third-party notices.
