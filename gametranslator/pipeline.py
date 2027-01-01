from collections import deque
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Condition, Event, Thread
import time
import logging
from .diagnostics import event as log_event

from .audio import Loopback
from .tiny_wasm import TinyWasm
from .peel_asr import PeelASR
from .hymt import HYMT
from .google_translate import GoogleTranslate
from .google_web import GoogleWeb, WebTranslationError
from .groq_translate import GroqTranslate, GroqTranslationError
from .streaming import StableStream, StreamText, join_words
from .adaptive import AdaptiveLoad
from .translation_cache import TranslationCache
from .auto_translate import AutoTranslator, AutoTranslationError


def committed_text(event: dict) -> str:
    return join_words(event.get("words", []))


class TranslationJobs:
    """Coalesce drafts while preserving completed sentences in arrival order."""
    def __init__(self):
        self.items = deque()
        self.condition = Condition()

    def put(self, job):
        ident, text, final = job
        with self.condition:
            self.items = deque(item for item in self.items if item[0] != ident or item[2])
            if len(self.items) >= 8:
                draft = next((i for i, item in enumerate(self.items) if not item[2]), None)
                if draft is not None:
                    del self.items[draft]
                elif not final:
                    return
            self.items.append(job)
            self.condition.notify()

    def get(self, stop):
        with self.condition:
            while not self.items and not stop.is_set():
                self.condition.wait(.1)
            return self.items.popleft() if self.items and not stop.is_set() else None

    def superseded(self, ident, text):
        with self.condition:
            return any(item[0] == ident and item[1] != text and
                       (item[2] or len(item[1].split()) >= len(text.split()) + 2)
                       for item in self.items)


