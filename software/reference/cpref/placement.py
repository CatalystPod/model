"""CP-B4 reference model: admission against memory, power, heat, data and isolation.

REJECT means the request cannot run at this site as written.
DEFER means it could run, but not on current facts.
"""
import copy
from datetime import timedelta

from .common import age_s, plus, schema_errors, ts

HEADROOM_MAX_AGE_S = 60
RESERVATION_S = 300


def accelerator_need_gb(mem, devices):
    """Memory needed on each device. Weights and cache shard; runtime overhead repeats per device."""
    return ((mem["weights_gb"] + mem["kv_cache_gb"]) / devices + mem["runtime_gb"]) * (1 + mem["fragmentation"])


def kv_cache_gb(layers, kv_heads, head_dim, bytes_per_value, tokens):
    """Two tensors, key and value, for each layer and token."""
    return 2 * layers * kv_heads * head_dim * bytes_per_value * tokens / 1e9


def decide(req, snap, now):
    out = {"schema": "cp.placement.decision/1.0", "request_id": req.get("request_id", "unknown"), "decision": "REJECT", "reasons": [],
           "assignments": [], "reservation": None, "snapshot_id": snap["snapshot_id"], "decided_at": now}
    if schema_errors("placement-request", req):
        return {**out, "reasons": ["SCHEMA_INVALID"]}
    permanent = _never_fits(req, snap, now)
    if permanent:
        return {**out, "reasons": permanent}
    if len(_assign(req, _idle(snap, now), now)[0]) < req["replicas"]:
        return {**out, "reasons": ["SITE_TOO_SMALL"]}
    waiting = _not_now(req, snap)
    if waiting:
        return {**out, "decision": "DEFER", "reasons": waiting}
    assigned, blockers = _assign(req, snap, now)
    if len(assigned) < req["replicas"]:
        return {**out, "decision": "DEFER", "reasons": sorted(blockers) or ["CAPACITY_BUSY"]}
    res = {"expires_at": plus(now, RESERVATION_S), "power_w": req["per_replica"]["power_w"] * req["replicas"]}
    out.update(decision="ADMIT", assignments=[{"replica": i, "node": n} for i, n in enumerate(assigned)], reservation=res)
    if snap["wan"] == "DOWN":
        out["degraded_policy"] = "LOCAL_DATA_ONLY"
    return out


def _never_fits(req, snap, now):
    reasons, need = [], req["per_replica"]
    if ts(now) >= ts(req["not_after"]):
        reasons.append("REQUEST_EXPIRED")
    if req["deadline"] and ts(now) + timedelta(seconds=req["duration_s"]) > ts(req["deadline"]):
        reasons.append("DEADLINE_INFEASIBLE")
    nodes = snap["nodes"]
    if need.get("accelerators"):
        with_devices = [n for n in nodes if n["accelerators_total"] >= need["accelerators"]]
        per_device = accelerator_need_gb(need["accelerator_memory"], need["accelerators"])
        if not with_devices:
            reasons.append("NO_NODE_WITH_ACCELERATORS")
        elif not any(n["accelerator_memory_gb"] >= per_device for n in with_devices):
            reasons.append("ACCELERATOR_MEMORY_EXCEEDED")
    if not any(n["cpu_total"] >= need["cpu"] and n["memory_total_gb"] >= need["memory_gb"] for n in nodes):
        reasons.append("NODE_TOO_SMALL")
    for kind, field in (("electrical", "circuit"), ("thermal", "cooling")):
        used = {n[field] for n in nodes}
        best = max((d["limit_w"] - d["reserve_w"] for k, d in snap["headroom"][kind].items() if k in used), default=0)
        if best < need["power_w"]:
            reasons.append(f"{kind.upper()}_LIMIT_EXCEEDED")
    domain = {"rack": "rack", "node": "node"}.get(req["spread"])
    if domain and len({n[domain] for n in nodes}) < req["replicas"]:
        reasons.append("TOO_FEW_FAILURE_DOMAINS")
    if req["data"]["dataset"] and req["data"]["dataset"] not in snap["datasets"]:
        reasons.append("DATASET_UNKNOWN")
    return reasons


def _idle(snap, now):
    """The same site with nothing running. If a request fails here, waiting cannot help."""
    snap = copy.deepcopy(snap)
    for n in snap["nodes"]:
        n.update(state="IN_SERVICE", cpu_free=n["cpu_total"], memory_free_gb=n["memory_total_gb"], tenants=[],
                 accelerators_free=n["accelerators_total"], scratch_free_gb=float("inf"))
    for kind in snap["headroom"].values():
        for d in kind.values():
            d.update(used_w=d.get("base_w", 0), observed_at=now, quality="GOOD")
    return snap


def _suitable(need, n):
    """Fixed properties only. An unsuitable node is skipped, not reported as a blocker."""
    if n["cpu_total"] < need["cpu"] or n["memory_total_gb"] < need["memory_gb"]:
        return False
    return not need.get("accelerators") or (
        n["accelerators_total"] >= need["accelerators"]
        and n["accelerator_memory_gb"] >= accelerator_need_gb(need["accelerator_memory"], need["accelerators"]))


