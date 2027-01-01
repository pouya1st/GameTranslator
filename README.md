# GameTranslator

**0.2.0-beta · Windows x64 · English speech to Persian subtitles**

[فارسی](README.fa.md) · [Releases](https://github.com/pouya1st/GameTranslator/releases) · [MIT License](LICENSE)

GameTranslator captures Windows playback through WASAPI loopback, recognizes speech locally and displays Persian subtitles in an adjustable overlay.

## Get started

1. Download the **Setup EXE** or **Portable ZIP** from Releases. Extract the entire portable ZIP before running GameTranslator.exe.
2. Choose your interface language and light or dark theme on first launch.
3. In **Listening**, choose Peel Listen 1 or TinyASR. Download the selected model or browse to an existing model folder. Models are not bundled.
4. In **Translation**, enable translation and select a provider. Google Web, Google Cloud and Groq send recognized text to their respective services. Cloud and Groq need your own keys. For offline HY-MT, select a separately obtained GGUF file.
5. Preview and edit the overlay, then select **Start listening**. Borderless Windowed mode may be needed for some games.

The portable build stores settings and downloaded models in GameTranslator-data beside the executable. The installed build uses LOCALAPPDATA\\GameTranslator. Update checks can be disabled in Preferences. The application checks GitHub releases and opens the release page only when requested.

## Build from source

Use 64-bit Python 3.12 on Windows. Create a virtual environment and install requirements.lock.txt. Run `python -m gametranslator` and run tests with `python -m pytest -q`.

For release builds, install PyInstaller 6.16.0 and Inno Setup 6, then run `scripts/install-llama.ps1` and `scripts/build-installer.ps1 -IsccPath <path-to-ISCC.exe>`. Setup and portable outputs are written to outputs/. The build verifies the frozen application and excludes model weights.

## Notes

The default Windows playback device may include audio from other applications. Exclusive fullscreen can hide overlays. Google Web is an unofficial integration and may change or be limited. Translation quality and latency depend on the speech and provider.

GameTranslator source is MIT licensed. See [third-party notices](THIRD_PARTY_NOTICES.md) for separate component terms.
