"""Peel Listen 1 English ASR via sherpa-onnx, using WASAPI's 16 kHz samples."""
from pathlib import Path
import re

import numpy as np
import sherpa_onnx as sherpa
from .model_manager import model_files


def tidy_text(text):
    """Render the punctuation tokens used by Peel Listen 1."""
    words = []
    for token in re.sub(r"(<[^<> ]+>)", r" \1 ", text).split():
        if token == "<cap>" and words:
            words[-1] = words[-1][:1].upper() + words[-1][1:]
        elif token == "<upp>" and words:
            words[-1] = words[-1].upper()
        elif token in ("<.>", "<,>", "<?>") and words:
            words[-1] += token[1]
        elif token not in ("<unk>", "<cap>", "<upp>"):
            words.append(token)
    return " ".join(words)


class PeelASR:
    """Windowed transducer decoding. The upstream model is an offline recognizer."""
    def __init__(self, model_dir: Path, low_cpu=False):
        files = model_files("peel", model_dir)
        required = [files["71mb/" + name] for name in ("encoder.int8.onnx", "decoder.int8.onnx",
                    "joiner.int8.onnx", "tokens.txt")]
        required += [files[name] for name in ("bpe.vocab", "low-memory.cfg", "silero_vad.onnx")]
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise FileNotFoundError("Peel Listen files missing: " + ", ".join(missing))
        self.recognizer = sherpa.OfflineRecognizer.from_transducer(
            encoder=str(required[0]), decoder=str(required[1]), joiner=str(required[2]),
            tokens=str(required[3]), model_type="transducer", num_threads=1 if low_cpu else 3,
            decoding_method="modified_beam_search", max_active_paths=4,
            modeling_unit="bpe", bpe_vocab=str(files["bpe.vocab"]),
            provider="cpu:" + str(files["low-memory.cfg"]))
        config = sherpa.VadModelConfig()
        config.silero_vad.model = str(files["silero_vad.onnx"])
        config.silero_vad.threshold = 0.4
        config.silero_vad.min_silence_duration = .65
        config.silero_vad.max_speech_duration = 10
        config.sample_rate = 16000
        self.vad = sherpa.VoiceActivityDetector(config, 30)
        self.pending = np.empty(0, dtype=np.float32)
        self.last_partial_samples = 0
        self.partial_interval = 19200

    def decode(self, samples):
        samples = np.ascontiguousarray(samples, dtype=np.float32)
        if len(samples) < 16000:
            samples = np.pad(samples, (0, 16000 - len(samples)))
        stream = self.recognizer.create_stream()
        stream.accept_waveform(16000, samples)
        self.recognizer.decode_stream(stream)
        return tidy_text(stream.result.text)

    @staticmethod
    def event(kind, text):
        words = [{"text": word} for word in text.split()]
        return {"type": kind, "words" if kind == "commit" else "tail": words, "untimed": True}

    def push(self, samples):
        self.pending = np.concatenate((self.pending, samples))
        events = []
        while len(self.pending) >= 512:
            self.vad.accept_waveform(self.pending[:512])
            self.pending = self.pending[512:]
            while not self.vad.empty():
                segment = self.vad.front.samples.copy()
                self.vad.pop()
                text = self.decode(segment)
                if text:
                    events.append(self.event("commit", text))
                self.last_partial_samples = 0
            if self.vad.is_speech_detected():
                segment = self.vad.current_segment.samples
                if len(segment) >= 16000 and len(segment) - self.last_partial_samples >= getattr(self, "partial_interval", 19200):
                    self.last_partial_samples = len(segment)
                    text = self.decode(segment)
                    if text:
                        events.append(self.event("partial", text))
        return events

    def close(self):
        self.vad = None
        self.recognizer = None
