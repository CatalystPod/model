"""CP-E4: monthly offtake bounded by source and demand. Cooling never depends on offtake."""

def monthly_demand(wx, ua_kw_k, base_c=18.0, dhw_kw=0.0):
    d = [0.0] * 12
    for h in wx: d[int(h["month"]) - 1] += ua_kw_k * max(0.0, base_c - h["tdb_c"]) + dhw_kw
    return d

def hourly_reuse(wx, source_kw, ua_kw_k, base_c, dhw_kw, supply_c, need_c, capture=0.9, carnot=0.45):
    """Hour by hour min(source, demand). A heat pump lifts supply_c to need_c when the grade is short."""
    m = [dict(source=0.0, demand=0.0, used=0.0, hp_kwh=0.0, rejected=0.0) for _ in range(12)]
    lift = need_c > supply_c - 3
    cop = max(1.5, carnot * (need_c + 5 + 273.15) / max(need_c + 5 - (supply_c - 8), 5)) if lift else None
    for h in wx:
        k = m[int(h["month"]) - 1]; dem = ua_kw_k * max(0.0, base_c - h["tdb_c"]) + dhw_kw
        src = source_kw * capture
        deliver = min(dem, src * cop / (cop - 1) if lift else src)
        hp = deliver / cop if lift else 0.0
        k["source"] += source_kw; k["demand"] += dem; k["used"] += deliver; k["hp_kwh"] += hp; k["rejected"] += source_kw - (deliver - hp)
    return dict(months=m, cop=cop)

def water_balance(consumption, discharge): return dict(withdrawal=consumption + discharge, consumption=consumption, discharge=discharge)

def price_threshold(heat_kwh, hp_kwh, elec_price, annual_cost):
    """Heat price needed to cover heat-pump power and a caller-supplied annual cost."""
    return (hp_kwh * elec_price + annual_cost) / heat_kwh if heat_kwh else float("inf")
