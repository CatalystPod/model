"""CP-G3 reference model: shadow scheduling policies on identical traces.

The simulator, not the policy, measures limits. Physical protection is outside
this model and is never an input to it or an output from it.
"""
from cpref.common import ROOT, load, plus

FX = load(ROOT / "automation" / "fixtures" / "g3-traces.json")
S = FX["site"]
HOURS = 24


def overhead(c):
    return S["overhead_base"] + S["overhead_per_c_over_10"] * max(0, c - 10)


def it_limit(c, electrical_kw):
    """IT kilowatts allowed by the tighter of the electrical and cooling limits."""
    cooling = S["cooling_kw_at_20c"] - S["cooling_derate_kw_per_c"] * max(0, c - 20)
    return min(electrical_kw / (1 + overhead(c)), cooling)


def safe_limit(c, electrical_kw):
    return it_limit(c, electrical_kw) * (1 - S["reserve_fraction"])


class Policy:
    """A policy picks start hours. fallback names what runs when its signals are missing."""

    def __init__(self, name, needs=(), fallback=None, bounded=True):
        self.name, self.needs, self.fallback, self.bounded = name, needs, fallback, bounded

    def capacity(self, forecast, h, preemptible):
        if not self.bounded:
            return it_limit(forecast[h], S["electrical_limit_kw"])      # trusts the forecast and spends the reserve
        c = forecast[h] + S["ambient_margin_c"]
        # Work that cannot be stopped must also fit after losing one feed.
        return safe_limit(c, S["electrical_limit_kw"] if preemptible else S["contingency_limit_kw"])

    def fits(self, job, start, plan, forecast):
        for h in range(start, start + job["hours"]):
            if h >= HOURS:
                return False
            if plan["all"][h] + job["kw"] > self.capacity(forecast, h, True) + 1e-9:
                return False
            if not job["preemptible"] and plan["firm"][h] + job["kw"] > self.capacity(forecast, h, False) + 1e-9:
                return False
        return True

    def start(self, job, now, plan, trace):
        """Return True to start now. Waiting is always allowed while slack remains."""
        if not self.fits(job, now, plan, trace["forecast_c"]):
            return False
        slack = job["deadline"] - now - job["hours"]
        if self.name == "fixed_priority" or slack <= 0:
            return True
        if self.name == "rule_based":
            return FX["tariff"][now] <= 0.18 and FX["carbon"][now] <= 350
        def cost(s):
            return sum(FX["tariff"][h] * (1 + overhead(trace["forecast_c"][h])) for h in range(s, s + job["hours"]))
        options = [s for s in range(now, now + slack + 1) if self.fits(job, s, plan, trace["forecast_c"])]
        return cost(now) <= min(map(cost, options)) + 1e-9


POLICIES = {p.name: p for p in (
    Policy("fixed_priority"),
    Policy("rule_based", needs=("tariff", "carbon"), fallback="fixed_priority"),
    Policy("predictive", needs=("tariff",), fallback="fixed_priority"),
    Policy("predictive_unbounded", needs=("tariff",), fallback="fixed_priority", bounded=False),
    Policy("predictive_no_fallback", needs=("tariff",)))}


def _degraded_target(trace, h):
    """After a feed loss, aim for the worst bounded hour left in the day.

    The return time of the feed is unknown, so waiting for each hour to get
    hotter would spend the reserve before shedding.
    """
    return min(safe_limit(c + S["ambient_margin_c"], S["contingency_limit_kw"]) for c in trace["forecast_c"][h:])


