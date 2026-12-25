"""CP-D1: IT load and heat. kW (real), kVA (apparent) and kWh (energy) are separate outputs."""
from . import geometry as g
BTUH_PER_W = 3.412142

# Module cases: rack schedules as {unit: count}. Racks per module follow the C1 transverse layout.
CASES = {
    "cpu": dict(racks=6, schedule={"cpu2u": 12, "cpu1u": 6, "switch": 1}, extra=({"jbod": 4, "switch": 1},) * 1, enclosure="c40hc"),
    "gpu_air": dict(racks=4, schedule={"dgxh200": 2}, extra=({"cpu2u": 4, "jbod": 1, "switch": 4},), enclosure="c40hc"),
    "gpu_liquid": dict(racks=1, schedule="gb200", extra=({"cpu2u": 4, "jbod": 1, "switch": 4},), enclosure="purpose"),
}

def unit_w(i, unit, basis):
    return i(f"{unit}.max_w" if basis == "max" else f"{unit}.typ_w")

def rack_kw(i, sched, basis="max"):
    if sched == "gb200":
        return i("gb200.rack_kw") * (1 if basis == "max" else 0.75)  # 0.75 is an assumed average utilization
    return sum(n * unit_w(i, u, basis) for u, n in sched.items()) / 1000

def rack_mass(i, sched):
    if sched == "gb200": return i("gb200.mass")
    return i("rack.mass") + i("rack.acc_mass") + sum(n * i(f"{u}.mass") for u, n in sched.items())

def rack_u(i, sched):
    return None if sched == "gb200" else sum(n * i(f"{u}.u") for u, n in sched.items())

ACCEL = {"dgxh200", "dgxb200"}

def accel_kw(i, sched):
    """Synchronous accelerator share of a rack. Training steps coincide, so it gets no diversity credit."""
    if sched == "gb200": return i("gb200.rack_kw")
    return sum(n * unit_w(i, u, "max") for u, n in sched.items() if u in ACCEL) / 1000

def module(i, case):
    c = CASES[case]
    racks = [c["schedule"]] * c["racks"] + list(c["extra"])
    conn = sum(rack_kw(i, r) for r in racks)
    acc = sum(accel_kw(i, r) for r in racks)
    peak = acc + (conn - acc) * i("load.diversity")
    avg = sum(rack_kw(i, r, "typ") for r in racks)
    avg = min(avg, peak)
    return dict(case=case, racks=len(racks), connected_kw=conn, peak_kw=peak, avg_kw=avg, peak_kva=peak / i("load.pf"),
                annual_kwh=avg * 8760, accel_kw=acc, liquid_rack_kw=i("gb200.rack_kw") if case == "gpu_liquid" else 0.0, aux_kw=peak * i("load.aux_frac"), heat_kw=peak * (1 + i("load.aux_frac")),
                max_rack_kw=max(rack_kw(i, r) for r in racks), it_mass_kg=sum(rack_mass(i, r) for r in racks),
                max_rack_mass_kg=max(rack_mass(i, r) for r in racks),
                transient_kw=conn + (i("gb200.peak_kw") - i("gb200.rack_kw") if case == "gpu_liquid" else 0),
                transient_known=False)

def uncertainty(i, case):
    """Bounding low and high module peak: all unit inputs and diversity moved together."""
    units = set().union(*[set(r) for r in [CASES[case]["schedule"], *CASES[case]["extra"]] if r != "gb200"])
    keys = [f"{u}.max_w" for u in units] + [f"{u}.typ_w" for u in units] + ["load.diversity"] + (["gb200.rack_kw"] if case == "gpu_liquid" else [])
    lo, hi = module(i.at(low=keys), case), module(i.at(high=keys), case)
    return dict(peak_kw=(lo["peak_kw"], hi["peak_kw"]), avg_kw=(lo["avg_kw"], hi["avg_kw"]))

def psu_double_count(i, unit="dgxh200", psus=6, psu_w=3300):
    """Shows why installed PSU capacity is not load."""
    return dict(installed_kw=psus * psu_w / 1000, manufacturer_max_kw=i(f"{unit}.max_w") / 1000, overstatement=psus * psu_w / i(f"{unit}.max_w"))

def historic(racks=22, rack_u=42, reserve_u=0, w_per_u=None):
    """Rack-count arithmetic. W per U is a caller input: the historic value is not in public evidence (#1)."""
    u = racks * (rack_u - reserve_u)
    return dict(total_u=u, kw=None if w_per_u is None else u * w_per_u / 1000)

def btuh(kw): return kw * 1000 * BTUH_PER_W

def air_rise(i, kw, cfm):
    """Air temperature rise in K for a published airflow."""
    return kw * 1000 / (cfm * 0.000471947 * i("air.rho") * i("air.cp"))
