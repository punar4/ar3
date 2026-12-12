"""Rate limits for anything that costs money (model calls, PayPal calls): per session, per client
IP and per day. Used by the demo (app.py) and the API (api.py).

Per-day totals live in the ledger, so a restart doesn't reset them. Per-session and per-IP
windows live in memory: they reset on restart, which is fine, because the daily cap still holds.
"""

import threading
import time
from collections import defaultdict, deque

import ledger as lg

# Defaults for the public demo; the API reads its own from the environment.
LLM_CALLS_PER_DAY = 300          # every real model call counts (one payment can use up to 3)
LLM_CALLS_PER_SESSION_HOUR = 30
LLM_CALLS_PER_IP_HOUR = 60
PAYPAL_ORDERS_PER_DAY = 200
PAYPAL_ORDERS_PER_SESSION_HOUR = 10
PAYPAL_CALLS_PER_SESSION_HOUR = 60


class SlidingWindow:
    """At most `limit` events per `seconds` for each key. Thread-safe."""

    def __init__(self, limit: int, seconds: int):
        self.limit, self.seconds = limit, seconds
        self._events: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, cost: int = 1) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._events[key]
            while q and now - q[0] > self.seconds:
                q.popleft()
            if len(q) + cost > self.limit:
                return False
            q.extend([now] * cost)
            return True

    def remaining(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            q = self._events[key]
            while q and now - q[0] > self.seconds:
                q.popleft()
            return max(0, self.limit - len(q))


class DailyCap:
    """A per-day total stored in the ledger (survives restarts)."""

    def __init__(self, name: str, limit: int, ledger: lg.Ledger | None = None):
        self.name, self.limit, self._ledger = name, limit, ledger

    @property
    def ledger(self) -> lg.Ledger:
        return self._ledger or lg.default_ledger()

    def used(self) -> int:
        return self.ledger.usage(lg.today_bucket(self.name))

    def allow(self, cost: int = 1) -> bool:
        """Check and count in one atomic step, so parallel requests can't overshoot the cap."""
        return self.ledger.take(lg.today_bucket(self.name), self.limit, cost)


def client_ip(headers: dict | None, direct_ip: str | None = None) -> str:
    """Best-effort client IP. The proxy in front of us (Render) appends the real address to
    X-Forwarded-For, so the LAST entry is the one a client can't forge; the first entries can
    be anything the client sent."""
    if direct_ip:
        return direct_ip
    forwarded = (headers or {}).get("X-Forwarded-For") or (headers or {}).get("x-forwarded-for") or ""
    parts = [p.strip() for p in forwarded.split(",") if p.strip()]
    return parts[-1] if parts else "unknown"
