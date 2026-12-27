"""The audit log: a record of every request, decision and outcome that nobody can quietly change.

Each entry carries the signature of the entry before it, and every signature
is made with a secret key that only this server knows. Change, remove or
reorder any entry and the check fails and names the first entry that is wrong.

The key is made fresh each time the server starts, or taken from the
environment variable DESK_AUDIT_KEY. A report can be checked by the server
that made it.
"""

import hashlib
import hmac
import json
import os
import secrets
import threading
from datetime import datetime, timezone

START = "start"


def _plain(value):
    """The same facts in one fixed form, so 15.0 and 15 (which a browser makes of it) sign the same."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def _sign(key, entry):
    text = json.dumps(_plain(entry), sort_keys=True, separators=(",", ":"))
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()


class AuditLog:
    def __init__(self, key=None):
        env = os.environ.get("DESK_AUDIT_KEY")
        self.key = key or (env.encode() if env else secrets.token_bytes(32))
        self.entries: list[dict] = []
        self.lock = threading.Lock()

    def add(self, kind, **details):
        """Write one entry: what happened (kind) and the facts about it."""
        with self.lock:
            entry = {
                "n": len(self.entries) + 1,
                "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "kind": kind,
                "details": details,
                "prev": self.entries[-1]["signature"] if self.entries else START,
            }
            entry["signature"] = _sign(self.key, entry)
            self.entries.append(entry)
            return entry

    def report(self):
        """Everything, ready to download."""
        with self.lock:
            entries = [dict(e) for e in self.entries]
        return {"entries": entries, "head": entries[-1]["signature"] if entries else START}

    def verify(self, report):
        """Check a report. Returns {"ok": True, "count": n} or says which entry is wrong and why."""
        entries = report.get("entries") if isinstance(report, dict) else None
        if not isinstance(entries, list):
            return {"ok": False, "reason": "This is not an audit report."}
        previous = START
        for position, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict) or "signature" not in entry:
                return {"ok": False, "bad_entry": position, "reason": "Entry is incomplete."}
            body = {k: v for k, v in entry.items() if k != "signature"}
            if entry.get("n") != position:
                return {"ok": False, "bad_entry": position, "reason": "Entries are out of order or one is missing."}
            if entry.get("prev") != previous:
                return {"ok": False, "bad_entry": position, "reason": "It does not follow the entry before it."}
            if not hmac.compare_digest(_sign(self.key, body), str(entry["signature"])):
                return {"ok": False, "bad_entry": position, "reason": "The content was changed."}
            previous = entry["signature"]
        if report.get("head") != previous:
            return {"ok": False, "bad_entry": len(entries) + 1, "reason": "Entries are missing at the end."}
        return {"ok": True, "count": len(entries)}
