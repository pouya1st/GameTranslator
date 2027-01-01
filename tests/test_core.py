import gzip
import numpy as np
import pytest

from gametranslator.audio import to_mono_16k
from gametranslator.pipeline import committed_text
from gametranslator.tiny import unpack


def test_stereo_downmix_and_rate():
    stereo = np.tile(np.array([16384, -16384], dtype="<i2"), 480)
    mono = to_mono_16k(stereo.tobytes(), 2, 48000)
    assert mono.shape == (160,)
    assert np.allclose(mono, 0)


def test_native_rate_scaling():
    raw = np.array([0, 16384, -32768], dtype="<i2").tobytes()
    assert np.allclose(to_mono_16k(raw, 1, 16000), [0, .5, -1])


def test_model_cache_preserves_source(tmp_path):
    source = tmp_path / "example.gz"
    source.write_bytes(gzip.compress(b"model bytes"))
    first = unpack(source, tmp_path / "cache")
    assert first.read_bytes() == b"model bytes"
    assert unpack(source, tmp_path / "cache") == first
    assert gzip.decompress(source.read_bytes()) == b"model bytes"


def test_invalid_gzip_does_not_leave_cache(tmp_path):
    source = tmp_path / "bad.gz"
    source.write_bytes(b"bad")
    with pytest.raises(gzip.BadGzipFile):
        unpack(source, tmp_path / "cache")
    assert list((tmp_path / "cache").iterdir()) == []


def test_committed_text():
    assert committed_text({"words": [{"text": "Hello"}, {"text": "there."}]}) == "Hello there."
    assert committed_text({}) == ""
