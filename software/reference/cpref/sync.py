"""CP-B1 reference model: outbox, inbox and desired-state acceptance.

SQLite supplies real transactions so crash tests exercise real rollback. The
choice of SQLite here is a test convenience, not the production decision.
"""
import json
import sqlite3

from .common import digest, schema_errors, ts



class CrashInjected(Exception):
    pass


def make_message(site, stream, epoch, seq, event_time, kind, body, event_id=None):
    m = {"schema": "cp.sync.message/1.0", "site_id": site, "stream": stream, "epoch": epoch, "seq": seq,
         "event_id": event_id or f"{site}:{stream}:{epoch}:{seq}", "event_time": event_time, "type": kind, "body": body}
    m["digest"] = digest(m)
    return m


def make_batch(messages, cursor, batch_id):
    first = messages[0]
    b = {"schema": "cp.sync.batch/1.0", "batch_id": batch_id, "site_id": first["site_id"],
         "stream": first["stream"], "epoch": first["epoch"], "cursor": cursor, "messages": messages}
    b["digest"] = digest(b)
    return b


class Outbox:
    """Durable sender. Entries leave only after the receiver acknowledges them."""

    def __init__(self, site, stream, epoch):
        self.site, self.stream, self.epoch = site, stream, epoch
        self.next_seq, self.acked, self.pending = 1, 0, {}
        self.sent = 0  # highest sequence ever put on the wire

    def add(self, event_time, kind, body):
        m = make_message(self.site, self.stream, self.epoch, self.next_seq, event_time, kind, body)
        self.pending[self.next_seq] = m
        self.next_seq += 1
        return m

    def ack(self, cursor):
        if cursor >= self.next_seq:
            raise ValueError("acknowledgement is ahead of anything sent")
        self.acked = max(self.acked, cursor)
        for seq in [s for s in self.pending if s <= self.acked]:
            del self.pending[seq]

    def shed(self, from_seq, through_seq, event_time, reason):
        """Replace never-sent entries with one explicit gap. Never drop silently.

        An entry that was sent may already be stored by the receiver, so reusing its
        sequence for a gap would look like equivocation.
        """
        if from_seq <= max(self.acked, self.sent) or through_seq >= self.next_seq or from_seq > through_seq:
            raise ValueError("gap must cover entries that exist and were never sent")
        for seq in range(from_seq, through_seq + 1):
            self.pending.pop(seq, None)
        self.pending[from_seq] = make_message(self.site, self.stream, self.epoch, from_seq, event_time,
                                              "gap.declared", {"through_seq": through_seq, "reason": reason})

    def batches(self, size, prefix="b"):
        msgs = [self.pending[s] for s in sorted(self.pending)]
        self.sent = max([self.sent, *self.pending])
        return [make_batch(msgs[i:i + size], self.acked, f"{prefix}{i // size}") for i in range(0, len(msgs), size)]


