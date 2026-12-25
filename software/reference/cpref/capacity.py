"""CP-B7 reference model: shared conduits, link budgets, storage and rebuild."""


def shared_elements(paths):
    """For each service, physical elements common to every path that claims to be redundant."""
    out = {}
    for service, routes in paths.items():
        common = set(routes[0]["elements"])
        for r in routes[1:]:
            common &= set(r["elements"])
        out[service] = sorted(common) if len(routes) > 1 else ["SINGLE_PATH"]
    return out


def survivors(paths, failed):
    """Services still reachable after one element fails."""
    return {s: [r["name"] for r in routes if failed not in r["elements"]] for s, routes in paths.items()}


def storage_budget(nodes, disks, disk_tb, replication, fill_limit, spare_nodes=1):
    raw = nodes * disks * disk_tb
    usable = (nodes - spare_nodes) * disks * disk_tb / replication * fill_limit
    return {"raw_tb": round(raw, 2), "usable_tb": round(usable, 2),
            "physical_at_limit_tb": round(usable * replication, 2)}


def rebuild(stored_logical_tb, replication, nodes, throttle_gbps):
    """Time to recreate one lost node's data at a fixed throttle."""
    lost_tb = stored_logical_tb * replication / nodes
    return {"data_tb": round(lost_tb, 2), "hours": round(lost_tb * 8000 / throttle_gbps / 3600, 2)}


def link_budget(capacity_gbps, max_utilisation, demands):
    """Guaranteed classes are served first, in order. What is left bounds the elastic classes."""
    left = capacity_gbps * max_utilisation
    out, short = {}, []
    for name, gbps, guaranteed in demands:
        given = min(gbps, left)
        out[name] = round(given, 3)
        left -= given
        if guaranteed and given < gbps - 1e-9:
            short.append(name)
    return {"granted_gbps": out, "spare_gbps": round(left, 3), "guarantee_broken": short}


def admit_write(used_tb, request_tb, usable_tb, rebuilding, rebuild_reserve_gbps, spare_gbps, request_gbps):
    """Reserve is never lent. Exhaustion defers new work and leaves running work alone."""
    reasons = []
    if used_tb + request_tb > usable_tb:
        reasons.append("STORAGE_RESERVE_EXHAUSTED")
    if request_gbps > spare_gbps - (0 if rebuilding else rebuild_reserve_gbps) + 1e-9:
        reasons.append("LINK_RESERVE_EXHAUSTED")
    return {"decision": "DEFER" if reasons else "ADMIT", "reasons": reasons}
