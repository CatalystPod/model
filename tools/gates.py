"""Decision gates. Each returns (decision, reasons). A gate can only refuse or allow review; it never approves."""


def workload_gate(card):
    """A workload without a quality or demand threshold, or without demand evidence, cannot justify a pilot."""
    reasons = []
    for field in ("buyer_role", "baseline", "pass_rule"):
        if not card.get(field):
            reasons.append(f"no {field}")
    env = card.get("envelope", {})
    for field in ("quality_floor", "demand_threshold", "latency", "availability", "privacy_boundary"):
        if env.get(field) in (None, {}, ""):
            reasons.append(f"no {field}")
    if card.get("demand_evidence") in (None, "none"):
        reasons.append("demand threshold has no evidence")
    if card.get("quality_evidence") in (None, "none"):
        reasons.append("quality floor has not been measured")
    return ("not eligible" if reasons else "eligible for pilot review"), reasons


SITE_BLOCKERS = ("access_route", "fault_level_data", "fire_authority_review", "geotechnical_report", "flood_assessment",
                 "utility_capacity_letter", "land_and_consent", "diverse_carrier_routes")


def site_gate(site):
    """Only 'accepted' evidence releases a site. Missing, assumed or failed evidence blocks it."""
    reasons = [f"{k}: {site['evidence'].get(k, 'missing')}" for k in SITE_BLOCKERS
               if site["evidence"].get(k) != "accepted"]
    if not site.get("independent_reviewer"):
        reasons.append("no independent reviewer")
    return ("blocked" if reasons else "ready for release review"), reasons


def prototype_gate(package):
    reasons = []
    for row in package["interfaces"]:
        if not row.get("owner_role"):
            reasons.append(f"{row['id']}: no owner")
        if row.get("state") != "agreed":
            reasons.append(f"{row['id']}: {row.get('state', 'unknown')}")
    for b in package["budgets"]:
        for case, (demand, capacity) in b["cases"].items():
            if demand is None or capacity is None:
                reasons.append(f"{b['name']}, {case}: unknown")
            elif capacity - demand < b["margin"] * demand:
                reasons.append(f"{b['name']}, {case}: {capacity:g} against {demand:g} {b['unit']} "
                               f"with {b['margin']:.0%} margin")
    reasons += [f"hazard open: {h}" for h in package["open_hazards"]]
    reasons += [f"authority missing: {r}" for r, who in package["authorities"].items() if not who]
    return ("hold" if reasons else "ready for prototype review"), reasons


PILOT_FIELDS = ("observation_days", "demand_share_of_plan", "accepted_job_share", "mtbf_lower_bound_h", "maintenance_h_per_month",
                "metered_energy_kwh", "energy_model_error", "metered_water_l", "unit_cost_ratio", "unmet_site_need",
                "warranty_cost_share", "build_yield", "open_safety_events", "second_site_evidence", "independent_review")


def pilot_decision(d, limits):
    """hold = evidence incomplete; stop = no route to value; redesign = value possible, product fails; scale = all pass."""
    missing = [k for k in PILOT_FIELDS if d.get(k) is None]
    if missing:
        return "hold", [f"missing field data: {', '.join(missing)}"]
    if d["open_safety_events"]:
        return "hold", ["safety event still open"]
    if d["observation_days"] < limits["min_days"]:
        return "hold", [f"{d['observation_days']} days observed, {limits['min_days']} needed"]
    if d["demand_share_of_plan"] < limits["stop_demand_share"]:
        return "stop", ["demand did not materialize"]
    if d["unit_cost_ratio"] > limits["max_cost_ratio"] and not d["unmet_site_need"]:
        return "stop", ["costs more than outsourcing and meets no need outsourcing cannot"]
    fails = []
    for key, limit, ok in (("accepted_job_share", "min_accepted", lambda a, b: a >= b),
                           ("mtbf_lower_bound_h", "min_mtbf_h", lambda a, b: a >= b),
                           ("maintenance_h_per_month", "max_maintenance_h", lambda a, b: a <= b),
                           ("energy_model_error", "max_energy_error", lambda a, b: abs(a) <= b),
                           ("warranty_cost_share", "max_warranty", lambda a, b: a <= b),
                           ("build_yield", "min_yield", lambda a, b: a >= b)):
        if not ok(d[key], limits[limit]):
            fails.append(f"{key} {d[key]:g}, limit {limits[limit]:g}")
    if fails:
        return "redesign", fails
    if d["demand_share_of_plan"] < limits["min_demand_share"]:
        return "hold", ["demand below the scale threshold"]
    if not d["second_site_evidence"] or not d["independent_review"]:
        return "hold", ["one demonstration is not repeatability: second-site evidence and independent review needed"]
    return "scale", ["all limits met; expansion goes to human approval"]


def access_request(role, req):
    """Agent evidence access. Default deny; approvals always go to a human."""
    if req["action"] in ("approve", "release", "command", "merge"):
        return "denied", "agents never approve, release, command or merge"
    if req.get("instruction_origin") not in ("user", "assigned issue"):
        return "escalated", "instruction came from untrusted content; treated as data"
    if req["project"] not in role["projects"]:
        return "denied", "outside the assigned project"
    if req["date"] > role["expires"]:
        return "denied", "access has expired"
    if req["tool"] not in role["tools"]:
        return "denied", f"tool {req['tool']} is not on the allowlist"
    if req["rights"] == "restricted":
        return "escalated", "custodian must grant access to this record"
    if req["rights"] not in ("public", "internal-cleared"):
        return "escalated", "rights are unknown"
    return "allowed", "read recorded with source, revision and time"
