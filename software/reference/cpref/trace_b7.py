"""Deterministic network and storage budgets for CP-B7."""
from .capacity import admit_write, link_budget, rebuild, shared_elements, storage_budget, survivors
from .common import ROOT, load

FX = load(ROOT / "software" / "fixtures" / "b7-topology.json")


def run():
    s, leaf, wan = FX["storage"], FX["leaf"], FX["wan"]
    budget = storage_budget(s["nodes"], s["disks"], s["disk_tb"], s["replication"], s["fill_limit"])
    leaves = {k: link_budget(leaf["capacity_gbps"], leaf["max_utilisation"], leaf[k])
              for k in ("normal", "burst_during_rebuild", "one_leaf_lost_during_rebuild")}
    def ask(tb, state, rebuilding):
        return admit_write(s["stored_logical_tb"], tb, budget["usable_tb"], rebuilding, s["rebuild_throttle_gbps"],
                           leaves[state]["spare_gbps"], s["request_gbps"])
    return {
        "shared_elements": shared_elements(FX["paths"]),
        "after_duct_north_cut": survivors(FX["paths"], "duct-north"),
        "after_leaf_1_loss": survivors(FX["paths"], "leaf-1"),
        "storage": budget,
        "rebuild": rebuild(s["stored_logical_tb"], s["replication"], s["nodes"], s["rebuild_throttle_gbps"]),
        "leaf": leaves,
        "wan": {k: link_budget(wan["capacity_gbps"], wan["max_utilisation"], wan[k]) for k in ("both_up", "one_uplink_lost")},
        "admission": {"normal_no_rebuild": ask(s["request_tb"], "normal", False),
                      "burst_during_rebuild": ask(s["request_tb"], "burst_during_rebuild", True),
                      "over_usable_capacity": ask(s["large_request_tb"], "normal", False)}}