def _not_now(req, snap):
    reasons = []
    if snap["wan"] == "DOWN" and req["requires_wan"]:
        reasons.append("WAN_DOWN")
    if req["data"]["dataset"]:
        d = snap["datasets"][req["data"]["dataset"]]
        if snap["wan"] == "DOWN" and not d["local"]:
            reasons.append("DATA_NOT_LOCAL")
        if d["healthy_replicas"] < req["data"]["min_replicas"]:
            reasons.append("DATA_REPLICAS_UNAVAILABLE")
    return reasons


def _headroom(snap, kind, name, now):
    """Watts available, or None when the reading cannot support a commitment."""
    d = snap["headroom"][kind].get(name)
    if d is None or d["quality"] != "GOOD" or not -5 <= age_s(d["observed_at"], now) <= HEADROOM_MAX_AGE_S:
        return None
    return d["limit_w"] - d["reserve_w"] - d["used_w"]


def _assign(req, snap, now):
    """First fit in name order, so the same facts always give the same answer."""
    groups = sorted({n["fabric"] for n in snap["nodes"]}) if req["gang"] else [None]
    best, blockers = [], set()
    for fabric in groups:
        chosen, taken, watts = [], set(), {}
        free = {n["node"]: dict(n) for n in snap["nodes"]}
        for _ in range(req["replicas"]):
            for n in sorted(free.values(), key=lambda x: x["node"]):
                if (fabric and n["fabric"] != fabric) or not _suitable(req["per_replica"], n):
                    continue
                why = _blocked(req, n, snap, now, taken, watts)
                if why:
                    blockers.add(why)
                    continue
                need = req["per_replica"]
                n["cpu_free"] -= need["cpu"]
                n["memory_free_gb"] -= need["memory_gb"]
                n["scratch_free_gb"] -= req["data"].get("scratch_gb", 0)
                n["accelerators_free"] -= need.get("accelerators", 0)
                for key in (("electrical", n["circuit"]), ("thermal", n["cooling"])):
                    watts[key] = watts.get(key, 0) + need["power_w"]
                taken.add(n[req["spread"]] if req["spread"] != "none" else None)
                chosen.append(n["node"])
                break
            else:
                break
        if len(chosen) == req["replicas"]:
            return chosen, set()
        best = max(best, chosen, key=len)
    # A used failure domain is a consequence of the other blockers unless it is the only one.
    return best, (blockers - {"FAILURE_DOMAIN_USED"}) or blockers


def _blocked(req, n, snap, now, taken, watts):
    need = req["per_replica"]
    if n["state"] != "IN_SERVICE":
        return "NODE_NOT_IN_SERVICE"
    if req["spread"] != "none" and n[req["spread"]] in taken:
        return "FAILURE_DOMAIN_USED"
    if not _isolation_ok(req, n["tenants"]):
        return "TENANT_ISOLATION"
    if n["cpu_free"] < need["cpu"] or n["memory_free_gb"] < need["memory_gb"] or n["scratch_free_gb"] < req["data"].get("scratch_gb", 0):
        return "CAPACITY_BUSY"
    if n["accelerators_free"] < need.get("accelerators", 0):
        return "ACCELERATORS_BUSY"
    for kind, name in (("electrical", n["circuit"]), ("thermal", n["cooling"])):
        room = _headroom(snap, kind, name, now)
        if room is None:
            return f"{kind.upper()}_HEADROOM_STALE"
        if room - watts.get((kind, name), 0) < need["power_w"]:
            return f"{kind.upper()}_HEADROOM_SHORT"
    return None


def _isolation_ok(req, tenants):
    """A node marked dedicated:<tenant> takes that tenant only, whatever the newcomer asks for."""
    mine = {req["tenant_id"], f"dedicated:{req['tenant_id']}"}
    others = [t for t in tenants if t not in mine]
    if req["isolation"] == "dedicated_node":
        return not others
    return not any(t.startswith("dedicated:") for t in others)


class Placer:
    """Adds idempotency and reservations, so one request cannot commit capacity twice."""

    def __init__(self):
        self.decided = {}

    def post(self, req, snap, now):
        old = self.decided.get(req["request_id"])
        if old:
            if old[0] != req:
                return {"schema": "cp.error/1.0", "code": "REQUEST_ID_REUSED", "message": "request id used with another body",
                        "retry": "NEVER", "correlation_id": "synthetic"}
            if old[1]["decision"] != "DEFER":
                return old[1]
        got = decide(req, self._with_reservations(snap, now), now)
        self.decided[req["request_id"]] = (req, got)
        return got

    def _with_reservations(self, snap, now):
        """Subtract live reservations the snapshot may not show yet."""
        snap = copy.deepcopy(snap)
        nodes = {n["node"]: n for n in snap["nodes"]}
        for req, got in self.decided.values():
            if got["decision"] != "ADMIT" or ts(now) >= ts(got["reservation"]["expires_at"]):
                continue
            need = req["per_replica"]
            for a in got["assignments"]:
                n = nodes[a["node"]]
                n["cpu_free"] -= need["cpu"]
                n["memory_free_gb"] -= need["memory_gb"]
                n["accelerators_free"] -= need.get("accelerators", 0)
                n["scratch_free_gb"] -= req["data"].get("scratch_gb", 0)
                mark = f"dedicated:{req['tenant_id']}" if req["isolation"] == "dedicated_node" else req["tenant_id"]
                n["tenants"] = sorted({*n["tenants"], mark})
                snap["headroom"]["electrical"][n["circuit"]]["used_w"] += need["power_w"]
                snap["headroom"]["thermal"][n["cooling"]]["used_w"] += need["power_w"]
        return snap
