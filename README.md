# GameTranslator

**v0.1.0-beta · Windows 11 · English → Persian subtitles**

[فارسی](README.fa.md) · [Third-party licenses](THIRD_PARTY_NOTICES.md)

GameTranslator captures Windows playback audio through WASAPI loopback, recognizes English speech locally, and displays Persian subtitles in a movable floating overlay. It is a beta. Recognition and translation can make mistakes, and overlay visibility depends on the game and display mode.

## Install

Download the Windows x64 setup EXE from the repository's Releases page and run it. It installs for the current user. Python is not required for the installer. Use **Borderless Windowed** mode in the game if the overlay is not visible in exclusive fullscreen.

1. Open GameTranslator from the Start menu.
2. Select a speech engine. Peel Listen 1 and TinyASR models are included.
3. Choose a translator and enable **Translate to Persian**. Google Web needs no key and sends recognized text to Google. Groq and Google Cloud require your own API credentials and send text to those services. Availability and pricing depend on the provider.
4. For offline translation, obtain a compatible HY-MT GGUF separately and select it in **HY-MT GGUF file**. The translation model is not distributed here.
5. Use **Edit overlay** to move or resize subtitles, then select **Start listening**. **Preview overlay** shows a sample.

The optional Google Web fallback requires a separately supplied local GGUF. API keys are entered at runtime. Online services may change or limit requests. Google Web is an unofficial integration and has no service guarantee.

## Build from source

Use 64-bit Python 3.12 on Windows and create a virtual environment. Install the dependencies with `python -m pip install -r requirements.lock.txt`. Run `python -m gametranslator` from the repository root. Run tests with `python -m pytest -q`.

Source checkouts exclude the large ASR weights. Fetch them with `python scripts/download-peel.py` and `python scripts/download-tiny.py`, or extract the matching ASR archives from the release. The installer already includes both models.

For an installer, install PyInstaller 6.16.0 and Inno Setup 6. The build also requires the optional llama.cpp CPU runtime, which can be fetched with `scripts/install-llama.ps1`. Run `scripts/build-installer.ps1 -IsccPath <path-to-ISCC.exe>` from PowerShell. The script writes the installer to `outputs/`. No translation GGUF is packaged.

## Project layout

- `gametranslator/` contains audio capture, speech engines, translation, pipeline and UI.
- `native/` contains the included ASR model files and TinyASR WebAssembly module.
- `packaging/` contains the application launcher and installer definition.
- `scripts/` contains model and runtime preparation and installer build scripts.
- `tests/` contains automated tests.
- `licenses/` contains third-party license texts. See [notices](THIRD_PARTY_NOTICES.md) for sources and distribution terms.

## Beta limitations

Peel Listen 1 uses windowed offline decoding and may revise partial recognition. Latency depends on audio and hardware. Loopback captures the selected Windows playback device, including other sounds playing on it. Exclusive fullscreen and some games may prevent overlay display. Movie Mode is not included.
