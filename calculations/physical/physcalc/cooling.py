"""CP-E1/E2: heat balance, hourly free-cooling screen, loop flow. PUE and WUE follow the stated meter boundary."""
import math
HFG = 2430e3  # J/kg near 30 C

def psat(t): return 610.94 * math.exp(17.625 * t / (t + 243.04))

def wet_bulb(tdb, rh, p):
    """Bisection on the psychrometric equation."""
    e, lo, hi = psat(tdb) * rh / 100, -40.0, tdb
    for _ in range(40):
        m = (lo + hi) / 2
        if psat(m) - 6.62e-4 * p * (tdb - m) > e: hi = m
        else: lo = m
    return (lo + hi) / 2

def dew_point(tdb, rh):
    x = math.log(max(rh, 1) / 100) + 17.625 * tdb / (243.04 + tdb)
    return 243.04 * x / (17.625 - x)

METHODS = {  # liquid capture fraction key, facility water supply target key, room method
    "contained air": dict(cap=None, note="all heat to room air, air handler with chilled or warm water coil"),
    "rear-door exchanger": dict(cap=None, door=True, note="air to water at the rack, room neutral only within the door rating"),
    "direct-to-chip": dict(cap="cap.d2c", note="cold plates plus room air for the remainder"),
    "single-phase immersion": dict(cap="cap.imm", note="tank heat to fluid, small shell loss to room"),
}

DOOR_MAX_KW = 80.0        # largest CoolLoop RDHx model in S17, at 12 C water
FACE_V_MAX = 2.5          # m/s through the rack front, planning assumption
RACK_FACE_M2 = 0.6 * 1.867  # 42U front opening

def vetoes(i, method, case, max_rack_kw):
    """(veto reasons, holds). Any veto rejects the method for that load case."""
    v, h = [], []
    vel = airflow_m3s(i, max_rack_kw) / RACK_FACE_M2
    if method == "contained air" and vel > FACE_V_MAX: v.append(f"rack face velocity {vel:.1f} m/s exceeds {FACE_V_MAX} m/s")
    if method == "rear-door exchanger" and max_rack_kw > DOOR_MAX_KW: v.append(f"{max_rack_kw:.0f} kW rack exceeds the {DOOR_MAX_KW:.0f} kW door ceiling")
    if case == "gpu_liquid" and method in ("contained air", "rear-door exchanger"): v.append("product is specified with liquid cooling for most of its heat")
    if case == "gpu_liquid" and method == "single-phase immersion": v.append("cold-plate rack is not an immersion product")
    if case == "gpu_air" and method == "direct-to-chip": v.append("DGX H200 is documented as air cooled; no OEM cold-plate variant in evidence")
    if method == "rear-door exchanger": h.append("door mass, depth and swing not retrieved")
    if method == "direct-to-chip": h.append("OEM coolant approval unresolved")
    if method == "single-phase immersion": h.append("OEM fluid approval and warranty unresolved")
    return v, h

def split(i, method, heat_kw, capable_kw=None):
    """capable_kw is the heat that liquid hardware can reach at all. Default: all of it."""
    c = METHODS[method]["cap"]
    liq = (heat_kw if capable_kw is None else min(heat_kw, capable_kw)) * i(c) if c else 0.0
    return dict(liquid_kw=liq, air_kw=heat_kw - liq)

def airflow_m3s(i, kw, dt=None): return kw * 1000 / (i("air.rho") * i("air.cp") * (dt or i("air.dt")))

def fan_kw(i, kw): return airflow_m3s(i, kw) * i("fan.kpa") / i("fan.eff")

def water_targets(i, method):
    """Facility water supply needed for (air coil, liquid loop)."""
    air = i("sup.air") - (6 if METHODS[method].get("door") else i("hx.air"))
    return dict(air=air, liquid=i("w.d2c") - i("cdu.app") if METHODS[method]["cap"] else None)

def reject(i, kw, target, tdb, twb, evaporative):
    """One hour of rejection: free when the dry or wet approach reaches target, else trimmed by a chiller."""
    if kw <= 0: return 0.0, 0.0, 0.0
    sink = twb + i("evap.app") if evaporative else tdb + i("dry.app")
    fans = kw * i("dry.fan")
    short = max(0.0, sink - target)
    comp = 0.0
    if short > 0:
        rng = 10.0  # assumed water temperature range; chiller carries only the unmet part
        frac = min(1.0, short / rng)
        tcond, tevap = max(sink, target) + 8 + 273.15, target - 3 + 273.15
        cop = max(1.5, i("chil.carnot") * tevap / max(tcond - tevap, 5))
        comp = kw * frac / cop
    evap = (kw + comp) * 1000 * 3600 / HFG if evaporative else 0.0  # litres, about 1 kg/L
    return fans + comp, comp, evap

