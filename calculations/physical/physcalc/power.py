"""CP-D2/D4: conceptual one-line budgets and study screening. No ratings, no settings."""
import math

TOPOLOGIES = {
    "A: single path AC, N UPS": dict(chain=("eff.xfmr", "eff.ups", "eff.dist"), paths=1, ups_modules=1, ups_needed=1),
    "B: single path AC, N+1 UPS, wrap bypass": dict(chain=("eff.xfmr", "eff.ups", "eff.dist"), paths=1, ups_modules=3, ups_needed=2),
    "C: dual path AC (2N) A/B": dict(chain=("eff.xfmr", "eff.ups", "eff.dist"), paths=2, ups_modules=2, ups_needed=1),
    "D: central rectifier, rack DC, battery on DC bus": dict(chain=("eff.xfmr", "eff.rect", "eff.busdc"), paths=2, ups_modules=2, ups_needed=1),
}
STATES = ("normal", "maintenance", "one_feed_loss")
MECH_FRAC = 0.25  # cooling plant electrical allowance over IT, replaced per case by cooling.annual

def eff(i, topo, bypass=False):
    e = 1.0
    for k in TOPOLOGIES[topo]["chain"]:
        e *= 1.0 if (bypass and k == "eff.ups") else i(k)
    return e

def amps(kva, v): return kva * 1000 / (math.sqrt(3) * v)

def harmonic_rms(thd): return math.sqrt(1 + thd * thd)

def budget(i, topo, it_kw, mech_kw=None, state="normal"):
    """Per-path loading. IT is measured at rack input; mechanical load bypasses the UPS."""
    t = TOPOLOGIES[topo]; mech = it_kw * MECH_FRAC if mech_kw is None else mech_kw
    paths_live, protected = t["paths"], True
    if state == "one_feed_loss": paths_live -= 1
    if state == "maintenance":
        if t["paths"] == 2: paths_live -= 1
        elif t["ups_modules"] == t["ups_needed"]: protected = False   # on raw utility through bypass
    served = paths_live > 0
    out = dict(topology=topo, state=state, served=served, ups_protected=protected and served, paths=paths_live)
    if not served:
        return out | dict(ride_through="battery only", utility_kw=0.0, utility_kva=0.0, path_kw=0.0, path_amps=0.0, required_ampacity=0.0, losses_kw=0.0)
    e = eff(i, topo, bypass=not protected)
    util_kw = it_kw / e + mech / i("eff.xfmr")
    path_kw = it_kw / i("eff.dist" if "eff.dist" in t["chain"] else "eff.busdc") / paths_live
    kva = path_kw / i("load.pf")
    a = amps(kva, i("elec.v")) * harmonic_rms(i("elec.thd"))
    # Any path must carry the whole IT load when the other is out, so size on one path.
    size = a * paths_live
    return out | dict(ride_through="ups", utility_kw=util_kw, utility_kva=util_kw / i("load.pf"), path_kw=path_kw, path_amps=a,
                      required_ampacity=size / i("elec.derate"), losses_kw=util_kw - it_kw - mech)

METERS = [("M1", "Utility service entrance", "Utility / site electrical owner", "revenue energy, demand, PF"), ("M2", "Transformer secondary", "Site electrical owner", "losses, THD"),
          ("M3", "UPS input", "Facility operator", "charging and losses"), ("M4", "UPS output", "Facility operator", "critical load"),
          ("M5", "Generator output", "Facility operator", "test and outage energy"), ("M6", "Mechanical board", "Facility operator", "PUE numerator split"),
          ("M7", "Rack PDU input, per feed", "IT operations", "PUE denominator (IT boundary)"), ("M8", "PV and storage inverter", "Microgrid owner", "export block evidence")]
PROTECTION = [("P1", "Utility intake device", "Utility"), ("P2", "Main switchboard incomer", "Licensed electrical engineer of record"), ("P3", "UPS input, output and bypass", "UPS supplier with engineer of record"),
              ("P4", "Battery string protection and disconnect", "Battery supplier with fire reviewer"), ("P5", "Generator breaker and transfer interlock", "Generator supplier with engineer of record"),
              ("P6", "Busway and tap-off units", "Engineer of record"), ("P7", "Rack PDU branch", "PDU supplier, IT operations"), ("P8", "Residual-current and earth bonding", "Engineer of record")]
MISSING_UTILITY = ["maximum and minimum fault level at the point of connection", "X/R ratio", "supply voltage and tolerance", "earthing arrangement", "background harmonics and flicker", "outage frequency and duration history", "available capacity and connection date", "utility protection grading limits", "export and islanding rules"]

def final_rating_allowed(provided):
    gaps = [m for m in MISSING_UTILITY if m not in provided]
    return dict(allowed=not gaps, gaps=gaps)

MODES = ("utility", "bypass", "generator", "battery")
STUDIES = {"maximum fault": ["utility maximum fault level", "transformer impedance", "cable schedule"], "minimum fault": ["utility minimum fault level", "source fault behaviour", "cable schedule"],
           "selectivity": ["device curves", "source fault behaviour"], "arc hazard": ["clearing times", "working distances"], "touch potential": ["earthing arrangement", "loop impedance"],
           "bonding": ["bonding layout", "soil resistivity"], "surge and lightning": ["lightning density", "surge device data"], "harmonic distortion": ["load spectra", "background harmonics"], "thermal limits": ["cable grouping", "ambient profile"]}
OWNERS = {"utility maximum fault level": "Utility", "utility minimum fault level": "Utility", "background harmonics": "Utility", "earthing arrangement": "Utility and engineer of record",
          "transformer impedance": "Transformer supplier", "device curves": "Switchgear supplier", "clearing times": "Engineer of record", "working distances": "Engineer of record", "cable schedule": "Electrical designer",
          "loop impedance": "Electrical designer", "bonding layout": "Electrical designer", "soil resistivity": "Site investigation", "lightning density": "Site investigation", "surge device data": "Surge device supplier",
          "load spectra": "IT and UPS suppliers", "cable grouping": "Electrical designer", "ambient profile": "Thermal engineer"}
SOURCE_BEHAVIOUR = {"utility": "Utility", "bypass": "UPS supplier", "generator": "Generator supplier", "battery": "UPS supplier"}

def study_matrix():
    rows = []
    for s, needs in STUDIES.items():
        for m in MODES:
            rows.append(dict(study=s, mode=m, missing=[(n, SOURCE_BEHAVIOUR[m] if n == "source fault behaviour" else OWNERS[n]) for n in needs], status="blocked"))
    return rows

def bolted_fault_ka(sn_kva, uk_pct, v=400):
    """Transformer-limited symmetrical fault with an infinite upstream source. Upper screening value only."""
    return sn_kva / (math.sqrt(3) * v) * 100 / uk_pct

def clears_by_overcurrent(source_limit_xin, trip_xin):
    """Gap screen: a source that cannot exceed the trip multiple cannot clear the fault by overcurrent."""
    if source_limit_xin is None or trip_xin is None: return dict(status="unknown", release=False)
    ok = source_limit_xin > trip_xin
    return dict(status="clears" if ok else "gap", release=ok)
