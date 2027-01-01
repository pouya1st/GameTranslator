"""Turn TinyASR's frozen words and replaceable drafts into subtitle updates."""
import time
import re


def join_words(words):
    text = ""
    for word in words:
        token = word.get("text", "")
        text += ("" if not text or word.get("join") else " ") + token
    return text.strip()


class StreamText:
    def __init__(self, interval=0.45, clock=time.monotonic):
        self.interval, self.clock = interval, clock
        self.id = 0
        self.frozen = []
        self.draft = []
        self.last_text = ""
        self.last_sent = float("-inf")
        self.last_change = self.clock()

    def consume(self, event):
        updates = []
        kind = event.get("type")
        if kind == "commit":
            # A commit supersedes the previous draft. The next partial contains
            # only the still-open tail.
            self.draft = []
            self.last_change = self.clock()
            for word in event.get("words", []):
                self.frozen.append(word)
                if word.get("text", "").rstrip().endswith((".", "!", "?", "؟")) or len(self.frozen) >= 24:
                    updates.append((self.id, join_words(self.frozen), True))
                    self.id += 1
                    self.frozen = []
                    self.draft = []
                    self.last_text = ""
        elif kind == "partial":
            draft = event.get("open", []) + event.get("tail", [])
            if draft != self.draft:
                self.last_change = self.clock()
            self.draft = draft
        return updates + self.tick()

    def tick(self):
        text = join_words(self.frozen + self.draft)
        now = self.clock()
        if self.frozen and not self.draft and now - self.last_change >= 1.6:
            self.frozen = []
            self.last_text = ""
            ident = self.id
            self.id += 1
            return [(ident, text, True)]
        if text and text != self.last_text and now - self.last_sent >= self.interval:
            self.last_text, self.last_sent = text, now
            return [(self.id, text, False)]
        return []


class StableStream:
    """Accept frozen words or prefixes repeated by successive ASR drafts."""
    def __init__(self, clock=time.monotonic, max_words=12, pause=1.6):
        self.clock, self.max_words, self.pause = clock, max_words, pause
        self.words = []
        self.previous = []
        self.older = []
        self.draft_changed = clock()
        self.consumed = 0
        self.id = 0
        self.last_change = clock()

    def flush(self):
        if not self.words:
            return []
        result = [(self.id, join_words(self.words), True)]
        self.words = []
        self.id += 1
        return result

    @staticmethod
    def norm(word):
        return re.sub(r"[^\w']+", "", word.get("text", "").lower())

    def accept(self, words):
        updates = []
        for word in words:
            self.words.append(word)
            self.last_change = self.clock()
            token = word.get("text", "").rstrip()
            if (token.endswith((".", "!", "?")) or len(self.words) >= self.max_words
                    or (token.endswith(",") and len(self.words) >= 6)):
                updates.extend(self.flush())
        return updates

    def consume(self, event):
        kind = event.get("type")
        if kind == "commit":
            self.previous = []
            self.older = []
            words = event.get("words", [])
            remaining = words[self.consumed:]
            self.consumed = max(0, self.consumed - len(words))
            return self.accept(remaining)
        if kind != "partial":
            return []
        draft = (event.get("open", []) + event.get("tail", []))[self.consumed:]
        if [self.norm(w) for w in draft] != [self.norm(w) for w in self.previous]:
            self.draft_changed = self.clock()
        common = 0
        for older, old, new in zip(self.older, self.previous, draft):
            if ((not event.get("untimed") and ("end" not in old or "end" not in new)) or self.norm(older) != self.norm(new)
                    or self.norm(old) != self.norm(new)):
                break
            common += 1
        # Keep two trailing words tentative while the recognizer revises them.
        common = min(common, max(0, len(draft) - 2))
        confirmed = []
        for index, word in enumerate(draft[:common]):
            token = word.get("text", "")
            following = draft[index + 1].get("text", "")
            if token.endswith((".", "!", "?")) and following and not following[0].isupper():
                word = dict(word, text=token.rstrip(".!?"))
            confirmed.append(word)
        updates = self.accept(confirmed)
        self.consumed += common
        self.older = self.previous[common:]
        self.previous = draft[common:]
        return updates

    def tick(self):
        if self.words and self.clock() - max(self.last_change, self.draft_changed) >= self.pause:
            return self.flush()
        return []