def boundaries(i, method, it_kw, aux_kw, comp_kw=0.0, capable_kw=None):
    """Heat ledger from chip to final sink at one operating point."""
    s = split(i, method, it_kw + aux_kw, capable_kw)
    fan = s["air_kw"] * 0.03 if METHODS[method].get("door") else fan_kw(i, s["air_kw"])
    pump = (it_kw + aux_kw) * i("pump.frac")
    elec = it_kw * (1 / (i("eff.ups") * i("eff.dist")) - 1)
    return dict(it=it_kw, aux=aux_kw, to_liquid=s["liquid_kw"], to_room_air=s["air_kw"], room_fans=fan, pumps=pump, ups_and_distribution=elec, compressor=comp_kw,
                final_sink=it_kw + aux_kw + fan + pump + elec + comp_kw)

def annual(i, method, it_kw, wx, evaporative=False, aux_kw=0.0, capable_kw=None):
    """Hourly series at constant IT load. PUE = utility energy / IT energy at the rack input (M1 / M7).
    UPS and distribution losses are assumed to be rejected outside the rack space."""
    heat_kw = it_kw + aux_kw
    s, t = split(i, method, heat_kw, capable_kw), water_targets(i, method)
    pump = heat_kw * i("pump.frac")
    room_fan = fan_kw(i, s["air_kw"]) if not METHODS[method].get("door") else s["air_kw"] * 0.03
    mech = comp = evap = 0.0; chill_h = liq_h = 0; peak_comp = peak_rej = 0.0
    for h in wx:
        twb = wet_bulb(h["tdb_c"], h["rh_pct"], h["p_pa"]) if evaporative else 0.0
        a = reject(i, s["air_kw"] + room_fan, t["air"], h["tdb_c"], twb, evaporative)
        b = reject(i, s["liquid_kw"], t["liquid"], h["tdb_c"], twb, evaporative) if t["liquid"] else (0, 0, 0)
        p, c = a[0] + b[0], a[1] + b[1]
        mech += p + pump + room_fan; comp += c; evap += a[2] + b[2]; chill_h += c > 0; liq_h += b[1] > 0
        peak_comp = max(peak_comp, c); peak_rej = max(peak_rej, heat_kw + room_fan + pump + c)
    n = len(wx); it = it_kw * n
    util = it / (i("eff.xfmr") * i("eff.ups") * i("eff.dist")) + (mech + aux_kw * n) / i("eff.xfmr")
    blow = evap / (i("evap.coc") - 1); drift = evap * i("evap.drift")
    return dict(method=method, evaporative=evaporative, **s, room_fan_kw=room_fan, mech_kwh=mech, chiller_hours=chill_h, liquid_chiller_hours=liq_h, peak_chiller_kw=peak_comp, peak_reject_kw=peak_rej,
                pue=util / it, consumption_l=evap + drift, discharge_l=blow, withdrawal_l=evap + drift + blow, wue=(evap + drift + blow) / it)

def flow_lpm(i, kw, dt): return kw * 1000 / (i("liq.rho") * i("liq.cp") * dt) * 60000

def pump_points(kw_list, i, dts, ref_lpm=450.0, ref_bar=2.0):
    """Required system points on a square-law curve through the XDU450 external rating point."""
    return [dict(kw=k, dt=d, lpm=flow_lpm(i, k, d), bar=ref_bar * (flow_lpm(i, k, d) / ref_lpm) ** 2) for k in kw_list for d in dts]

XDU = dict(kw=453, lpm_nom=450, bar_nom=2.0, lpm_max=500, bar_max=3.4)

def in_region(pt): return pt["lpm"] <= XDU["lpm_max"] and pt["bar"] <= XDU["bar_max"]

def one_pump(i, kw, dt_design, share=0.6):
    """Loss of one of two pumps. `share` of design flow left is an assumption until curves arrive."""
    q = flow_lpm(i, kw, dt_design) * share
    return dict(flow_lpm=q, dt_at_full_heat=dt_design / share, heat_at_design_dt=kw * share)

def leak(i, kw, loop_l, leak_lpm, detect_s, isolate_s, tray_l, air_kw_capacity):
    lost = leak_lpm * (detect_s + isolate_s) / 60
    return dict(lost_l=lost, tray_ok=lost <= tray_l, inventory_left=max(0.0, loop_l - lost), residual_kw=kw * 0.05, residual_ok=kw * 0.05 <= air_kw_capacity)
