"""Single-process bearer sessions for the local API. Not user authentication."""
from threading import Lock
from time import monotonic
from uuid import uuid4


class SessionUnavailable(Exception):
    pass


class SessionRegistry:
    def __init__(self, delete, ttl=900, capacity=32, clock=monotonic):
        self.delete, self.ttl, self.capacity, self.clock = delete, ttl, capacity, clock
        self._sessions = {}
        self._lock = Lock()

    def _purge(self):
        for token, (expires, active) in list(self._sessions.items()):
            if not active and expires <= self.clock():
                self.delete(token)
                del self._sessions[token]

    def create(self):
        with self._lock:
            self._purge()
            if len(self._sessions) >= self.capacity:
                raise SessionUnavailable()
            token = str(uuid4())
            self._sessions[token] = (self.clock() + self.ttl, True)
            return token

    def claim(self, token):
        with self._lock:
            self._purge()
            entry = self._sessions.get(token)
            if not entry or entry[1]:
                raise SessionUnavailable()
            self._sessions[token] = (self.clock() + self.ttl, True)

    def release(self, token, keep=False):
        with self._lock:
            if token not in self._sessions:
                return
            if keep:
                self._sessions[token] = (self.clock() + self.ttl, False)
            else:
                self.delete(token)
                del self._sessions[token]