class Pipeline:
    WEB_RETRY_SECONDS = 15

    def __init__(self, root: Path, models: Path, translation: Path | None, subtitle, status, done, refine=False, low_cpu=False, live=False, backend="local", google_key="", fallback_model=None, source_subtitle=None, connection_notice=None, asr_engine="tiny", peel_models=None, groq_keys="", groq_model="openai/gpt-oss-20b", auto_model=None, metrics=None):
        self.root, self.models, self.translation = root, models, translation
        self.subtitle, self.status, self.done = subtitle, status, done
        self.refine = refine
        self.low_cpu = low_cpu
        self.backend, self.google_key = backend, google_key
        self.groq_keys, self.groq_model = groq_keys, groq_model
        self.groq_error = ""
        self.asr_engine = asr_engine
        self.peel_models = peel_models or root / "native" / "peel-listen-1"
        self.fallback_model = fallback_model if backend == "google_web" else None
        self.source_subtitle = source_subtitle
        self.connection_notice = connection_notice
        self.live = live and backend == "local"
        self.stop_event = Event()
        self.audio_queue = Queue(maxsize=150)
        self.jobs = TranslationJobs()
        self.stream = StreamText() if self.live else StableStream()
        self.translation_seconds = 0.0
        self.auto_model = auto_model
        self.metrics = metrics or (lambda _: None)
        self.cache = TranslationCache()
        self.adaptive = AdaptiveLoad()
        self.web_retry_at = 0.0

    def stop(self):
        self.stop_event.set()

    def start(self):
        Thread(target=self.run, daemon=True, name="inference").start()

    def capture(self):
        audio = None
        try:
            audio = Loopback()
            audio.open()
            self.status("Listening to Windows output")
            while not self.stop_event.is_set():
                data = audio.read(self.stop_event)
                if data is None:
                    break
                try:
                    self.audio_queue.put(data, timeout=.1)
                except Full:
                    raise RuntimeError("ASR fell behind audio. Stop and restart listening.")
        except Exception as exc:
            log_event("Audio capture failed (" + type(exc).__name__ + ")", logging.ERROR)
            self.status(f"Audio error: {exc}")
            self.stop_event.set()
        finally:
            if audio is not None:
                audio.close()

    def translate_loop(self, translator):
        last = None
        fallback = None
        monitor_stop = Event()
        monitor = None
        if isinstance(translator, GoogleWeb):
            monitor = Thread(target=self.monitor_web, args=(translator, monitor_stop), daemon=True, name="google-connection")
            monitor.start()
        try:
            while not self.stop_event.is_set():
                job = self.jobs.get(self.stop_event)
                if job is None:
                    break
                ident, text, final = job
                if not self.live:
                    start = time.perf_counter()
                    source = ""
                    try:
                        result = self.cache.get(text)
                        if result is not None:
                            pass
                        elif isinstance(translator, GoogleWeb):
                            if self.web_retry_at:
                                raise WebTranslationError("Google Web is paused.")
                            result = translator.translate(text, final=True)
                            source = "Google Web" if self.fallback_model else ""
                        else:
                            result = translator.translate(text, final=True)
                        self.cache.put(text, result)
                    except WebTranslationError as exc:
                        if not self.web_retry_at:
                            self.web_retry_at = time.monotonic() + self.WEB_RETRY_SECONDS
                            self.status(f"{exc} Google Web reconnecting in {self.WEB_RETRY_SECONDS}s.")
                            if self.connection_notice:
                                self.connection_notice(False, "Google offline · retrying in 15s")
                        if not self.fallback_model:
                            continue
                        try:
                            if fallback is None:
                                self.status("Loading offline HY-MT fallback")
                                fallback = HYMT(self.fallback_model, self.root / "runtime" / "llama" / "llama-server.exe")
                            if self.stop_event.is_set():
                                break
                            result = fallback.translate(text, final=True)
                            source = "Offline HY-MT"
                        except Exception as fallback_error:
                            log_event("Offline fallback failed (" + type(fallback_error).__name__ + ")", logging.ERROR)
                            self.status(f"Offline fallback error: {fallback_error}")
                            continue
                    except GroqTranslationError as exc:
                        self.groq_error = str(exc)
                        self.status(self.groq_error)
                        continue
                    except AutoTranslationError:
                        self.status("Automatic translation temporarily unavailable")
                        continue
                    if isinstance(translator, GroqTranslate):
                        self.groq_error = ""
                    self.translation_seconds = time.perf_counter() - start
                    if not self.stop_event.is_set() and result:
                        if self.source_subtitle:
                            self.source_subtitle(ident, result, True, source)
                        else:
                            self.subtitle(ident, result, True)
                    continue
                cached = self.cache.get(text) if final else None
                if cached is not None:
                    result = cached
                elif last and last[:2] == (ident, text) and not (final and self.refine):
                    result = last[2]
                else:
                    start = time.perf_counter()
                    result = ""
                    cancelled = False
                    last_emit = 0.0
                    stream = translator.stream_translate(text, final=final and self.refine)
                    try:
                        for result in stream:
                            if self.stop_event.is_set() or (not final and self.jobs.superseded(ident, text)):
                                cancelled = True
                                break
                            now = time.perf_counter()
                            if result and now - last_emit >= .12:
                                self.subtitle(ident, result, False)
                                last_emit = now
                    finally:
                        stream.close()
                    self.translation_seconds = time.perf_counter() - start
                    if cancelled:
                        continue
                last = (ident, text, result)
                if final:
                    self.cache.put(text, result)
                if not self.stop_event.is_set() and result:
                    self.subtitle(ident, result, final)
        except Exception as exc:
            if not self.stop_event.is_set():
                log_event("Translation failed (" + type(exc).__name__ + ")", logging.ERROR)
                self.status(f"Translation error: {exc}")
                self.stop_event.set()
        finally:
            monitor_stop.set()
            if monitor is not None:
                monitor.join(timeout=.2)
            if fallback is not None:
                fallback.close()

    def monitor_web(self, translator, stop):
        """Probe only during an outage, even when no dialogue is arriving."""
        while not stop.wait(.25) and not self.stop_event.is_set():
            deadline = self.web_retry_at
            if not deadline or time.monotonic() < deadline:
                continue
            try:
                translator.translate("Connection test", final=True)
            except WebTranslationError:
                self.web_retry_at = time.monotonic() + self.WEB_RETRY_SECONDS
                continue
            if stop.is_set() or self.stop_event.is_set():
                return
            self.web_retry_at = 0.0
            self.status("Google Web reconnected")
            if self.connection_notice:
                self.connection_notice(True, "Google reconnected")

    def publish(self, updates, translating):
        for ident, text, final in updates:
            if translating:
                self.jobs.put((ident, text, final))
            else:
                self.subtitle(ident, text, final)

    def run(self):
        asr = translator = translation_thread = capture_thread = None
        try:
            if self.asr_engine == "peel":
                self.status("Loading Peel Listen 1")
                asr = PeelASR(self.peel_models, low_cpu=self.low_cpu)
            else:
                self.status("Loading TinyASR")
                asr = TinyWasm(self.root / "native" / "tinyasr.wasm", self.models, low_cpu=self.low_cpu)
            if self.backend == "auto":
                providers = {"Google Web": GoogleWeb()}
                if self.google_key.strip():
                    providers["Google Cloud"] = GoogleTranslate(self.google_key)
                if self.groq_keys.strip():
                    providers["Groq"] = GroqTranslate(self.groq_keys, self.groq_model)
                for provider in providers.values():
                    provider.timeout = 4
                factory = (lambda: HYMT(self.auto_model, self.root / "runtime" / "llama" / "llama-server.exe")) if self.auto_model else None
                translator = AutoTranslator(providers, factory, lambda name: self.status("Automatic translator: " + name))
                self.status("Probing translation providers")
                translator.probe()
            elif self.backend == "google_web":
                self.status("Using Google Web Translation")
                translator = GoogleWeb()
            elif self.backend == "groq":
                self.status("Using Groq translation")
                translator = GroqTranslate(self.groq_keys, self.groq_model)
            elif self.backend == "google":
                self.status("Using Google Cloud Translation")
                translator = GoogleTranslate(self.google_key)
            elif self.translation:
                self.status("Loading HY-MT translation model")
                translator = HYMT(self.translation, self.root / "runtime" / "llama" / "llama-server.exe")
            if self.stop_event.is_set():
                return
            if translator:
                translation_thread = Thread(target=self.translate_loop, args=(translator,), daemon=True, name="translation")
                translation_thread.start()
            capture_thread = Thread(target=self.capture, daemon=True, name="wasapi")
            capture_thread.start()
            measure_at = time.perf_counter()
            asr_seconds = audio_seconds = 0.0
            chunks = 0
            while not self.stop_event.is_set():
                try:
                    samples = self.audio_queue.get(timeout=.1)
                except Empty:
                    self.publish(self.stream.tick(), bool(translator))
                    continue
                start = time.perf_counter()
                if hasattr(asr, "partial_interval"):
                    asr.partial_interval = 44800 if self.low_cpu and self.adaptive.low else 19200
                events = asr.push(samples)
                asr_seconds += time.perf_counter() - start
                chunks += 1
                audio_seconds += len(samples) / 16000
                for event in events:
                    self.publish(self.stream.consume(event), bool(translator))
                self.publish(self.stream.tick(), bool(translator))
                if time.perf_counter() - measure_at >= 3:
                    ratio = asr_seconds / audio_seconds if audio_seconds else 0
                    if self.low_cpu:
                        self.adaptive.observe(self.audio_queue.qsize(), ratio)
                    else:
                        self.adaptive = AdaptiveLoad()
                    self.metrics({"rtf": ratio, "translation_ms": self.translation_seconds * 1000,
                                  "asr_ms": 1000 * asr_seconds / max(1, chunks),
                                  "queue": self.audio_queue.qsize(), "low": self.adaptive.low})
                    remaining = max(0, int(self.web_retry_at - time.monotonic()))
                    notice = f" | Google Web retry in {remaining}s" if remaining else ""
                    if self.groq_error:
                        notice += f" | {self.groq_error}"
                    self.status(f"Listening | ASR RTF {ratio:.2f} | Translation {self.translation_seconds:.2f}s | Audio queue {self.audio_queue.qsize()}{notice}")
                    measure_at = time.perf_counter()
                    asr_seconds = audio_seconds = 0.0
                    chunks = 0
        except Exception as exc:
            log_event("Processing failed (" + type(exc).__name__ + ")", logging.ERROR)
            self.status(f"Pipeline error: {exc}")
        finally:
            self.stop_event.set()
            if translator is not None:
                translator.close()
            if translation_thread is not None:
                translation_thread.join(timeout=5)
            if capture_thread is not None:
                capture_thread.join(timeout=3)
            if asr is not None:
                asr.close()
            self.done()
