import time
import threading
from collections import deque
from typing import Deque, Dict


class SlidingWindowRateLimiter:
    """Simple in-memory sliding window rate limiter.

    Not suitable for multi-instance deployments without a shared backend.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events_by_key: Dict[str, Deque[float]] = {}

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.time()
        window_start = now - float(window_seconds)
        with self._lock:
            bucket = self._events_by_key.get(key)
            if bucket is None:
                bucket = deque()
                self._events_by_key[key] = bucket
            # purge old
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True
