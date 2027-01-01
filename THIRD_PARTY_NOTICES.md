# Third-party notices

GameTranslator uses the components below. Their licenses apply to those components. Release builds exclude speech and translation model weights. Optional speech downloads remain subject to their upstream licenses. Model and library authors retain their respective rights.

| Component | Source | License |
| --- | --- | --- |
| Desktop card styling inspiration | [Fluffy Hound 44 by byllzz](https://uiverse.io/byllzz/fluffy-hound-44) | MIT, see [license](licenses/Uiverse-byllzz-MIT.txt). Adapted for Qt. |
| Peel Listen 1, 71 MB English model | [Model card](https://huggingface.co/BananaPeelLabs/peel-listen-1) | Apache 2.0 |
| TinyASR WebAssembly and en-fa model | [Source](https://github.com/dkaraush/tinyasr), [model card](https://huggingface.co/TelegramMessenger/TinyASR) | Apache 2.0 |
| Silero VAD | [Source](https://github.com/snakers4/silero-vad) | MIT |
| sherpa-onnx | [Source](https://github.com/k2-fsa/sherpa-onnx) | Apache 2.0 |
| llama.cpp CPU runtime | [Source, build b13869](https://github.com/ggml-org/llama.cpp/tree/b13869) | MIT; see also bundled LLVM OpenMP license |
| PySide6 / Qt / Shiboken | [Qt licensing](https://doc.qt.io/qtforpython-6/licenses.html) | LGPL 3 or applicable alternative terms |
| Python | [License](https://docs.python.org/3/license.html) | PSF license |
| PyAudioWPatch / PortAudio | [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch), [PortAudio](https://github.com/PortAudio/portaudio) | See included license texts |
| Wasmtime, NumPy and other Python dependencies | [Wasmtime](https://github.com/bytecodealliance/wasmtime), [NumPy](https://github.com/numpy/numpy) | See the installed distribution license texts |

License texts are in `licenses/` and, in the installer, `licenses/python-packages/`. The installer uses separate Qt DLLs and Python bindings. Users may replace compatible LGPL components with their own builds. Qt source is available from [Qt source repositories](https://code.qt.io/cgit/qt/qtbase.git/) and [Qt for Python source](https://code.qt.io/cgit/pyside/pyside-setup.git/). See the [LGPL obligations](https://www.qt.io/licensing/open-source-lgpl-obligations) for redistribution details. Qt may include additional third-party notices in its [license documentation](https://doc.qt.io/qt-6/licenses-used-in-qt.html).

The included TinyASR module was built from revision `c2e03f26442ab2e4b9e14c3919a85eede2f86d84`. The bundled TinyASR and Silero compressed files match the SHA-256 values published by TelegramMessenger on Hugging Face. Peel ONNX files were checked against the model repository's Git LFS SHA-256 values.

GameTranslator's own source is distributed under the [MIT License](LICENSE). Third-party components remain subject to their respective licenses. These notices are an attribution inventory and are not legal advice.