class Receiver:
    """Inbox with atomic deduplication, ordering and effect."""

    def __init__(self, site, stream, epoch, path=":memory:"):
        self.site, self.stream = site, stream
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INTEGER);
          CREATE TABLE IF NOT EXISTS inbox(epoch INT, seq INT, digest TEXT, msg TEXT, applied INT DEFAULT 0,
                                           PRIMARY KEY(epoch, seq));
          CREATE TABLE IF NOT EXISTS disposition(epoch INT, seq INT, code TEXT, PRIMARY KEY(epoch, seq));
          CREATE TABLE IF NOT EXISTS quarantine(id INTEGER PRIMARY KEY, epoch INT, seq INT, code TEXT, msg TEXT);
          CREATE TABLE IF NOT EXISTS gap(epoch INT, from_seq INT, through_seq INT, reason TEXT);
          CREATE TABLE IF NOT EXISTS object(name TEXT PRIMARY KEY, rev INT, source TEXT, spec TEXT, frozen INT DEFAULT 0);
          CREATE TABLE IF NOT EXISTS effect(kind TEXT, k TEXT, n INT, PRIMARY KEY(kind, k, n));
          CREATE TABLE IF NOT EXISTS asset(asset_id TEXT PRIMARY KEY, identity_epoch INT);
        """)
        self.db.execute("INSERT OR IGNORE INTO meta VALUES('epoch', ?), ('cursor', 0), ('clock', 1)", (epoch,))
        self.fail_before_commit = False

    def __del__(self):
        if hasattr(self, "db"):
            self.db.close()

    def _meta(self, key):
        return self.db.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()[0]

    epoch = property(lambda self: self._meta("epoch"))
    cursor = property(lambda self: self._meta("cursor"))

    def set_clock(self, trusted):
        self.db.execute("UPDATE meta SET v=? WHERE k='clock'", (int(trusted),))

    def mark_restored(self, at):
        """After a restore the site may have lost refusals and local changes, so older intent needs a new approval."""
        self.db.execute("INSERT OR REPLACE INTO meta VALUES('restored_at', ?)", (at,))

    def register_asset(self, asset_id, identity_epoch):
        self.db.execute("INSERT OR REPLACE INTO asset VALUES(?,?)", (asset_id, identity_epoch))

    def advance_epoch(self, new_epoch, ownership_record):
        """Only a dual-signed ownership record moves the epoch. Traffic never does."""
        ok = (ownership_record.get("site_id") == self.site and ownership_record.get("epoch") == new_epoch
              and new_epoch == self.epoch + 1 and len(set(ownership_record.get("approved_by", []))) >= 2)
        if not ok:
            raise PermissionError("OWNERSHIP_RECORD_INVALID")
        self.db.execute("BEGIN IMMEDIATE")
        self.db.execute("UPDATE meta SET v=? WHERE k='epoch'", (new_epoch,))
        self.db.execute("UPDATE meta SET v=0 WHERE k='cursor'")
        self.db.execute("COMMIT")

    # -- POST /sync/batches ----------------------------------------------------
    def receive(self, batch, caller_site, now):
        if schema_errors("sync-batch", batch) or batch["digest"] != digest(batch):
            return self._error("BATCH_INVALID", "NEVER")
        if caller_site != self.site or batch["site_id"] != self.site or batch["stream"] != self.stream:
            return self._error("SITE_SCOPE", "NEVER")
        if batch["epoch"] < self.epoch:
            return self._error("STALE_EPOCH", "AFTER_REFRESH")
        if batch["epoch"] > self.epoch:
            return self._error("UNRECOGNISED_EPOCH", "AFTER_REFRESH")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            results = [self._store(m) for m in batch["messages"]]
            self._apply_contiguous(now)
            if self.fail_before_commit:
                raise CrashInjected()
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        for r in results:
            code = self.disposition(r["seq"])
            r["disposition"] = code
        return {"batch_id": batch["batch_id"], "epoch": self.epoch, "cursor": self.cursor,
                "missing": self.missing(), "results": results}

    @staticmethod
    def _error(code, retry):
        return {"schema": "cp.error/1.0", "code": code, "message": code.replace("_", " ").lower(),
                "retry": retry, "correlation_id": "synthetic"}

    def _store(self, m):
        seq = m.get("seq")
        valid = (not schema_errors("sync-message", m) and m["digest"] == digest(m) and m["site_id"] == self.site
                 and m["stream"] == self.stream and m["epoch"] == self.epoch)
        if not valid:
            # An unreadable message must not advance the cursor: its sequence is not trustworthy.
            self._quarantine(m, "MESSAGE_INVALID")
            return {"seq": seq, "status": "QUARANTINED", "code": "MESSAGE_INVALID"}
        row = self.db.execute("SELECT digest FROM inbox WHERE epoch=? AND seq=?", (self.epoch, seq)).fetchone()
        if row:
            if row[0] == m["digest"]:
                return {"seq": seq, "status": "DUPLICATE"}
            self._quarantine(m, "SEQUENCE_REUSED")
            return {"seq": seq, "status": "QUARANTINED", "code": "SEQUENCE_REUSED"}
        if seq <= self.cursor:
            # Inside a declared gap. The late original is evidence, not something to apply.
            self._quarantine(m, "LATE_AFTER_GAP")
            return {"seq": seq, "status": "QUARANTINED", "code": "LATE_AFTER_GAP"}
        self.db.execute("INSERT INTO inbox(epoch, seq, digest, msg) VALUES(?,?,?,?)",
                        (self.epoch, seq, m["digest"], json.dumps(m)))
        return {"seq": seq, "status": "STORED"}

    def _quarantine(self, m, code):
        self.db.execute("INSERT INTO quarantine(epoch, seq, code, msg) VALUES(?,?,?,?)",
                        (self.epoch, m.get("seq"), code, json.dumps(m)))

    def _apply_contiguous(self, now):
        while True:
            seq = self.cursor + 1
            row = self.db.execute("SELECT msg FROM inbox WHERE epoch=? AND seq=?", (self.epoch, seq)).fetchone()
            if not row:
                return
            m = json.loads(row[0])
            through = seq
            if m["type"] == "gap.declared":
                through = max(seq, m["body"]["through_seq"])
                for (held,) in self.db.execute("SELECT msg FROM inbox WHERE epoch=? AND seq>? AND seq<=? AND applied=0",
                                               (self.epoch, seq, through)).fetchall():
                    self._quarantine(json.loads(held), "LATE_AFTER_GAP")
                self.db.execute("INSERT INTO gap VALUES(?,?,?,?)", (self.epoch, seq, through, m["body"]["reason"]))
                code = "GAP_RECORDED"
            elif m["type"] == "fact.recorded":
                self._effect("fact", m["event_id"], 1)
                code = "FACT_RECORDED"
            else:
                code = self._intent(m, now)
                if code == "HOLD_CLOCK_UNTRUSTED":
                    return  # Stays in the inbox. The cursor does not pass it.
            self.db.execute("INSERT INTO disposition VALUES(?,?,?)", (self.epoch, seq, code))
            self.db.execute("UPDATE inbox SET applied=1 WHERE epoch=? AND seq=?", (self.epoch, seq))
            self.db.execute("UPDATE meta SET v=? WHERE k='cursor'", (through,))

    def _effect(self, kind, key, n):
        """The primary key makes a second effect impossible, not merely unlikely."""
        self.db.execute("INSERT INTO effect VALUES(?,?,?)", (kind, key, n))

    def _intent(self, m, now):
        body = m["body"]
        row = self.db.execute("SELECT rev, frozen, source FROM object WHERE name=?", (body["object"],)).fetchone()
        rev, frozen, source = row or (0, 0, "FLEET")
        if m["type"] == "intent.withdrawn":
            if rev != body["rev"]:
                return "STALE_REVISION"
            self.db.execute("UPDATE object SET rev=rev+1, spec='null', source='LOCAL' WHERE name=?", (body["object"],))
            return "WITHDRAWN"
        if not self._meta("clock"):
            return "HOLD_CLOCK_UNTRUSTED"
        if ts(now) >= ts(body["not_after"]):
            return "EXPIRED"
        restored = self.db.execute("SELECT v FROM meta WHERE k='restored_at'").fetchone()
        if restored and ts(m["event_time"]) <= ts(restored[0]):
            return "REAPPROVAL_REQUIRED"
        if "asset_id" in body:
            held = self.db.execute("SELECT identity_epoch FROM asset WHERE asset_id=?", (body["asset_id"],)).fetchone()
            if not held or held[0] != body["identity_epoch"]:
                return "IDENTITY_CHANGED"
        if frozen:
            self._quarantine(m, "OBJECT_FROZEN")
            return "CONFLICT_QUARANTINED"
        if body["rev"] <= rev and source == "FLEET":
            return "STALE_REVISION"
        if body["base_rev"] != rev or body["rev"] <= rev:
            # Includes an equal revision written locally: same number, different author, real conflict.
            self._quarantine(m, "BASE_REVISION_CONFLICT")
            self.db.execute("INSERT INTO object VALUES(?,?,'LOCAL','null',1) ON CONFLICT(name) DO UPDATE SET frozen=1",
                            (body["object"], rev))
            return "CONFLICT_QUARANTINED"
        self.db.execute("INSERT INTO object VALUES(?,?,'FLEET',?,0) ON CONFLICT(name) DO UPDATE SET "
                        "rev=excluded.rev, source='FLEET', spec=excluded.spec", (body["object"], body["rev"], json.dumps(body["spec"])))
        self._effect("desired", body["object"], body["rev"])
        return "ACCEPTED"

    # -- local authority -------------------------------------------------------
    def local_change(self, name, spec):
        row = self.db.execute("SELECT rev FROM object WHERE name=?", (name,)).fetchone()
        rev = (row[0] if row else 0) + 1
        self.db.execute("INSERT INTO object VALUES(?,?,'LOCAL',?,0) ON CONFLICT(name) DO UPDATE SET "
                        "rev=excluded.rev, source='LOCAL', spec=excluded.spec", (name, rev, json.dumps(spec)))
        return rev

    def resolve(self, name, resolver_kind):
        """A site person clears the freeze. The quarantined intent is not applied; fleet must reissue."""
        if resolver_kind != "human":
            raise PermissionError("RESOLVER_NOT_HUMAN")
        self.db.execute("UPDATE object SET frozen=0 WHERE name=?", (name,))

    # -- reads -----------------------------------------------------------------
    def disposition(self, seq):
        row = self.db.execute("SELECT code FROM disposition WHERE epoch=? AND seq=?", (self.epoch, seq)).fetchone()
        return row[0] if row else None

    def missing(self):
        """Contiguous ranges absent below the highest stored sequence."""
        have = [r[0] for r in self.db.execute(
            "SELECT seq FROM inbox WHERE epoch=? AND seq>? ORDER BY seq", (self.epoch, self.cursor))]
        out, expect = [], self.cursor + 1
        for seq in have:
            if seq > expect:
                out.append([expect, seq - 1])
            expect = seq + 1
        return out

    def count(self, table, where="1=1"):
        return self.db.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]

    def snapshot(self, now):
        s = {"schema": "cp.site.snapshot/1.0", "site_id": self.site, "authority_epoch": self.epoch, "taken_at": now,
             "clock": "TRUSTED" if self._meta("clock") else "UNTRUSTED", "cursors": {self.stream: self.cursor},
             "objects": [{"object": n, "rev": r, "source": src, "spec": json.loads(sp) or {}, "frozen": bool(f)}
                         for n, r, src, sp, f in self.db.execute("SELECT * FROM object ORDER BY name")],
             "gaps": [{"from_seq": a, "through_seq": b, "reason": c} for a, b, c in
                      self.db.execute("SELECT from_seq, through_seq, reason FROM gap ORDER BY from_seq")],
             "quarantine": [{"seq": a, "code": b} for a, b in
                            self.db.execute("SELECT seq, code FROM quarantine ORDER BY id")]}
        s["digest"] = digest(s)
        return s


# -- singleton workload leases -------------------------------------------------
def lease_view(granted_at, ttl_s, skew_s, stop_s, now):
    """Site stops before expiry; fleet re-places only after expiry. The margin covers skew and stop time."""
    expiry = ts(granted_at).timestamp() + ttl_s
    t = ts(now).timestamp()
    return {"site_may_run": t < expiry - skew_s - stop_s,
            "site_must_be_stopped": t >= expiry - skew_s,
            "fleet_may_replace": t >= expiry + skew_s}


# -- sizing --------------------------------------------------------------------
def outbox_size(events_per_s, bytes_per_event, retention_h, overhead, reserve):
    """Bytes of disk for the outbox. overhead covers indexes and WAL; reserve is free space kept back."""
    raw = events_per_s * bytes_per_event * retention_h * 3600
    return {"raw_gb": raw / 1e9, "disk_gb": raw * overhead / (1 - reserve) / 1e9}


def drain_hours(events_per_s, bytes_per_event, outage_h, link_mbps, usable_fraction):
    """Time to clear a backlog while live events continue. None means it never drains."""
    live = events_per_s * bytes_per_event * 8 / 1e6
    spare = link_mbps * usable_fraction - live
    return None if spare <= 0 else live * outage_h / spare


