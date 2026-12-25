"""CP-D5: hourly PV, storage, grid and outage balance. Illustrative sizes, no prices."""
import math

def pv_series(i, wx, lat, lon, tz, tilt=None):
    """Isotropic-sky transposition to a fixed equator-facing plane, performance ratio applied."""
    b, out = math.radians(lat if tilt is None else tilt), []
    for n, h in enumerate(wx):
        doy, hr = n // 24 + 1, h["hour"] - 0.5
        dec = math.radians(23.45 * math.sin(2 * math.pi * (284 + doy) / 365))
        B = 2 * math.pi * (doy - 81) / 364
        eot = 9.87 * math.sin(2 * B) - 7.53 * math.cos(B) - 1.5 * math.sin(B)
        w = math.radians(15 * (hr + (4 * (lon - 15 * tz) + eot) / 60 - 12)); ph = math.radians(lat)
        inc = math.sin(dec) * math.sin(ph - b) + math.cos(dec) * math.cos(ph - b) * math.cos(w)
        up = math.sin(dec) * math.sin(ph) + math.cos(dec) * math.cos(ph) * math.cos(w)
        poa = (h["dni"] * max(inc, 0) if up > 0 else 0) + h["dhi"] * (1 + math.cos(b)) / 2 + h["ghi"] * 0.2 * (1 - math.cos(b)) / 2
        out.append(i("pv.kwp") * i("pv.pr") * poa / 1000)
    return out

def simulate(i, load, pv, bess_kwh=0.0, bess_kw=0.0, gen_kw=0.0, outage=(), island=False, critical_frac=0.6, fuel_h=None, refill_kw=None):
    """Export is always zero. In an outage the site serves critical load only, and PV/storage only if island is permitted.
    A standby generator behind an open utility breaker is separate from islanded inverter operation."""
    r = math.sqrt(i("bess.rte")); reserve = i("bess.reserve") * bess_kwh; soc = bess_kwh / 2; start = soc
    T = dict(load=0, pv=0, imp=0, curt=0, gen=0, unmet_crit=0, shed=0, loss=0, peak_imp=0, crit=0)
    out, gen_left = set(outage), None if fuel_h is None else fuel_h
    for h, (L, P) in enumerate(zip(load, pv)):
        dark = h in out; need = L
        T["load"] += L; T["pv"] += P
        if dark:
            need = L * critical_frac; T["shed"] += L - need; T["crit"] += need
        usable = P if (not dark or island) else 0.0
        direct = min(usable, need); need -= direct; sur = P - direct
        if bess_kwh and (not dark or island):
            ch = min(sur, bess_kw, (bess_kwh - soc) / r)
            soc += ch * r; sur -= ch; T["loss"] += ch * (1 - r)
            floor = 0.0 if dark else reserve
            ds = min(need, bess_kw, max(0.0, soc - floor) * r)
            soc -= ds / r; need -= ds; T["loss"] += ds / r - ds
            if not dark and soc < reserve and sur <= 0:      # refill the reserve from the grid
                g = min(bess_kw if refill_kw is None else refill_kw, (reserve - soc) / r); soc += g * r; T["loss"] += g * (1 - r); T["imp"] += g; extra = g
            else: extra = 0.0
        else: extra = 0.0
        T["curt"] += sur
        if dark:
            g = min(need, gen_kw) if (gen_left is None or gen_left > 0) else 0.0
            if gen_left is not None and g > 0: gen_left -= 1
            T["gen"] += g; T["unmet_crit"] += need - g
        else:
            T["imp"] += need; T["peak_imp"] = max(T["peak_imp"], need + extra)
    T["dsoc"] = soc - start
    T["residual"] = T["pv"] + T["imp"] + T["gen"] - (T["load"] - T["shed"] - T["unmet_crit"]) - T["curt"] - T["loss"] - T["dsoc"]
    T["fuel_l"] = i("gen.lph") / i("gen.kw") * T["gen"]
    T["kgco2e"] = T["imp"] * i("em.grid") + T["fuel_l"] * i("em.diesel")
    return T

def worst_window(pv, days=3):
    n = days * 24; s = sum(pv[:n]); best, at = s, 0
    for k in range(1, len(pv) - n + 1):
        s += pv[k + n - 1] - pv[k - 1]
        if s < best - 1e-9: best, at = s, k
    return range(at, at + n)

def breakeven_annual_cost(base, alt, energy_price, demand_price=0.0):
    """Highest annualised cost the option can carry, in the currency of the caller's prices."""
    return (base["imp"] - alt["imp"]) * energy_price + (base["peak_imp"] - alt["peak_imp"]) * 12 * demand_price

def permission(island_approved=False, export_approved=False, request=()):
    deny = [r for r in request if (r == "island" and not island_approved) or (r == "export" and not export_approved)]
    return dict(allowed=not deny, denied=deny)
