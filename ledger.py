"""AR3's own record of what happened: attempts, idempotency keys, approvals, scheduled retries,
usage counters and an append-only, hash-chained decision log.

Why it exists: AR3 used to trust the caller's attempt_number, so a caller that resent
"attempt 1" got a fresh retry key and no retry cap. Now AR3 counts attempts itself and derives
the key from its own count. SQLite is enough for one service; the same tables map 1:1 to
Postgres when AR3 runs on more than one machine.
"""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    merchant_id TEXT NOT NULL,
    payment_id TEXT NOT NULL,
    attempt_number INTEGER NOT NULL,
    error_code TEXT,
    network TEXT,
    advice_code TEXT,
    card_ref TEXT,
    at TEXT NOT NULL,
    UNIQUE (merchant_id, payment_id, attempt_number)
);
CREATE INDEX IF NOT EXISTS attempts_card ON attempts (merchant_id, card_ref, at);
CREATE TABLE IF NOT EXISTS advice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    merchant_id TEXT NOT NULL,
    payment_id TEXT NOT NULL,
    card_ref TEXT,
    code TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS advice_payment ON advice (merchant_id, payment_id, at);
CREATE INDEX IF NOT EXISTS advice_card ON advice (merchant_id, card_ref, at);
CREATE TABLE IF NOT EXISTS retry_keys (
    merchant_id TEXT NOT NULL,
    payment_id TEXT NOT NULL,
    attempt_number INTEGER NOT NULL,
    key TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (merchant_id, payment_id, attempt_number)
);
CREATE TABLE IF NOT EXISTS audit_log (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
    plan_hash TEXT PRIMARY KEY,
    approver TEXT NOT NULL,
    session TEXT,
    approved_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_hash TEXT NOT NULL UNIQUE,
    order_id TEXT NOT NULL,
    plan TEXT NOT NULL,
    run_at TEXT NOT NULL,
    status TEXT NOT NULL,            -- scheduled | running | done | failed | needs_review
    result TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_head (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    seq INTEGER NOT NULL,
    hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    bucket TEXT NOT NULL,            -- e.g. llm_calls:2026-12-12 or paypal_orders:2026-12-12
    count INTEGER NOT NULL,
    PRIMARY KEY (bucket)
);
"""

GENESIS = "0" * 64


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def _secret() -> bytes:
    """Server secret for keys and signatures. Set AR3_SECRET in production; a missing secret is
    replaced by a random one per process (keys then stay unguessable but change on restart)."""
    value = os.environ.get("AR3_SECRET")
    if value:
        return value.encode()
    global _RANDOM_SECRET
    if _RANDOM_SECRET is None:
        _RANDOM_SECRET = secrets.token_bytes(32)
    return _RANDOM_SECRET


_RANDOM_SECRET: bytes | None = None


def sign(payload: dict) -> str:
    """HMAC-SHA256 over the canonical JSON of a payload."""
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hmac.new(_secret(), body, hashlib.sha256).hexdigest()


def verify(payload: dict, signature: str) -> bool:
    return hmac.compare_digest(sign(payload), signature or "")


def derive_key(merchant_id: str, payment_id: str, attempt_number: int) -> str:
    """An idempotency key nobody can guess from the payment id. Same inputs, same key."""
    digest = hmac.new(_secret(), f"{merchant_id}|{payment_id}|{attempt_number}".encode(),
                      hashlib.sha256).hexdigest()[:32]
    return f"{payment_id}:attempt-{attempt_number}:{digest[:12]}"


class Ledger:
    """Thread-safe SQLite store. One instance per process; pass ':memory:' in tests."""

    def __init__(self, path: str | None = None):
        self.path = path or os.environ.get("AR3_DB_PATH", "ar3.db")
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        with self._lock:
            if self.path != ":memory:":
                self._db.execute("PRAGMA journal_mode=WAL")
            self._db.executescript(SCHEMA)

    # ---------- attempts ----------

    def record_attempt(self, merchant_id: str, payment_id: str, attempt_number: int,
                       error_code: str = "", network: str | None = None,
                       advice_code: str | None = None, card_ref: str | None = None) -> int:
        """Record a failed attempt (one row per attempt number). Advice codes are stored separately
        on every report, so a "do not retry" code is never lost to a duplicate attempt row."""
        with self._lock:
            self._db.execute(
                "INSERT OR IGNORE INTO attempts (merchant_id, payment_id, attempt_number, error_code,"
                " network, advice_code, card_ref, at) VALUES (?,?,?,?,?,?,?,?)",
                (merchant_id, payment_id, attempt_number, error_code, network, advice_code,
                 card_ref, iso(now())))
            if advice_code:
                self._db.execute(
                    "INSERT INTO advice (merchant_id, payment_id, card_ref, code, at) VALUES (?,?,?,?,?)",
                    (merchant_id, payment_id, card_ref, advice_code, iso(now())))
        return attempt_number

    def attempts(self, merchant_id: str, payment_id: str) -> int:
        """The attempt this failure report must be at least: the highest attempt reported, or the
        attempt AR3 already issued a retry key for, whichever is larger (0 if none). So a caller
        that keeps reporting "attempt 1" after AR3 issued the key for attempt 2 is counted as 2."""
        row = self._db.execute(
            "SELECT MAX(n) AS n FROM ("
            " SELECT MAX(attempt_number) AS n FROM attempts WHERE merchant_id=? AND payment_id=?"
            " UNION ALL"
            " SELECT MAX(attempt_number) AS n FROM retry_keys WHERE merchant_id=? AND payment_id=?)",
            (merchant_id, payment_id, merchant_id, payment_id)).fetchone()
        return row["n"] or 0

    def attempts_since(self, merchant_id: str, payment_id: str, since: datetime,
                       card_ref: str | None = None) -> int:
        """Attempts in a window: per card when a card reference is known (network limits are per
        card), otherwise per payment."""
        if card_ref:
            sql, args = "card_ref=?", (card_ref,)
        else:
            sql, args = "payment_id=?", (payment_id,)
        row = self._db.execute(
            f"SELECT COUNT(*) AS n FROM attempts WHERE merchant_id=? AND {sql} AND at>=?",
            (merchant_id, *args, iso(since))).fetchone()
        return row["n"]

    def advice_seen(self, merchant_id: str, payment_id: str, codes: set[str], days: int,
                    card_ref: str | None = None) -> bool:
        """Did this payment (or this card) get one of these advice codes in the last N days?"""
        marks = ",".join("?" for _ in codes)
        target = "(payment_id=? OR card_ref=?)" if card_ref else "payment_id=?"
        args = (payment_id, card_ref) if card_ref else (payment_id,)
        row = self._db.execute(
            f"SELECT 1 FROM advice WHERE merchant_id=? AND {target} AND code IN ({marks})"
            " AND at>=? LIMIT 1",
            (merchant_id, *args, *codes, iso(now() - timedelta(days=days)))).fetchone()
        return row is not None

    # ---------- idempotency keys ----------

    def retry_key(self, merchant_id: str, payment_id: str, attempt_number: int) -> str:
        """The key for this retry, created once and returned again on every repeat."""
        with self._lock:
            row = self._db.execute(
                "SELECT key FROM retry_keys WHERE merchant_id=? AND payment_id=? AND attempt_number=?",
                (merchant_id, payment_id, attempt_number)).fetchone()
            if row:
                return row["key"]
            key = derive_key(merchant_id, payment_id, attempt_number)
            self._db.execute(
                "INSERT INTO retry_keys (merchant_id, payment_id, attempt_number, key, created_at)"
                " VALUES (?,?,?,?,?)", (merchant_id, payment_id, attempt_number, key, iso(now())))
            return key

    # ---------- append-only audit log ----------

    @staticmethod
    def _link(prev_hash: str, at: str, kind: str, body: str) -> str:
        # Keyed with AR3_SECRET: someone with only database access can't rebuild a valid chain.
        return hmac.new(_secret(), f"{prev_hash}|{at}|{kind}|{body}".encode(), hashlib.sha256).hexdigest()

    def log(self, kind: str, payload: dict) -> str:
        """Append an event. Each row carries a keyed hash of the previous one, so edits show."""
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        with self._lock:
            prev = self._db.execute("SELECT hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
            prev_hash = prev["hash"] if prev else GENESIS
            at = iso(now())
            digest = self._link(prev_hash, at, kind, body)
            cur = self._db.execute(
                "INSERT INTO audit_log (at, kind, payload, prev_hash, hash) VALUES (?,?,?,?,?)",
                (at, kind, body, prev_hash, digest))
            self._db.execute("INSERT OR REPLACE INTO audit_head (id, seq, hash) VALUES (1, ?, ?)",
                             (cur.lastrowid, digest))
        return digest

    def head(self) -> dict | None:
        """The latest (seq, hash). Export it somewhere else (logs, object storage) on a schedule:
        if rows are later deleted from the end, verify_log(expected_head=...) catches it."""
        row = self._db.execute("SELECT seq, hash FROM audit_head WHERE id=1").fetchone()
        return dict(row) if row else None

    def verify_log(self, expected_head: dict | None = None) -> bool:
        """Recompute the chain. False if any row was changed or removed, if the newest rows were
        cut off (head mismatch), or if the chain doesn't reach a head exported earlier."""
        prev_hash, last_seq = GENESIS, 0
        hashes: dict[int, str] = {}
        for row in self._db.execute("SELECT * FROM audit_log ORDER BY seq"):
            if row["prev_hash"] != prev_hash or row["hash"] != self._link(
                    prev_hash, row["at"], row["kind"], row["payload"]):
                return False
            prev_hash, last_seq = row["hash"], row["seq"]
            hashes[last_seq] = prev_hash
        stored = self.head()
        if stored and (stored["seq"] != last_seq or stored["hash"] != prev_hash):
            return False
        if expected_head and hashes.get(expected_head["seq"]) != expected_head["hash"]:
            return False
        return True

    def trace(self, trace_id: str, limit: int = 200) -> list[dict]:
        """Every audit event for one failure, oldest first: decision, approval, execution..."""
        rows = self._db.execute(
            "SELECT * FROM audit_log WHERE json_extract(payload, '$.trace_id') = ? ORDER BY seq LIMIT ?",
            (trace_id, limit))
        return [dict(r) | {"payload": json.loads(r["payload"])} for r in rows]

    def events(self, kind: str | None = None, limit: int = 100) -> list[dict]:
        sql = "SELECT * FROM audit_log" + (" WHERE kind=?" if kind else "") + " ORDER BY seq DESC LIMIT ?"
        args = (kind, limit) if kind else (limit,)
        return [dict(r) | {"payload": json.loads(r["payload"])} for r in self._db.execute(sql, args)]

    # ---------- approvals (bound to one exact plan) ----------

    def approve(self, plan_hash: str, approver: str, ttl_minutes: int, session: str | None = None) -> dict:
        t = now()
        record = {"plan_hash": plan_hash, "approver": approver, "session": session,
                  "approved_at": iso(t), "expires_at": iso(t + timedelta(minutes=ttl_minutes))}
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO approvals (plan_hash, approver, session, approved_at, expires_at,"
                " used_at) VALUES (:plan_hash, :approver, :session, :approved_at, :expires_at, NULL)",
                record)
        self.log("approval", record)
        return record

    def approval(self, plan_hash: str) -> dict | None:
        row = self._db.execute("SELECT * FROM approvals WHERE plan_hash=?", (plan_hash,)).fetchone()
        return dict(row) if row else None

    def use_approval(self, plan_hash: str) -> bool:
        """Consume an approval atomically. False if it was already used: one approval, one run."""
        with self._lock:
            cur = self._db.execute(
                "UPDATE approvals SET used_at=? WHERE plan_hash=? AND used_at IS NULL",
                (iso(now()), plan_hash))
            return cur.rowcount == 1

    # ---------- scheduled retries ----------

    def schedule(self, plan_hash: str, order_id: str, plan: dict, run_at: datetime) -> int:
        with self._lock:
            cur = self._db.execute(
                "INSERT OR IGNORE INTO jobs (plan_hash, order_id, plan, run_at, status, updated_at)"
                " VALUES (?,?,?,?, 'scheduled', ?)",
                (plan_hash, order_id, json.dumps(plan, default=str), iso(run_at), iso(now())))
            if cur.rowcount == 1:
                return cur.lastrowid
            return self._db.execute("SELECT id FROM jobs WHERE plan_hash=?", (plan_hash,)).fetchone()["id"]

    def sweep_stuck(self, older_than_minutes: int = 30) -> int:
        """A job left 'running' (worker died mid-job) may or may not have captured: never rerun
        it, send it to a person."""
        cutoff = iso(now() - timedelta(minutes=older_than_minutes))
        with self._lock:
            cur = self._db.execute(
                "UPDATE jobs SET status='needs_review', result=?, updated_at=?"
                " WHERE status='running' AND updated_at<?",
                (json.dumps({"summary": "worker stopped mid-job; check the order before any retry"}),
                 iso(now()), cutoff))
            return cur.rowcount

    def claim_due(self, limit: int = 20) -> list[dict]:
        """Atomically move due jobs to 'running' so two workers never run the same job."""
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM jobs WHERE status='scheduled' AND run_at<=? ORDER BY run_at LIMIT ?",
                (iso(now()), limit)).fetchall()
            claimed = []
            for r in rows:
                cur = self._db.execute(
                    "UPDATE jobs SET status='running', updated_at=? WHERE id=? AND status='scheduled'",
                    (iso(now()), r["id"]))
                if cur.rowcount:
                    claimed.append(dict(r) | {"plan": json.loads(r["plan"])})
            return claimed

    def finish_job(self, job_id: int, status: str, result: dict) -> None:
        with self._lock:
            self._db.execute("UPDATE jobs SET status=?, result=?, updated_at=? WHERE id=?",
                             (status, json.dumps(result, default=str), iso(now()), job_id))

    def jobs(self, status: str | None = None) -> list[dict]:
        sql = "SELECT * FROM jobs" + (" WHERE status=?" if status else "") + " ORDER BY run_at"
        return [dict(r) for r in self._db.execute(sql, (status,) if status else ())]

    # ---------- usage counters (survive restarts) ----------

    def take(self, bucket: str, limit: int, by: int = 1) -> bool:
        """Atomically add `by` to a counter only if it stays within `limit`."""
        with self._lock:
            self._db.execute("INSERT OR IGNORE INTO usage (bucket, count) VALUES (?, 0)", (bucket,))
            cur = self._db.execute("UPDATE usage SET count = count + ? WHERE bucket=? AND count + ? <= ?",
                                   (by, bucket, by, limit))
            return cur.rowcount == 1

    def bump(self, bucket: str, by: int = 1) -> int:
        with self._lock:
            self._db.execute(
                "INSERT INTO usage (bucket, count) VALUES (?, ?)"
                " ON CONFLICT(bucket) DO UPDATE SET count = count + excluded.count", (bucket, by))
            return self._db.execute("SELECT count FROM usage WHERE bucket=?", (bucket,)).fetchone()["count"]

    def usage(self, bucket: str) -> int:
        row = self._db.execute("SELECT count FROM usage WHERE bucket=?", (bucket,)).fetchone()
        return row["count"] if row else 0


_default: Ledger | None = None
_default_lock = threading.Lock()


def default_ledger() -> Ledger:
    """The process-wide ledger (AR3_DB_PATH, default ./ar3.db)."""
    global _default
    with _default_lock:
        if _default is None:
            _default = Ledger()
        return _default


def today_bucket(name: str) -> str:
    return f"{name}:{now().date().isoformat()}"
