"""Bounded, session-only cache for completed translations."""
from collections import OrderedDict
from threading import Lock


class TranslationCache:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self.items = OrderedDict()
        self.lock = Lock()

    def get(self, text):
        with self.lock:
            key = text.strip()
            if key not in self.items:
                return None
            self.items.move_to_end(key)
            return self.items[key]

    def put(self, text, result):
        if not text.strip() or not result or not self.capacity:
            return
        with self.lock:
            self.items[text.strip()] = result
            self.items.move_to_end(text.strip())
            while len(self.items) > self.capacity:
                self.items.popitem(last=False)
