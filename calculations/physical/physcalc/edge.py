"""Compact edge screen: three 8-GPU nodes in two racks in a 20 ft high cube (Session 1 study case)."""
from . import geometry as g, loads as l, transient as t, cooling as c, storage as st
ENC, RACKS, UNIT = "c20hc", ({"dgxh200": 2}, {"dgxh200": 1}), "dgxh200"

def space(i, rack_w=None):
    """Checks for one transverse row of two racks. Only the node is withdrawn, so front clearance follows its depth."""
    e, w, front = g.envelope(i, ENC), rack_w or i("rack.w"), g.front_need(i, (UNIT,))
    avail, used, passage = e["len"] - i("clr.end"), i("rack.d") + front + i("clr.service"), e["wid"] - 2 * w
    return dict(checks=[g.check("length: rear + rack + front", used, avail), g.check("side passage for egress", i("clr.egress"), passage),
                        g.check("shift node sideways into passage", g.RACK_PANEL_W + 2 * i("clr.turn"), passage)],
                end_zone_m3=i("clr.end") * e["wid"] * e["hgt"] / 1e9, spare_len_mm=avail - used)

def mass(i):
    racks = [l.rack_mass(i, r) for r in RACKS]
    parts = dict(shell=i(f"{ENC}.tare"), racks=sum(racks), fit_out=i("edge.fit_kg"), plant=i("edge.plant_kg"))
    return dict(parts=parts, total=sum(parts.values()), heaviest_rack=max(racks), it=sum(racks), assumed=(parts["fit_out"] + parts["plant"]) / sum(parts.values()))

def cooling_loss(i, heat_kw):
    """Seconds from supply temperature to the inlet limit: mixed node, air only, and one pass of the room air."""
    e = g.envelope(i, ENC); vol = e["len"] * e["wid"] * e["hgt"] / 1e9 * 0.8
    a = (i("sup.air"), i("lim.allow"))
    return dict(heat_kw=heat_kw, mixed_s=t.time_to_limit(i, heat_kw, vol, mass(i)["it"], *a), air_only_s=t.time_to_limit(i, heat_kw, vol, 0, *a),
                airflow_s=t.two_node_time(i, heat_kw, vol, mass(i)["it"], *a), pass_s=vol / c.airflow_m3s(i, heat_kw), volume_m3=vol, capacity_kj_k=t.capacity_kj_k(i, vol, mass(i)["it"]))

def cooling_supply(i, heat_kw=None):
    """Room fan and coolant pump load to keep running. Server fans are IT load. Compressor and rejection fans are excluded."""
    q = i("edge.heat_kw") if heat_kw is None else heat_kw
    f, p = c.fan_kw(i, q), q * i("pump.frac")
    return dict(fans=f, pumps=p, total=f + p)

def ride_cases(i):
    """Time that fans and pumps must run, and the stored cooling needed at a 6 K water rise, until heat rejection returns."""
    q, s = i("edge.heat_kw"), i("gen.start_s") + i("gen.xfer_s")
    return [dict(case=n, seconds=x, kwh=cooling_supply(i)["total"] * x / 3600, buffer_l=t.buffer_l(i, q, x, 6))
            for n, x in (("generator starts first time", s), ("one refused start or transfer", s + i("gen.retry_s")), ("no generator, orderly IT shutdown on battery", i("shut.s")))]

def additions(i, seconds=180):
    """Stored water inside the box, and battery count for a compartment outside the IT volume."""
    e, s = g.envelope(i, ENC), space(i)
    litres = t.buffer_l(i, i("edge.heat_kw"), seconds, 6)
    plant_len = i("clr.end") + s["spare_len_mm"]
    free = plant_len * (e["wid"] - i("clr.egress")) * e["hgt"] / 1e9
    tank = litres * i("edge.tank_gross") / 1000
    load = 32.4 + cooling_supply(i)["total"] + 3.0
    return dict(litres=litres, tank_m3=tank, tank_kg=litres * (i("liq.rho") / 1000 + i("edge.tank_kg_l")), plant_free_m3=free, left_m3=free - tank,
                load_kw=load, kwh=load * seconds / 3600, cabinets=st.cabinets_for(i, load, seconds / 60))
