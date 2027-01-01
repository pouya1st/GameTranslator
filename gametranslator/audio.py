from functools import lru_cache
import time
import numpy as np


@lru_cache(maxsize=16)
def _resample_plan(rate, length):
    # Windowed low-pass filter suppresses frequencies above the new Nyquist limit.
    cutoff = min(8000, rate / 2) * .94 / rate
    x = np.arange(-31, 32, dtype=np.float64)
    taps = 2 * cutoff * np.sinc(2 * cutoff * x) * np.hanning(len(x))
    taps = (taps / taps.sum()).astype(np.float32)
    positions = np.arange(round(length * 16000 / rate)) * rate / 16000
    return taps, positions


def to_mono_16k(raw: bytes, channels: int, rate: int) -> np.ndarray:
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    mono = samples.reshape(-1, channels).mean(axis=1)
    if rate != 16000:
        if not len(mono):
            return np.empty(0, dtype=np.float32)
        taps, positions = _resample_plan(rate, len(mono))
        filtered = np.convolve(mono, taps, mode="full")[31:31 + len(mono)]
        mono = np.interp(positions, np.arange(len(mono)), filtered)
    return np.ascontiguousarray(mono, dtype=np.float32)


class Loopback:
    def __init__(self):
        import pyaudiowpatch as pa
        self.pa = pa
        self.audio = pa.PyAudio()
        self.stream = None

    def open(self):
        host = self.audio.get_host_api_info_by_type(self.pa.paWASAPI)
        output = self.audio.get_device_info_by_index(host["defaultOutputDevice"])
        device = next((d for d in self.audio.get_loopback_device_info_generator()
                       if output["name"] in d["name"]), None)
        if device is None:
            raise RuntimeError("No WASAPI loopback for the default output device.")
        self.rate = int(device["defaultSampleRate"])
        self.channels = int(device["maxInputChannels"])
        self.frames = self.rate // 50  # approximately 20 ms
        self.stream = self.audio.open(format=self.pa.paInt16, channels=self.channels,
                                      rate=self.rate, input=True, input_device_index=device["index"],
                                      frames_per_buffer=self.frames)

    def read(self, stop_event):
        # WASAPI can deliver no packets while output is silent. Feed silence to
        # the recognizer so it can finish the current sentence.
        deadline = time.monotonic() + self.frames / self.rate
        while self.stream.get_read_available() < self.frames:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return np.zeros(round(self.frames * 16000 / self.rate), dtype=np.float32)
            if stop_event.wait(min(0.005, remaining)):
                return None
        raw = self.stream.read(self.frames, exception_on_overflow=False)
        return to_mono_16k(raw, self.channels, self.rate)

    def close(self):
        if self.stream is not None:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        self.audio.terminate()
