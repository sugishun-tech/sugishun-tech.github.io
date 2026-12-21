"""Bounded delayed learning. Scores are ordinal evidence points, never probabilities."""
import json
import os
import re
import time

from .common import Cache, atomic, encoded, pinned, regular, token

MAX_STATE = 24 << 20


class Model:
    def __init__(self, folder, cfg, issue):
        self.folder, self.issue = folder, issue
        self.created = time.time()
        self.edges, self.rates = Cache(8192), Cache(2048)
        self.staged, self.blocked = Cache(4096), Cache(4096)
        self.files = {}
        self.scope = token(str([cfg["watch_defaults"], cfg["watch_extra"]]))
        self.changed = False
        self.frozen = False
        if folder:
            self.load()

    def load(self):
        try:
            with pinned(self.folder) as d, regular(d, "model.json", os.geteuid()) as f:
                raw = f.read(MAX_STATE+1)
            if len(raw) > MAX_STATE:
                raise ValueError
            obj = json.loads(raw)
            if obj["version"] != 1:
                self.frozen = True
                raise ValueError
            def number(v):
                return type(v) in (float, int) and 0 <= v <= 1e24
            if not number(obj["created"]) or obj["created"] > time.time()+3600:
                raise ValueError
            for field, dest, size in (("edges", self.edges, 2), ("rates", self.rates, 3)):
                parts = obj[field]
                if type(parts) is not dict or len(parts) > dest.capacity:
                    raise ValueError
                for k, v in parts.items():
                    if (not re.fullmatch("[0-9a-f]{32}", k) or type(v) is not list
                            or len(v) != size or not all(map(number, v))):
                        raise ValueError
                    dest.put(k, v)
            if self.scope == obj["scope"]:
                files = obj["files"]
                if type(files) is not dict or len(files) > 65536 or any(
                        not k.startswith("/") or len(k) > 768 or type(v) is not str or
                        not re.fullmatch("[0-9a-f]{32}", v) for k, v in files.items()):
                    raise ValueError
                self.files = files
            self.created = obj["created"]
        except FileNotFoundError:
            self.changed = True
        except (OSError, TypeError, ValueError, RecursionError, KeyError, OverflowError):
            self.edges.clear()
            self.rates.clear()
            self.issue("model_incompatible" if self.frozen else "model_unreadable")
            self.changed = True

    def save(self):
        if not self.changed or not self.folder or self.frozen:
            return
        data = encoded(dict(version=1, created=self.created, scope=self.scope,
                            edges=self.edges, rates=self.rates, files=self.files))
        if len(data) > MAX_STATE:
            self.issue("state_limit")
            return
        atomic(self.folder, "model.json", data)
        self.changed = False

    def veto(self, proc, now):
        if proc:
            self.blocked.put(proc, now+1800)

    def known(self, key, now):
        count, then = self.edges.get(token(key), (0, 0))
        return count >= 3 and 0 <= now-then <= 90*86400

    def observe(self, proc, key, now, value=None):
        digest = token(key)
        if self.frozen or self.blocked.get(proc, 0) > now:
            return
        if value is None and now-self.edges.get(digest, (0, 0))[1] < 1200:
            return
        k = digest, proc
        if k not in self.staged:
            if len(self.staged) >= self.staged.capacity:
                self.issue("learning_buffer_limit")
            self.staged.put(k, (now, value))

    def anomaly(self, key, x):
        n, mean, dev = self.rates.get(token(key), (0, 0, 0))
        if n < 24:
            return 0
        return round(max(0, (x-mean)/max(dev, mean*.10, .25)), 2)

    def commit(self, now):
        for (digest, proc), (then, x) in list(self.staged.items()):
            if now-then < 180:
                continue
            del self.staged[digest, proc]
            if self.blocked.get(proc, 0) >= then:
                continue
            if x is None:
                n, last = self.edges.get(digest, (0, 0))
                if then-last >= 1200:
                    self.edges.put(digest, [n+1 if then-last <= 90*86400 else 1, then])
            else:
                n, mean, dev = self.rates.get(digest, (0, x, 0))
                error = x-mean
                if n >= 8:
                    cap = 4*max(dev, mean*.10, .25)
                    error = max(-cap, min(error, cap))
                alpha = 1/min(32, n+1)
                self.rates.put(digest, [n+1, mean+alpha*error, dev+alpha*(abs(error)-dev)])
            self.changed = True
