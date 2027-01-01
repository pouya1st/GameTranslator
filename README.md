# GameTranslator

**0.3.0 stable · Windows x64 · English speech to Persian subtitles**

[فارسی](README.fa.md) · [Releases](https://github.com/pouya1st/GameTranslator/releases) · [MIT License](LICENSE)

GameTranslator captures Windows playback through WASAPI loopback, recognizes speech locally and displays Persian subtitles in an adjustable overlay.

## Get started

1. Download the **Setup EXE** or **Portable ZIP** from Releases. Extract the entire portable ZIP before running GameTranslator.exe.
2. Choose your interface language and light or dark theme on first launch.
3. In **Listening**, choose Peel Listen 1 or TinyASR. Download the selected model, browse to its folder, or select **Use existing model file** and choose a file from the model. The app remembers the folder without copying it. Keep the model files together in their original layout. Models are not bundled.
4. In **Translation**, enable translation and select a provider. Google Web, Google Cloud and Groq send recognized text to their respective services. Cloud and Groq need your own keys. For offline HY-MT, select a separately obtained GGUF file.
5. Preview and edit the overlay, then select **Start listening**. Borderless Windowed mode may be needed for some games.

The portable build stores settings and downloaded models in GameTranslator-data beside the executable. The installed build uses LOCALAPPDATA\\GameTranslator. The app checks GitHub releases on every launch and opens the release page only when requested. Use **Application logs** to view recent events or export a text file. Logs exclude speech, translations and API keys.

## Build from source

Use 64-bit Python 3.12 on Windows. Create a virtual environment and install requirements.lock.txt. Run `python -m gametranslator` and run tests with `python -m pytest -q`.

For release builds, install PyInstaller 6.16.0 and Inno Setup 6, then run `scripts/install-llama.ps1` and `scripts/build-installer.ps1 -IsccPath <path-to-ISCC.exe>`. Setup and portable outputs are written to outputs/. The build verifies the frozen application and excludes model weights.

## Notes

The **Developer** tab shows ASR processing time, translation time, audio queue size and RTF. Toggle **Automatic low-power mode** in **Listening** to enable or disable adaptive Peel draft reduction. The setting is remembered. ASR thread settings take effect on the next listening session. **Dialogue history** holds up to 200 final entries per session and includes Clear. Overlay font and colors are adjustable in **Overlay**.

**Automatic selection** probes Google Web and configured API providers with a sample phrase, which may consume quota. It tries responsive providers in response-time order and can use a selected HY-MT file as a local fallback. Groq keys can be added individually and remain in memory for the session. The translation cache holds up to 256 completed entries per session.

The default Windows playback device may include audio from other applications. Exclusive fullscreen can hide overlays. Google Web is an unofficial integration and may change or be limited. Translation quality and latency depend on the speech and provider.

GameTranslator source is MIT licensed. See [third-party notices](THIRD_PARTY_NOTICES.md) for separate component terms.