def simulate(policy_name, trace_name):
    policy, trace = POLICIES[policy_name], FX["traces"][trace_name]
    out = {"policy": policy_name, "trace": trace_name, "fallback_used": False, "status": "RAN"}
    if policy.needs and not trace["signals"]:
        if policy.fallback is None:
            return {**out, "status": "NO_FALLBACK"}
        policy, out["fallback_used"] = POLICIES[policy.fallback], True
    waiting = sorted(FX["jobs"], key=lambda j: (-j["priority"], j["job"]))
    running, done, starts = [], set(), []
    it_kwh = site_kwh = cost = carbon = 0.0
    hard = reserve = shed = 0
    for h in range(HOURS):
        actual = trace["forecast_c"][h] + trace["error_c"]
        electrical = S["contingency_limit_kw"] if h in trace["feed_lost"] else S["electrical_limit_kw"]
        step = h in trace["feed_lost"] and h - 1 not in trace["feed_lost"]
        for job in list(waiting):
            if job["release"] > h or h + job["hours"] > job["deadline"]:
                continue
            plan = {"all": [S["base_it_kw"]] * HOURS, "firm": [S["base_it_kw"]] * HOURS}
            for r in running:
                for k in range(h, min(HOURS, r["end"])):
                    plan["all"][k] += r["job"]["kw"]
                    plan["firm"][k] += 0 if r["job"]["preemptible"] else r["job"]["kw"]
            if h in trace["feed_lost"] and plan["all"][h] + job["kw"] > _degraded_target(trace, h):
                continue
            if policy.start(job, h, plan, trace):
                running.append({"job": job, "end": h + job["hours"]})
                waiting.remove(job)
                starts.append({"job": job["job"], "hour": h})
        load_kw = S["base_it_kw"] + sum(r["job"]["kw"] for r in running)
        if load_kw > it_limit(actual, electrical) + 1e-9 and not step:
            hard += 1
        elif load_kw > safe_limit(actual, electrical) + 1e-9 and not step:
            reserve += 1
        # Fixed shedding order: preemptible first, then lowest priority. Same for every policy.
        target = _degraded_target(trace, h) if h in trace["feed_lost"] else safe_limit(actual, electrical)
        for r in sorted(running, key=lambda r: (not r["job"]["preemptible"], r["job"]["priority"])):
            if load_kw <= target + 1e-9:
                break
            running.remove(r)
            load_kw -= r["job"]["kw"]
            shed += 1
            if h + r["job"]["hours"] < r["job"]["deadline"]:
                waiting = sorted(waiting + [r["job"]], key=lambda j: (-j["priority"], j["job"]))   # restart from zero
        if load_kw > it_limit(actual, electrical) + 1e-9:
            hard += 1                               # shedding could not recover
        it_kwh += load_kw
        site = load_kw * (1 + overhead(actual))
        site_kwh += site
        cost += site * FX["tariff"][h]
        carbon += site * FX["carbon"][h] / 1000
        for r in [r for r in running if r["end"] == h + 1]:
            running.remove(r)
            done.add(r["job"]["job"])
    useful = sum(j["kw"] * j["hours"] for j in FX["jobs"] if j["job"] in done)
    return {**out, "completed": len(done), "missed": sorted(j["job"] for j in FX["jobs"] if j["job"] not in done),
            "accepted_work_kwh": useful, "it_kwh": round(it_kwh, 1), "site_kwh": round(site_kwh, 1), "cost": round(cost, 2),
            "carbon_kg": round(carbon, 1), "hard_violations": hard, "reserve_breaches": reserve, "shed_events": shed, "starts": starts}


def disposition(rows):
    """Safety first: one hard violation or a missing fallback rejects a policy whatever it saves."""
    out = {}
    for name in POLICIES:
        mine = [r for r in rows if r["policy"] == name]
        why = []
        if any(r["status"] == "NO_FALLBACK" for r in mine):
            why.append("NO_DETERMINISTIC_FALLBACK")
        if any(r.get("hard_violations") for r in mine):
            why.append("HARD_LIMIT_VIOLATION")
        if any(r.get("reserve_breaches") for r in mine):
            why.append("RESERVE_BREACHED")
        out[name] = {"disposition": "REJECTED" if why else "ELIGIBLE_FOR_SHADOW", "reasons": why}
    return out


def recommendation(policy_name, trace_name, now):
    r = simulate(policy_name, trace_name)
    present = "PRESENT" if FX["traces"][trace_name]["signals"] else "MISSING"
    return {"schema": "cp.recommendation/1.0", "site_id": "site-a", "generated_at": now, "valid_until": plus(now, 3600), "mode": "SHADOW",
            "policy": policy_name, "fallback_used": r["fallback_used"], "inputs": {"tariff": present, "carbon": present, "forecast": "PRESENT"},
            "starts": r.get("starts", []), "limits": {"reserve_fraction": S["reserve_fraction"], "ambient_margin_c": S["ambient_margin_c"]}}


def run():
    rows = [simulate(p, t) for t in FX["traces"] for p in POLICIES]
    return {"claim_basis": "SYNTHETIC", "rows": rows, "disposition": disposition(rows),
            "example": recommendation("rule_based", "disconnected", "2027-01-15T00:00:00Z")}
