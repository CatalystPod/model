"""In-process model of the twin's HTTP contract. Opens no socket.

There is no write route. Records enter through the reviewed graph log and
observations through the platform's ingest (issue #24), never through here.
"""
import re
from urllib.parse import parse_qs, unquote, urlsplit

from . import graph as g, reconcile

API = "0.1.0"
LIMIT = 500


def error(status, code, detail):
    return status, {"api_version": API, "error": {"code": code, "detail": detail, "retryable": status in (429, 503)}}


def handle(records, method, url, scopes=("twin.read",)):
    u = urlsplit(url)
    q = {k: v[-1] for k, v in parse_qs(u.query).items()}
    path = unquote(u.path)
    known = path in ("/twin/events", "/twin/diff") or re.fullmatch(r"/twin/cp:[a-z]{3}:[^?]+", path)
    if not known:
        return error(404, "NO_SUCH_ROUTE", path)
    if method != "GET":
        return error(405, "READ_ONLY", "the twin has no write route")
    if "twin.read" not in scopes:
        return error(403, "SCOPE_REQUIRED", "twin.read")
    need = {"/twin/events": ("since", "until"), "/twin/diff": ("id", "from", "to")}.get(path, ("asOf",))
    for k in need:
        if k not in q:
            return error(400, "PARAMETER_REQUIRED", k)
    try:
        for k in ("since", "until", "from", "to", "asOf", "knownAt"):
            if k in q and not q[k].endswith("Z"):
                raise ValueError(f"{k} must be UTC and end in Z")
            if k in q:
                g.t(q[k])
        known_at = q.get("knownAt", g.FAR)
        if path == "/twin/events":
            rows = reconcile.events(records, q["since"], q["until"])
            start = int(q.get("cursor", 0))
            nxt = start + LIMIT
            return 200, {"api_version": API, "events": rows[start:nxt], "next_cursor": str(nxt) if nxt < len(rows) else None}
        if path == "/twin/diff":
            return 200, {"api_version": API, "id": q["id"], "from": q["from"], "to": q["to"], "known_at": known_at,
                         "changes": g.diff(records, q["id"], q["from"], q["to"], known_at)}
        return 200, {"api_version": API, **g.snapshot(records, path[len("/twin/"):], q["asOf"], known_at)}
    except KeyError as e:
        return error(404, "UNKNOWN_ID", str(e.args[0]))
    except ValueError as e:
        return error(400, "INVALID_PARAMETER", str(e))
