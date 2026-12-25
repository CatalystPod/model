"""CP-C2: mass, centre of gravity and support reactions. No lift instructions."""
from .geometry import transverse_x
G = 9.80665

def ledger(i, masses, enc="c40hc", fit_kg=3500, plant_kg=2500, coolant_l=0.0):
    """Items as (name, kg, x, y, z) from the box corner in metres, racks filling the C1 transverse rows in pairs.
    Fit-out and plant masses are assumptions."""
    L, W = i(f"{enc}.len") / 1000, i(f"{enc}.wid") / 1000
    xs = transverse_x(i, enc)
    if len(masses) > 2 * len(xs): raise ValueError("more racks than the C1 layout holds")
    items = [("shell tare", i(f"{enc}.tare"), L / 2, W / 2, 1.2), ("lining, trays, containment (assumed)", fit_kg, L / 2, W / 2, 1.3),
             ("power and cooling plant (assumed)", plant_kg, i("clr.end") / 2000, W / 2, 0.9)]
    for n, m in enumerate(masses):
        items.append((f"rack {n + 1} (row {n // 2 + 1})", m, xs[n // 2] / 1000, (i("clr.lining") + (n % 2 + 0.5) * i("rack.w")) / 1000, 0.95))
    if coolant_l: items.append(("coolant", coolant_l * i("liq.rho") / 1000, L / 2, W / 2, 0.5))
    return items

def cog(items):
    m = sum(k[1] for k in items)
    return dict(mass_kg=m, x=sum(k[1] * k[2] for k in items) / m, y=sum(k[1] * k[3] for k in items) / m, z=sum(k[1] * k[4] for k in items) / m)

def corner_reactions(i, items, enc="c40hc"):
    """Rigid box on four corners. Statically indeterminate in reality; bilinear split assumes level supports."""
    L, W, c = i(f"{enc}.len") / 1000, i(f"{enc}.wid") / 1000, cog(items)
    fx, fy, F = c["x"] / L, c["y"] / W, c["mass_kg"] * G / 1000
    return {"x0y0": F * (1 - fx) * (1 - fy), "x1y0": F * fx * (1 - fy), "x0y1": F * (1 - fx) * fy, "x1y1": F * fx * fy}

def payload_check(i, items, enc="c40hc"):
    c = cog(items)
    return dict(mass_kg=c["mass_kg"], limit_kg=i(f"{enc}.gross"), margin_kg=i(f"{enc}.gross") - c["mass_kg"], ok=c["mass_kg"] <= i(f"{enc}.gross"))

def rack_foot_load(i, rack_kg, feet=4, uneven=1.5):
    """Average and uneven-foot point load in kN. `uneven` is an assumed amplification."""
    return dict(avg=rack_kg * G / 1000 / feet, uneven=rack_kg * G / 1000 / feet * uneven)

def footprint_pressure(rack_kg, w_mm, d_mm):
    return rack_kg * G / 1000 / (w_mm * d_mm / 1e6)
