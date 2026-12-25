"""CP-G2 reference model: rule and trend diagnosis on the same synthetic episodes.

Residuals are expressed as a fraction of the functional limit, so 1.0 means the
limit is reached. Results describe the generator below. They are not field performance.
"""
import math
import random
from statistics import median

from cpref.common import ROOT, load, plus

P = load(ROOT / "automation" / "fixtures" / "g2-params.json")
POSITIVE = ("positive", "positive_abrupt")
BENIGN = ("benign_context", "benign_transient", "benign_cycle", "benign_shift")
MISSING = ("missing", "missing_intermittent")
T0 = "2027-01-01T00:00:00Z"


def episode(family, kind, seed):
    """kind is one of POSITIVE, BENIGN or MISSING below."""
    rng = random.Random(f"{family}/{kind}/{seed}")
    f, n = P["families"][family], P["hours"]
    limit_h = rng.uniform(150, 230) if kind in POSITIVE else None
    ramp_h = rng.uniform(60, 130) if kind == "positive" else 12
    start_h = limit_h - ramp_h if limit_h else None
    shift = rng.uniform(0.4, 0.6)
    step_h, bump_h = rng.randrange(80, 200), rng.randrange(80, 200)
    rows = []
    for h in range(n):
        context = 0.8 if kind == "benign_context" and h >= step_h else 1.0
        degradation = max(0.0, (h - start_h) / (limit_h - start_h)) if limit_h else 0.0
        if kind == "benign_transient" and bump_h <= h < bump_h + 3:
            degradation = 0.9
        if kind == "benign_cycle":
            degradation = 0.3 * math.sin(2 * math.pi * h / 24)
        if kind == "benign_shift":                   # settles at a harmless new level, for example after service
            degradation = shift * min(1.0, max(0.0, (h - step_h) / 24))
        measured = _forward(family, degradation + rng.gauss(0, f["noise"]), context)
        lost = h >= 60 and (kind == "missing" or (kind == "missing_intermittent" and rng.random() < 0.5))
        rows.append({"h": h, "measure": measured, "context": None if lost else context})
    return {"family": family, "kind": kind, "seed": seed, "limit_h": limit_h, "rows": rows}


def _forward(family, r, context):
    if family == "pump_degradation":
        return context * (1 - 0.10 * r)              # flow follows speed; limit is a 10 percent loss
    if family == "sensor_drift":
        return 20 + 5 * (1 - context) + 1.0 * r      # limit is 1 Cel away from the peer
    return context ** 2 * (1 + 0.30 * r)             # pressure drop follows speed squared; limit is +30 percent


def residual(family, row):
    """Remove the explained part. None when the explanation is missing."""
    m, c = row["measure"], row["context"]
    if m is None or c is None:
        return None
    if family == "pump_degradation":
        return (1 - m / c) / 0.10
    if family == "sensor_drift":
        return m - (20 + 5 * (1 - c))                # the peer sees the same load change
    return (m / c ** 2 - 1) / 0.30


def _usable(ep, now_h, window_h):
    rows = ep["rows"][max(0, now_h - window_h):now_h]
    pts = [(r["h"], residual(ep["family"], r)) for r in rows]
    pts = [(h, v) for h, v in pts if v is not None]
    return pts, len(pts) / window_h


def rule(ep, now_h):
    pts, cover = _usable(ep, now_h, P["rule"]["window_h"])
    if cover < P["min_coverage"]:
        return {"result": "ABSTAIN", "reasons": ["EVIDENCE_COVERAGE"], "coverage": cover}
    level = median(v for _, v in pts)
    hit = level >= P["rule"]["threshold"]
    return {"result": "SUSPECTED" if hit else "NOT_SUSPECTED", "reasons": ["LEVEL_OVER_THRESHOLD"] if hit else [],
            "coverage": cover, "score": level, "level": level, "forecast": None}


def predictive(ep, now_h):
    """Least-squares line with an interval that covers slope and level error."""
    q = P["predictive"]
    pts, cover = _usable(ep, now_h, q["window_h"])
    if cover < P["min_coverage"]:
        return {"result": "ABSTAIN", "reasons": ["EVIDENCE_COVERAGE"], "coverage": cover}
    n = len(pts)
    mx, my = sum(h for h, _ in pts) / n, sum(v for _, v in pts) / n
    sxx = sum((h - mx) ** 2 for h, _ in pts)
    slope = sum((h - mx) * (v - my) for h, v in pts) / sxx
    s2 = sum((v - my - slope * (h - mx)) ** 2 for h, v in pts) / (n - 2)
    at = now_h + q["horizon_h"]
    half = q["z"] * math.sqrt(s2 * (1 / n + (at - mx) ** 2 / sxx))
    projected = my + slope * (at - mx)
    hit = projected - half >= 1.0
    level = my + slope * (now_h - mx)
    se = math.sqrt(s2 / sxx)
    def hours(k):
        return round((1.0 - level) / k, 1) if k > 0 and level < 1 else (0.0 if level >= 1 else None)
    return {"result": "SUSPECTED" if hit else "NOT_SUSPECTED", "reasons": ["TREND_REACHES_LIMIT"] if hit else [],
            "coverage": cover, "score": projected, "level": level, "forecast": [hours(slope + q["z"] * se), hours(slope - q["z"] * se)]}


