from types import SimpleNamespace

import numpy as np
import pytest

from gametranslator.peel_asr import PeelASR, tidy_text
from gametranslator.streaming import StableStream


def test_peel_punctuation_and_untimed_events():
    assert tidy_text("hello <cap> world <.> are you ready <?>") == "Hello world. are you ready?"
    stream = StableStream()
    partial = PeelASR.event("partial", "Open the door now please")
    assert stream.consume(partial) == []
    assert stream.consume(partial) == []
    stream.consume(partial)
    updates = stream.consume(PeelASR.event("commit", "Open the door now please."))
    assert updates[0][1] == "Open the door now please."


def test_missing_peel_files_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="Peel Listen files missing"):
        PeelASR(tmp_path)


def test_audio_chunks_are_buffered_and_decoded():
    class Vad:
        def __init__(self):
            self.count = 0

        def accept_waveform(self, samples):
            assert len(samples) == 512
            self.count += 1

        def empty(self):
            return self.count != 2

        @property
        def front(self):
            return SimpleNamespace(samples=np.ones(1024, dtype=np.float32))

        def pop(self):
            self.count += 1

        def is_speech_detected(self):
            return False

    asr = PeelASR.__new__(PeelASR)
    asr.pending = np.empty(0, dtype=np.float32)
    asr.vad = Vad()
    asr.decode = lambda samples: "Hello."
    asr.last_partial_samples = 0
    assert asr.push(np.zeros(300, dtype=np.float32)) == []
    events = asr.push(np.zeros(724, dtype=np.float32))
    assert events == [PeelASR.event("commit", "Hello.")]
