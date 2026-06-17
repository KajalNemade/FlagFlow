from __future__ import annotations
import threading
import time
from dataclasses import dataclass
from typing import Any


@dataclass
class _Entry:
    value: Any
    expires: float


class FlagCache:
    def __init__(self, ttl: int = 30) -> None:
        self._ttl   = ttl
        self._store: dict[str, _Entry] = {}
        self._lock  = threading.RLock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            e = self._store.get(key)
            if e is None or time.monotonic() > e.expires:
                return None
            return e.value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = _Entry(value=value, expires=time.monotonic() + self._ttl)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
