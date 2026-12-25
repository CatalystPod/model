"""CP-D3: energy and power limits treated separately, plus outage sequences."""

def usable_kwh(i, cabinets, eol=False):
    return cabinets * i("bat.kwh") * (i("bat.eol") if eol else 1) * i("bat.dod") * i("bat.temp") * i("bat.rate") * i("bat.inv")

def power_kw(i, cabinets): return cabinets * i("bat.kw") * i("bat.inv")

def autonomy(i, load_kw, minutes, cabinets, eol=False):
    e, p = usable_kwh(i, cabinets, eol), power_kw(i, cabinets)
    ok_p, run = p >= load_kw, e / load_kw * 60
    return dict(load_kw=load_kw, cabinets=cabinets, eol=eol, power_ok=ok_p, runtime_min=run if ok_p else 0.0, meets=ok_p and run >= minutes,
                bound="power" if not ok_p else ("energy" if run < minutes else None))

def cabinets_for(i, load_kw, minutes, spare=1):
    """Smallest count that meets the window at end of life with `spare` strings unavailable."""
    n = 1
    while not autonomy(i, load_kw, minutes, n, True)["meets"]: n += 1
    return n + spare

def critical_load(i, it_kw, cooling_kw, controls_kw=3.0):
    """Controls and protection are carried separately so that they survive compute shedding."""
    return dict(it=it_kw, cooling_ride=cooling_kw, controls=controls_kw, total=it_kw + cooling_kw + controls_kw)

SCENARIOS = {"normal start": {}, "refused transfer, second attempt succeeds": {"retries": 1}, "refused transfer, no recovery": {"gen_ok": True, "retries": None},
             "one string unavailable": {"lost": 1}, "generator fails to start": {"gen_ok": False}, "string unavailable and generator failure": {"lost": 1, "gen_ok": False}}

def outage(i, load_kw, cabinets, eol=True, lost=0, gen_ok=True, retries=0, controls_kw=3.0):
    """Energy balance of an outage. Shutdown starts while enough energy remains to finish it and hold controls 30 min."""
    n = cabinets - lost
    p, e = power_kw(i, n), usable_kwh(i, n, eol)
    if n <= 0 or p < load_kw: return dict(result="load dropped at outage: string power limit", survived=False, orderly=False, spare_kwh=0.0, decision_s=0.0)
    arrive = None if (not gen_ok or retries is None) else i("gen.start_s") + i("gen.xfer_s") + retries * i("gen.retry_s")
    shut = load_kw * i("shut.frac") * i("shut.s") / 3600 + controls_kw * 0.5
    decision = (e - shut) / load_kw * 3600
    if decision < 0: return dict(result="no energy for orderly shutdown", survived=False, orderly=False, spare_kwh=e - shut, decision_s=decision)
    if arrive is not None and arrive <= decision:
        return dict(result="transferred to generator", survived=True, orderly=True, spare_kwh=e - load_kw * arrive / 3600, decision_s=decision)
    return dict(result="orderly shutdown on battery", survived=False, orderly=True, spare_kwh=0.0, decision_s=decision)

def fuel_l(i, load_kw, hours):
    """Linear scaling from full load. Optimistic at part load until a genset fuel curve is supplied."""
    return i("gen.lph") * load_kw / i("gen.kw") * hours
