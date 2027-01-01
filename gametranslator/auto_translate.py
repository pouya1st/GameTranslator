"""Choose among configured translation providers using a small test phrase."""
from queue import Empty, Queue
from threading import Thread
import time


class AutoTranslationError(RuntimeError):
    pass


class AutoTranslator:
    def __init__(self, providers, local_factory=None, notify=lambda _: None):
        self.providers = providers
        self.local_factory = local_factory
        self.local = None
        self.notify = notify
        self.order = []
        self.cooldowns = {}
        self.selected = None
        self.pending_results = None

    def probe(self, deadline=4):
        results = Queue()
        def measure(name, provider):
            start = time.monotonic()
            try:
                result = provider.translate("Are you ready?", final=True)
                results.put((name, time.monotonic() - start, bool(result)))
            except Exception:
                results.put((name, time.monotonic() - start, False))

        for name, provider in self.providers.items():
            Thread(target=measure, args=(name, provider), daemon=True).start()
        end = time.monotonic() + deadline
        received = []
        while len(received) < len(self.providers):
            try:
                received.append(results.get(timeout=max(0, end - time.monotonic())))
            except Empty:
                break
        ready = sorted((seconds, name) for name, seconds, ok in received if ok)
        failed = [name for name, _, ok in received if not ok]
        self.order = [name for _, name in ready] + failed
        self.cooldowns.update({name: time.monotonic() + 15 for name in failed})
        self.pending_results = results
        return [(name, seconds) for seconds, name in ready]

    def translate(self, text, final=False):
        if self.pending_results:
            while True:
                try:
                    name, _, ok = self.pending_results.get_nowait()
                except Empty:
                    break
                self.order.append(name)
                if not ok:
                    self.cooldowns[name] = time.monotonic() + 15
        now = time.monotonic()
        for name in self.order:
            if self.cooldowns.get(name, 0) > now:
                continue
            try:
                result = self.providers[name].translate(text, final=final)
                if not result:
                    raise AutoTranslationError("Empty translation")
                if self.selected != name:
                    self.selected = name
                    self.notify(name)
                return result
            except Exception:
                self.cooldowns[name] = time.monotonic() + 15
        if self.local_factory:
            if self.local is None:
                self.local = self.local_factory()
            if self.selected != "Offline HY-MT":
                self.selected = "Offline HY-MT"
                self.notify(self.selected)
            return self.local.translate(text, final=final)
        raise AutoTranslationError("No translation provider is currently available.")

    def close(self):
        for provider in self.providers.values():
            provider.close()
        if self.local:
            self.local.close()
