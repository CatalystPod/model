"""Deterministic recovery walks for CP-B6."""
from .common import ROOT, load
from .recovery import broker_loss, closure, index, release, restore_plan, violations

CATALOG = load(ROOT / "software" / "fixtures" / "b6-catalog.json")
V1 = {"version": "1.4.0", "schema": 7, "reads_schema": [7, 8], "signature_valid": True}
V2 = {"version": "1.5.0", "schema": 8, "reads_schema": [7, 8], "signature_valid": True}


def run():
    services = index(CATALOG)
    def walk(candidate, healthy):
        now, log = release(V1, candidate, healthy)
        return {"running": now["version"], "schema": now["schema"], "log": log}
    return {
        "catalog_violations": violations(CATALOG),
        "restore": restore_plan(CATALOG),
        "never_need_cloud_login": sorted(n for n, s in services.items() if s["location"] == "SITE" and "cloud-login" not in closure(services, n)),
        "releases": {"healthy": walk(V2, 20), "never_healthy": walk(V2, None), "bad_signature": walk(dict(V2, signature_valid=False), 20),
                     "destructive_migration": walk(dict(V2, schema=9, reads_schema=[7, 9]), 20)},
        "broker_loss": [broker_loss(1000, 600, 40, "broker"), broker_loss(1000, 600, 40, "receiver")]}
