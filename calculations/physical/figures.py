"""Concept figures, all scaled from the calculation inputs."""
import math, pathlib
from physcalc import cooling as c, geometry as g, loads as l
from physcalc.svg import *
REPO = pathlib.Path(__file__).resolve().parents[2]

def plan(i):
    s = Svg(1000, 770, "Plan views: rejected 22-rack layout, conditional transverse layout, purpose-built single row")
    k, x0 = 0.072, 40
    L, W, lin, end, rw, rd = i("c40hc.len"), i("c40hc.wid"), i("clr.lining"), i("clr.end"), i("rack.w"), i("rack.d")
    def box(y, w, title, col):
        s.text(x0, y - 14, title, 14, col, weight="bold")
        s.rect(x0, y, L * k, w * k, "#fff", INK, sw=2); s.rect(x0 + lin * k, y + lin * k, (L - 2 * lin) * k, (w - 2 * lin) * k, "#fafbfc", LINE, "4 3")
        s.text(x0 + L * k / 2, y + w * k + 18, f"inside {L:.0f} x {w:.0f} mm", 11, a="middle")
        s.rect(x0 + lin * k, y + lin * k, end * k, (w - 2 * lin) * k, "#f3e9d2"); s.text(x0 + (lin + end / 2) * k, y + w * k / 2, "end zone", 11, a="middle")
    y = 60; box(y, W, "A. Two rows of 11 (22 racks), 40 ft high cube: REJECTED", BAD)
    for n in range(11):
        for yy in (lin, W - lin - rd): s.rect(x0 + (lin + end + n * rw) * k, y + yy * k, rw * k, rd * k, "#f5c6c0", BAD)
    ch = g.two_rows_long(i, "c40hc")["checks"][0]
    s.text(x0, y + W * k + 38, f"Racks alone need {2 * rd:.0f} mm of {W - 2 * lin:.0f} mm net width. With aisle and cable zones the layout is {-ch['margin_mm']:.0f} mm short.", 12)
    y = 340; t = g.transverse(i, "c40hc"); box(y, W, f"B. Transverse rows of 2 ({t['racks']} racks), 40 ft high cube: conditional", GOOD)
    front, back = g.front_need(i), i("clr.service"); x = lin + end + back
    for r in range(t["racks"] // 2):
        for a in range(2): s.rect(x0 + x * k, y + (lin + a * rw) * k, rd * k, rw * k)
        s.text(x0 + (x + rd / 2) * k, y + (lin + rw / 2) * k + 4, f"row {r + 1}", 11, a="middle")
        gap = front if r % 2 == 0 else back
        if r < t["racks"] // 2 - 1: s.text(x0 + (x + rd + gap / 2) * k, y + 40, "front" if r % 2 == 0 else "rear", 10, a="middle"); s.text(x0 + (x + rd + gap / 2) * k, y + 53, f"{gap:.0f}", 10, a="middle")
        x += rd + gap
    ps = W - 2 * lin - 2 * rw; yp = y + (lin + 2 * rw + ps / 2) * k
    s.line(x0 + (x - 300) * k, yp, x0 + (lin + 200) * k, yp, WATER, 2, arrow=True)
    s.text(x0 + L * k / 2, yp - 6, f"egress and extraction passage {ps:.0f} mm", 11, WATER, "middle")
    s.text(x0, y + W * k + 38, "Holds: side-shifting lift, far-bay egress review, containment across the airflow path.", 12)
    p = g.purpose_width(i, 1); w = p["internal"]; y = 618
    s.text(x0, y - 14, f"C. Purpose-built single row: {w:.0f} mm inside, about {p['external']:.0f} mm outside", 14, weight="bold")
    k2 = 0.04; s.rect(x0, y, L * k2, w * k2, "#fff", INK, sw=2)
    for n in range(17): s.rect(x0 + (end + n * rw) * k2, y + (lin + back) * k2, rw * k2, rd * k2)
    s.text(x0 + L * k2 + 20, y + 30, g.road_class(p["external"]), 12, BAD); s.text(x0 + L * k2 + 20, y + 50, "Rear aisle, rack, then front aisle with unit withdrawal and turning.", 12)
    s.text(x0 + L * k2 + 20, y + 70, "Smaller scale than A and B.", 11)
    s.save(REPO / "hardware/mechanical/figures/C1-plan.svg")

def section(i):
    s = Svg(900, 420, "Section views: 40 ft high cube with standard rack and with a rack-scale accelerator")
    k = 0.11
    for n, (h, w, name, col) in enumerate(((i("rack.h"), i("rack.d"), "42U rack", GOOD), (i("gb200.h"), i("gb200.d"), "GB200-class rack", BAD))):
        x0, y0, W, H = 60 + n * 430, 60, i("c40hc.wid"), i("c40hc.hgt")
        s.text(x0, 30, f"40 ft high cube, {name}", 14, col, weight="bold"); s.rect(x0, y0, W * k, H * k, "#fff", INK, sw=2)
        s.rect(x0, y0, W * k, i("clr.ceiling") * k, "#f3e9d2"); s.text(x0 + W * k / 2, y0 + 23, f"services {i('clr.ceiling'):.0f}", 11, a="middle")
        s.rect(x0, y0 + (H - i("clr.floor")) * k, W * k, i("clr.floor") * k, "#ddd")
        x = x0 + (i("clr.lining") + i("clr.service")) * k; top = y0 + (H - i("clr.floor") - h) * k
        s.rect(x, top, w * k, h * k, "#f5c6c0" if col == BAD else FILL, col); s.text(x + w * k / 2, top + h * k / 2, f"{h:.0f}", 12, a="middle")
        m = g.envelope(i, "c40hc")["hgt"] - h
        s.text(x0, y0 + H * k + 22, f"height margin {m:+.0f} mm under services", 12, col)
    s.save(REPO / "hardware/mechanical/figures/C1-section.svg")

def oneline(i):
    s = Svg(1000, 520, "Conceptual one-line alternatives A to D")
    for n, (t, blocks) in enumerate((("A single path", ["Utility", "Transformer", "Switchboard", "UPS N", "Busway", "Rack PDU"]), ("B N+1 UPS, wrap bypass", ["Utility", "Transformer", "Switchboard", "UPS N+1", "Busway", "Rack PDU"]),
                                 ("C dual path 2N", ["Utility A | B", "Transformer A | B", "Board A | B", "UPS A | B", "Busway A | B", "PDU A | B"]), ("D rack DC", ["Utility A | B", "Transformer A | B", "Board A | B", "Rectifier + battery", "DC busbar", "Rack shelf"]))):
        y = 50 + n * 115; s.text(20, y - 8, t, 13, weight="bold")
        for j, b in enumerate(blocks):
            x = 20 + j * 162; s.rect(x, y, 128, 44); s.text(x + 64, y + 27, b, 11, a="middle")
            if j < 5: s.line(x + 128, y + 22, x + 160, y + 22, arrow=True)
        for j, m in ((0, "M1"), (1, "M2"), (2, "M3"), (3, "M4"), (4, "M7")): s.text(20 + j * 162 + 136, y + 16, m, 10, WATER)
        s.line(20 + 2 * 162 + 64, y + 44, 20 + 2 * 162 + 64, y + 60, GOOD); s.text(20 + 2 * 162 + 70, y + 60, "generator via interlocked transfer (M5)", 10, GOOD)
        if n == 1: s.text(20 + 3 * 162 + 64, y + 78, "wrap-around maintenance bypass", 10, BAD, "middle")
    s.text(20, 510, "Concept only. No ratings or settings. Common points: single utility intake, generator, controls and enclosure in every option.", 12)
    s.save(REPO / "power/figures/D2-one-line.svg")

def pump(i):
    s = Svg(760, 460, "Required loop operating points against the published CDU external limit")
    X = lambda q: 80 + q * 0.62; Y = lambda b: 390 - b * 85
    s.line(80, 390, 720, 390, INK); s.line(80, 390, 80, 40, INK)
    for q in range(0, 1001, 200): s.text(X(q), 408, q, 11, a="middle")
    for b in range(0, 5): s.text(70, Y(b) + 4, b, 11, a="end"); s.line(80, Y(b), 720, Y(b), "#e4e7eb", 0.8)
    s.text(400, 432, "secondary flow, L/min", 12, a="middle"); s.text(20, 28, "external pressure drop, bar", 12)
    s.rect(80, Y(3.4), X(500) - 80, 390 - Y(3.4), "#e3f1ea", GOOD, "5 4"); s.text(90, Y(3.4) + 16, "inside published maxima (500 L/min, 3.4 bar)", 11, GOOD)
    s.poly([(X(q), Y(2 * (q / 450) ** 2)) for q in range(0, 651, 10)])
    for p in c.pump_points([115, 230, 345], i, (8, 12)):
        if p["bar"] < 4.4: s.dot(X(p["lpm"]), Y(p["bar"]), GOOD if c.in_region(p) else BAD); s.text(X(p["lpm"]) + (8 if p["kw"] != 345 or p["dt"] != 12 else -8), Y(p["bar"]) + (14 if p["kw"] != 345 or p["dt"] != 12 else -6), f"{p['kw']} kW, {p['dt']} K", 11, a="end" if p["kw"] == 345 and p["dt"] == 12 else "start")
    s.text(20, 452, "Curve: square law through one published point. Pump curves, NPSH and control range are missing.", 11, BAD)
    s.save(REPO / "cooling/figures/E2-pump-region.svg")

def loop(i):
    s = Svg(1000, 300, "Liquid loop concept with isolation, detection and drip containment")
    names = [("Cold plates", 30), ("Rack manifold", 200), ("CDU: 2 pumps, exchanger, filter", 370), ("Facility loop", 620), ("Dry cooler + trim", 800)]
    for n, x in names:
        w = 210 if "CDU" in n else 140; s.rect(x, 90, w, 70); s.text(x + w / 2, 130, n, 12, a="middle")
    for a, b in ((170, 200), (340, 370), (580, 620), (760, 800)): s.line(a, 108, b, 108, BAD, 2, arrow=True); s.line(b, 142, a, 142, WATER, 2, arrow=True)
    for x in (185, 355, 600, 780): s.text(x, 80, "V", 12, a="middle", weight="bold")
    s.rect(30, 185, 550, 20, "#dff0f7", WATER); s.text(305, 199, "drip tray with leak detection (LD), drain to holding, never to IT", 11, a="middle")
    s.text(30, 235, "V: isolation valve. Technology loop (left of CDU) is separate from facility loop. Supply stays above room dew point.", 12)
    s.text(30, 257, "Instruments: supply, return, flow, differential pressure, conductivity, leak rope, reservoir level. Connector and fluid choice held for OEM approval.", 12)
    s.text(30, 30, "E2 concept loop", 15, weight="bold"); s.save(REPO / "cooling/figures/E2-loop.svg")

def mass(i, items, cg):
    s = Svg(1000, 260, "Mass ledger positions and centre of gravity")
    k = 0.075; L, W = i("c40hc.len"), i("c40hc.wid"); s.rect(40, 50, L * k, W * k, "#fff", INK, sw=2)
    for n, m, x, y, z in items:
        if n.startswith("rack"): s.rect(40 + (x * 1000 - i("rack.d") / 2) * k, 50 + (y * 1000 - i("rack.w") / 2) * k, i("rack.d") * k, i("rack.w") * k); s.text(40 + x * 1000 * k, 50 + y * 1000 * k + 4, f"{m:.0f} kg", 11, a="middle")
    s.dot(40 + cg["x"] * 1000 * k, 50 + cg["y"] * 1000 * k, BAD, 7); s.text(40 + cg["x"] * 1000 * k + 12, 50 + cg["y"] * 1000 * k + 40, f"CoG {cg['x']:.2f}, {cg['y']:.2f}, {cg['z']:.2f} m", 12, BAD)
    s.text(40, 30, "C2 centre of gravity, 40 ft high cube, dry", 15, weight="bold"); s.text(40, 250, "Not a lifting drawing. Lift points, rigging and capacities are held for a qualified lift engineer.", 12, BAD)
    s.save(REPO / "hardware/mechanical/figures/C2-cog.svg")
