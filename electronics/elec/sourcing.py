"""CP-F1: gates that a make/buy proposal must pass. Gates come before cost."""
import math

ROUTES = ("buy", "integrate", "outsourced_custom", "internal")
REQUIRED = ("id", "name", "route", "candidate_or_gap", "input_envelope", "output_envelope", "environment", "mounting", "software_dependency", "failure_mode",
            "protective_function", "approvals", "test_evidence", "trust_owner", "service_path")


def check(item):
    out = [f"MISSING_{k.upper()}" for k in REQUIRED if item.get(k) in (None, "", [], {})]
    custom = item.get("route") in ("outsourced_custom", "internal")
    if item.get("route") not in ROUTES:
        out.append("UNKNOWN_ROUTE")
    if custom and item.get("protective_function") != "none" and not item.get("qualification_case"):
        out.append("CUSTOM_PROTECTION_REJECTED")
    if custom:
        j = item.get("justification") or {}
        if not all(j.get(k) for k in ("metric", "threshold", "measurement_method", "bought_part_result")):
            out.append("NO_MEASURABLE_JUSTIFICATION")
    return out


def break_even(nre, unit_buy, unit_custom, support_per_year, years):
    """Units needed over `years` before custom costs less. None when it never does."""
    saving = unit_buy - unit_custom
    return None if saving <= 0 else math.ceil((nre + support_per_year * years) / saving)
