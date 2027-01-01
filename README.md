# GameTranslator

**0.3.0 stable · Windows x64 · English speech to Persian subtitles**

[فارسی](README.fa.md) · [Releases](https://github.com/pouya1st/GameTranslator/releases) · [Repository](https://github.com/pouya1st/GameTranslator) · [MIT License](LICENSE)

GameTranslator captures Windows playback audio through WASAPI loopback, recognizes English speech locally, translates it into Persian and displays it in a customizable, always-on-top subtitle overlay. It is built for gaming: the overlay never steals focus, and you do not need to Alt+Tab out of the game.

## Features

### Listening and speech recognition

- **Windows playback capture** with WASAPI loopback from the default output device. No microphone is used. Audio from other applications playing on that device may also be captured.
- **Two local speech engines:** Peel Listen 1 (English) and TinyASR. Models run on your machine; audio is not uploaded.
- **Stable live subtitles** with sentence grouping and reading-time timers. The overlay clears after about 5 seconds of silence, and completed dialogue is replaced when new dialogue starts.
- **Live drafts (optional):** with the offline HY-MT translator, show the subtitle while it is still changing. **Refine completed sentences** can run a second translation pass on finished sentences.
- **Automatic low-power mode (toggle):** reduces draft frequency when the audio queue or processing time builds up. The setting is saved; ASR thread settings take effect on the next listening session.
- **Dialogue history:** keeps up to 200 final subtitles of the current session, with a **Clear history** button.
- **Developer tab:** shows ASR processing time, translation time, audio queue size, real-time factor (RTF) and the current power mode, refreshed every 3 seconds while listening.

### Subtitle overlay

- Frameless, always-on-top Windows overlay that does not accept focus or mouse input while listening.
- **Preview overlay** and **Edit overlay** mode: drag to move, resize from edges and corners; position and size are remembered.
- Adjustable **font family**, **font size (14–48)**, **text color**, **background color** and **background opacity (20–100%)**.
- Long dialogue automatically **shrinks the font to fit** and expands the panel up to 45% of the screen height.
- Each final subtitle stays on screen for a length-based reading time (5–30 seconds).
- A corner toast reports connection loss/recovery for Google Web, and a small badge shows when the last translation came from offline HY-MT fallback.

### Translation

| Provider | Network | API key | Notes |
| --- | --- | --- | --- |
| **Local HY-MT (offline)** | No | None | Select a separately obtained HY-MT GGUF file. Runs on the bundled llama.cpp CPU runtime. Supports live drafts and second-pass refinement. |
| **Google Web (no API key)** | Yes | None | Unofficial Google web endpoint. Retries every 15 seconds while offline and shows a reconnection notice. Optional offline HY-MT fallback when it fails. |
| **Google Cloud Translation (online)** | Yes | Required | Enter your own API key; it is kept in memory for the session and is not saved. |
| **Groq (online)** | Yes | Required | Supports several keys as `org-label\|API-key;org2\|key2`; rotates to another key/organization on invalid key or quota limits. Model ID is editable (default `openai/gpt-oss-20b`). Keys are not saved. |
| **Automatic selection** | Yes | As configured | Probes Google Web and configured API providers with a sample phrase, tries the fastest working provider first and cools down failing providers for 15 seconds. Can fall back to a selected HY-MT GGUF file. |

- Translation is English → Persian.
- **Translation cache:** up to 256 completed phrases are reused per session, so repeated dialogue does not trigger a new request.
- Google Web probes and automatic selection send a test phrase to online services, which may use some quota.
- Speech, translations and API keys are never written to logs or preferences.

### Speech and translation models

- **Models are not bundled** in the Setup EXE or Portable ZIP. Release builds contain the application, local runtimes and no `.onnx`, `.gguf` or similar model weights.
- **Download inside the app:** choose Peel Listen 1 (about 71 MB) or TinyASR (about 32 MB) and select **Download selected model**. Files come from Hugging Face with SHA-256 verification, per-file/byte progress and a Cancel button.
- **Use existing models:** select a model folder or any file inside it with **Use existing model file** / **Browse**. The path is remembered in `model-locations.json`; your files are not copied. Upstream layouts and flattened folders are accepted.
- **Offline HY-MT translation** uses a separate GGUF file that you select in the Translation tab; it is not downloaded by the app.
- Peel Listen 1 and TinyASR are third-party components with their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### Application experience

- **First-launch setup:** choose interface language (English or Persian) and light or dark theme. Both can be changed later in **Preferences**. Persian uses a right-to-left layout.
- **Model download progress** with file count, current file name, received size and cancel support.
- **Automatic update check on every launch**, plus a manual **Check for updates** button. The release page opens only when you choose to open it.
- **Application logs** window with live updates and **Export logs** to a text file. Logs are local, rotated and exclude speech, translations and API keys.
- **GitHub buttons** in the footer: Repository and Star on GitHub.
- **Portable and installed modes:** the installed build stores data in `%LOCALAPPDATA%\GameTranslator`; the portable build stores data in `GameTranslator-data` beside the executable.

## Getting started

1. Download the **Setup EXE** or **Portable ZIP** from [Releases](https://github.com/pouya1st/GameTranslator/releases). For the portable build, extract the whole ZIP and keep all files together.
2. Run the app and choose your language and theme on first launch.
3. Open the **Listening** tab and choose Peel Listen 1 or TinyASR. Download the selected model, browse to an existing model folder, or select a file inside an existing model.
4. Open the **Translation** tab. Turn on **Translate to Persian**, choose a provider, and enter an API key only for Google Cloud or Groq if you use them. For offline HY-MT, select your GGUF file.
5. Open the **Overlay** tab to set font, colors and opacity. Use **Preview overlay** and **Edit overlay** to place and resize the panel, then choose **Done editing**.
6. Select **Start listening**. The overlay appears when speech is translated. Use **Stop** to end the session.

## Requirements

- 64-bit Windows with WASAPI loopback. The project is tested on Windows 11 x64.
- Internet access for online translators, update checks and model downloads. Offline use is possible with local ASR models and an HY-MT GGUF file.
- Model files are required for listening/translation and are not included in the release.

## Privacy and network access

- Audio capture and speech recognition run locally. Audio is not uploaded.
- Recognized text is sent only to the online translator you select: Google Web, Google Cloud or Groq. Google Web is an unofficial integration and may change or be rate-limited.
- The app checks GitHub Releases on launch and when requested; it opens the release page only on user action.
- Model downloads connect to Hugging Face.
- Logs contain events and errors only; they never include recognized speech, translated text or API keys. API keys stay in memory for the current session and are not written to disk.

## Data locations

| Mode | Location |
| --- | --- |
| Installed build | `%LOCALAPPDATA%\GameTranslator` |
| Portable build | `GameTranslator-data` beside `GameTranslator.exe` |

Typical files inside the data folder: `preferences.json` (language, theme, low-power setting), `settings.json` (overlay geometry, font, colors, opacity), `model-locations.json` (remembered external model paths), `models/` (downloaded speech models) and `logs/application.log`.

## Build from source

Use 64-bit Python 3.12 on Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m gametranslator
.\.venv\Scripts\python.exe -m pytest -q
```

- Tests use `QT_QPA_PLATFORM=offscreen` automatically in CI; one TinyASR test is skipped unless `GAME_TRANSLATOR_TEST_MODELS` points to a local TinyASR model folder.
- Optional local model helpers: `python scripts/download-peel.py`, `python scripts/download-tiny.py` and `scripts/install-llama.ps1` (downloads the llama.cpp runtime used by HY-MT).
- For a packaged build, install PyInstaller 6.16.0 and Inno Setup 6, then run `scripts/build-installer.ps1 -IsccPath <path-to-ISCC.exe>`. Outputs are written to `outputs/`. The build runs a frozen self-test and refuses to continue if model weights are found in the bundle.

## Release process

- The application version is defined in `gametranslator/updates.py` as `VERSION`. Before tagging, update that value, the version shown in both README files, and the fallback version in `packaging/GameTranslator.iss`.
- `scripts/build-installer.ps1` reads the version from `GAMETRANSLATOR_VERSION` (set by the workflow from the tag) or from `updates.py`, and fails if the two do not match.
- Pushing a stable tag such as `v0.3.0` runs the **Build stable release** workflow; pushing a beta tag such as `v0.4.0-beta` runs the **Build beta release** workflow and publishes a prerelease. Both build the Setup EXE and Portable ZIP on `windows-2022`, run the test suite and upload assets to the GitHub release.
- Running a release workflow manually from `main` performs a build-only dry run and skips release upload.
- Release assets never include speech or translation model weights.

## Notes and limitations

- Windows may show a SmartScreen warning because the executable is not code-signed. Code signing is not set up in this project.
- Exclusive fullscreen can hide overlays; use Borderless Windowed mode if the subtitle panel is not visible.
- Latency and translation quality depend on the selected speech engine, translator, network and hardware. Offline HY-MT runs on CPU and can be slow on some systems.
- The Google Web provider is unofficial and may stop working or be rate-limited. When it fails, the app retries and can use offline HY-MT if you selected a GGUF file and enabled fallback.
- Video/Movie Mode and subtitle file export are long-term ideas and are not part of 0.3.0.

## License

GameTranslator source code is licensed under the [MIT License](LICENSE). Third-party components and optional models remain under their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the `licenses/` folder.