METHODS = {"rule": rule, "predictive": predictive}


def replay(ep, method):
    """Evaluate on schedule and stop at the first alert, as an open incident would."""
    evals = abstained = 0
    for h in range(P["first_eval_h"], P["hours"] + 1, P["eval_every_h"]):
        got = METHODS[method](ep, h)
        evals += 1
        abstained += got["result"] == "ABSTAIN"
        if got["result"] == "SUSPECTED":
            return {"alert_h": h, "evals": evals, "abstained": abstained}
    return {"alert_h": None, "evals": evals, "abstained": abstained}


def evaluate(method, seeds, family=None):
    families = [family] if family else list(P["families"])
    tp = fn = fp = false_days = 0
    leads, abst = [], {k: [] for k in MISSING}
    by_kind = {k: 0 for k in POSITIVE + BENIGN + MISSING}
    for fam in families:
        for seed in range(*seeds):
            for kind in POSITIVE:
                ep = episode(fam, kind, seed)
                r = replay(ep, method)
                if r["alert_h"] is not None and r["alert_h"] <= ep["limit_h"]:
                    tp += 1
                    leads.append(ep["limit_h"] - r["alert_h"])
                else:
                    fn += 1                          # an alert after the limit is a miss
                by_kind[kind] += r["alert_h"] is not None and r["alert_h"] <= ep["limit_h"]
            for kind in BENIGN:
                r = replay(episode(fam, kind, seed), method)
                fp += r["alert_h"] is not None
                by_kind[kind] += r["alert_h"] is not None
                false_days += ((r["alert_h"] or P["hours"]) - P["first_eval_h"]) / 24
            for kind in MISSING:
                r = replay(episode(fam, kind, seed), method)
                abst[kind].append(r["abstained"] / r["evals"])
                by_kind[kind] += r["alert_h"] is not None
    return {"tp": tp, "fn": fn, "fp": fp, "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall": round(tp / (tp + fn), 3), "false_alerts_per_asset_day": round(fp / false_days, 4),
            "median_lead_h": round(median(leads), 1) if leads else None,
            "alerts_by_kind": by_kind, "episodes_per_kind": len(families) * (seeds[1] - seeds[0]),
            "abstention_rate": {k: round(sum(v) / len(v), 3) for k, v in abst.items()}}


def against_targets(m):
    t = P["proposed_targets"]
    return {"precision": m["precision"] is not None and m["precision"] >= t["precision"], "recall": m["recall"] >= t["recall"],
            "false_alerts_per_asset_day": m["false_alerts_per_asset_day"] <= t["false_alerts_per_asset_day"],
            "median_lead_h": m["median_lead_h"] is not None and m["median_lead_h"] >= t["median_lead_h"]}


def record(ep, method, now_h, asset_id="asset-synthetic", identity_epoch=1, sequence=1):
    got = METHODS[method](ep, now_h)
    window = P["rule" if method == "rule" else "predictive"]["window_h"]
    f = P["families"][ep["family"]]
    known = got["result"] != "ABSTAIN"
    return {"schema": "cp.diagnosis/1.0", "diagnosis_id": f"diag-{sequence:04d}", "site_id": "site-a", "asset_id": asset_id,
            "identity_epoch": identity_epoch, "family": ep["family"], "method": method, "result": got["result"], "reasons": got["reasons"],
            "score": round(got["score"], 3) if known else None, "limit_fraction": round(got["level"], 3) if known else None,
            "forecast_h_to_limit": got.get("forecast"),
            "evidence": [{"signal": f["measure"], "coverage": round(got["coverage"], 3)}, {"signal": f["context"], "coverage": round(got["coverage"], 3)}],
            "window": {"from": plus(T0, (now_h - window) * 3600), "to": plus(T0, now_h * 3600)}, "claim_basis": "SYNTHETIC",
            "created_at": plus(T0, now_h * 3600)}


def examples():
    out = []
    for fam in P["families"]:
        for kind in ("positive", "benign_context", "missing"):
            for method in METHODS:
                ep = episode(fam, kind, 31)
                now = int(ep["limit_h"]) - 12 if ep["limit_h"] else 216
                r = record(ep, method, now)
                out.append({"family": fam, "example": kind, "method": method, "result": r["result"], "reasons": r["reasons"],
                            "limit_fraction": r["limit_fraction"], "forecast_h_to_limit": r["forecast_h_to_limit"]})
    return out


def run():
    held = {m: evaluate(m, P["held_out_seeds"]) for m in METHODS}
    return {"claim_basis": "SYNTHETIC", "targets": P["proposed_targets"],
            "development": {m: evaluate(m, P["development_seeds"]) for m in METHODS}, "held_out": held,
            "held_out_by_family": {f: {m: evaluate(m, P["held_out_seeds"], f) for m in METHODS} for f in P["families"]},
            "held_out_meets_targets": {m: against_targets(held[m]) for m in METHODS}, "examples": examples()}
