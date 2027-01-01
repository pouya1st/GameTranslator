from gametranslator.streaming import StableStream, StreamText, join_words
from gametranslator.pipeline import TranslationJobs
from gametranslator.overlay import reading_seconds
from threading import Event


def words(*items):
    return [{"text": item} for item in items]


def test_drafts_are_throttled_and_final_is_immediate():
    now = [0.0]
    stream = StreamText(interval=.5, clock=lambda: now[0])
    assert stream.consume({"type": "partial", "tail": words("Open")}) == [(0, "Open", False)]
    now[0] = .2
    assert stream.consume({"type": "partial", "tail": words("Open", "the")}) == []
    now[0] = .6
    assert stream.tick() == [(0, "Open the", False)]
    assert stream.consume({"type": "commit", "words": words("Open", "the", "door.")}) == [(0, "Open the door.", True)]
    assert stream.id == 1


def test_frozen_words_are_included_in_draft():
    now = [0.0]
    stream = StreamText(interval=0, clock=lambda: now[0])
    stream.consume({"type": "commit", "words": words("We", "must")})
    update = stream.consume({"type": "partial", "open": words("leave"), "tail": words("now")})
    assert update == [(0, "We must leave now", False)]
    assert join_words([{"text": "Hello"}, {"text": ",", "join": True}]) == "Hello,"


def test_translation_queue_replaces_drafts_with_final():
    queue = TranslationJobs()
    queue.put((0, "Open", False))
    queue.put((0, "Open the door", False))
    queue.put((0, "Open the door.", True))
    queue.put((1, "Run", False))
    stop = Event()
    assert queue.get(stop) == (0, "Open the door.", True)
    assert queue.get(stop) == (1, "Run", False)
    stop.set()
    assert queue.get(stop) is None


def test_reading_time_grows_with_length():
    assert reading_seconds("سلام") >= 5
    assert reading_seconds("الف" * 60) > reading_seconds("سلام")


def test_commit_replaces_draft_and_unpunctuated_pause_finalizes():
    now = [0.0]
    stream = StreamText(interval=0, clock=lambda: now[0])
    stream.consume({"type": "partial", "tail": words("Go", "now")})
    assert stream.consume({"type": "commit", "words": words("Go", "now")}) == []  # unchanged draft
    now[0] = 2
    assert stream.tick() == [(0, "Go now", True)]


def test_stable_stream_ignores_drafts_and_splits_frozen_phrases():
    now = [0.0]
    stream = StableStream(clock=lambda: now[0], max_words=3, pause=1)
    assert stream.consume({"type": "partial", "tail": words("Wrong")}) == []
    assert stream.consume({"type": "commit", "words": words("Open", "the", "door.", "Run")}) == [
        (0, "Open the door.", True)
    ]
    now[0] = 1.1
    assert stream.tick() == [(1, "Run", True)]


def test_repeated_prefix_is_frozen_without_repeating_on_commit():
    stream = StableStream(max_words=3)
    tokens = [{"text": text, "end": end} for text, end in
              [("Open", .4), ("the", .7), ("door.", 1.0), ("Run", 1.4), ("now", 1.8)]]
    assert stream.consume({"type": "partial", "tail": tokens}) == []
    assert stream.consume({"type": "partial", "tail": tokens}) == []
    assert stream.consume({"type": "partial", "tail": tokens}) == [(0, "Open the door.", True)]
    assert stream.consume({"type": "commit", "words": tokens}) == []


def test_queue_preserves_completed_phrases_under_load():
    queue = TranslationJobs()
    for index in range(12):
        queue.put((index, str(index), True))
    stop = Event()
    assert [queue.get(stop)[0] for _ in range(12)] == list(range(12))
