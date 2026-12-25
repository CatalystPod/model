"""CP-C1: enclosure envelopes, layouts, extraction paths. Millimetres throughout."""
import math

ENCLOSURES = ("c20gp", "c20hc", "c40hc")
UNITS = ("cpu1u", "cpu2u", "gpuws", "jbod", "switch", "dgxh200", "dgxb200")
RACK_PANEL_W = 482.6  # 19 in front panel

def envelope(i, enc):
    """Clear box after lining, floor build-up and ceiling services."""
    lin = i("clr.lining")
    return dict(len=i(f"{enc}.len") - 2 * lin, wid=i(f"{enc}.wid") - 2 * lin,
                hgt=i(f"{enc}.hgt") - i("clr.floor") - i("clr.ceiling"),
                door_w=i(f"{enc}.door_w"), door_h=i(f"{enc}.door_h"))

def deepest(i, units=UNITS):
    return max(units, key=lambda u: i(f"{u}.depth"))

def front_need(i, units=UNITS):
    """Front clear depth: the larger of service clearance and unit withdrawal onto a lift."""
    return max(i("clr.service"), i(f"{deepest(i, units)}.depth") + i("clr.handling"))

def turn_need(i, units=UNITS):
    """Clear width to turn the longest unit: plan diagonal plus margin."""
    return max(math.hypot(i(f"{u}.depth"), RACK_PANEL_W) for u in units) + i("clr.turn")

def check(name, need, have):
    return dict(check=name, need_mm=round(need, 1), have_mm=round(have, 1), margin_mm=round(have - need, 1), ok=have >= need)

def _verdict(layout, racks, checks, holds=()):
    bad = [c for c in checks if not c["ok"]]
    return dict(layout=layout, racks=racks, checks=checks, feasible=not bad,
                first_binding=min(bad, key=lambda c: c["margin_mm"])["check"] if bad else None, holds=list(holds))

def _height(i, e, enc):
    return [check("rack height under services", i("rack.h"), e["hgt"]),
            check("rack through end door", i("rack.h") + i("clr.floor"), e["door_h"])]

def two_rows_long(i, enc, racks=22, units=UNITS):
    """Historical arrangement: two longitudinal rows, one central aisle, no rear access."""
    e = envelope(i, enc); per = math.ceil(racks / 2)
    return _verdict("two longitudinal rows", racks, [
        check("width: 2 racks + 2 cable zones + aisle", 2 * (i("rack.d") + i("clr.rear_cable")) + front_need(i, units), e["wid"]),
        check("length: row + end zone", per * i("rack.w") + i("clr.end"), e["len"])] + _height(i, e, enc))

def one_row_long(i, enc, racks=None, rear="aisle", units=UNITS):
    """One longitudinal row. rear='aisle' keeps a person behind; rear='doors' uses exterior side doors."""
    e = envelope(i, enc)
    racks = racks if racks is not None else int((e["len"] - i("clr.end")) // i("rack.w"))
    back = i("clr.service") if rear == "aisle" else i("clr.rear_cable")
    holds = [] if rear == "aisle" else ["side-wall openings need structural redesign and CSC re-approval", "weather and security exposure during rear service"]
    return _verdict(f"one longitudinal row, rear {rear}", racks, [
        check("width: rear + rack + front", back + i("rack.d") + front_need(i, units), e["wid"]),
        check("turn unit in front aisle", turn_need(i, units), e["wid"] - back - i("rack.d")),
        check("length: row + end zone", racks * i("rack.w") + i("clr.end"), e["len"])] + _height(i, e, enc), holds)

def transverse(i, enc, across=2, units=UNITS):
    """Short rows across the box, face to face, with one side passage. Rows share front and rear aisles."""
    e = envelope(i, enc)
    front, back, avail = front_need(i, units), i("clr.service"), e["len"] - i("clr.end")
    pair = 2 * i("rack.d") + front + back           # rear aisle, rack, front aisle, rack
    pairs = int((avail - back) // pair)               # one extra rear aisle closes the last pair
    rows, used = 2 * pairs, pairs * pair + back
    if avail - used >= i("rack.d") + front:           # one more row facing its own aisle
        rows += 1; used += i("rack.d") + front
    passage = e["wid"] - across * i("rack.w")
    turn = check("turn unit in side passage", turn_need(i, units), passage)
    holds = ["rows of racks sit across the airflow path; containment needs its own design", "egress from the far bay needs code review"]
    if not turn["ok"]:   # units withdraw along the box, so they can shift sideways and leave without turning
        holds.append(f"unit extraction needs a side-shifting lift: a turning lift is short by {-turn['margin_mm']} mm")
    return _verdict(f"transverse rows of {across}", rows * across, [
        check("side passage for egress", i("clr.egress"), passage),
        check("shift unit sideways into passage", RACK_PANEL_W + 2 * i("clr.turn"), passage),
        check("at least one row fits", i("rack.d") + front + back, avail)] + _height(i, e, enc),
        holds)

def transverse_x(i, enc):
    """Rack-row centre positions in mm from the box end, alternating front and rear aisles as in figure C1 layout B."""
    x, out = i("clr.lining") + i("clr.end") + i("clr.service"), []
    for r in range(transverse(i, enc)["racks"] // 2):
        out.append(x + i("rack.d") / 2)
        x += i("rack.d") + (front_need(i) if r % 2 == 0 else i("clr.service"))
    return out

def purpose_width(i, rows, units=UNITS):
    """Minimum internal and external width of a purpose-built box, rear aisles inside."""
    inner = 2 * i("clr.lining") + rows * (i("rack.d") + i("clr.service")) + front_need(i, units)
    return dict(rows=rows, internal=inner, external=inner + 2 * i("wall.purpose"))

def road_class(width_mm):
    if width_mm <= 2550: return "within 2.55 m general EU limit"
    if width_mm <= 2600: return "conditioned bodies only (2.60 m)"
    return "over 2.60 m: abnormal-load permit or split module"

def extraction(i, unit, passage, enc, turning=True):
    """Unit path from rack to exterior. turning=False models a side-shifting lift in a transverse layout."""
    e, d = envelope(i, enc), i(f"{unit}.depth")
    steps = [check("withdraw to front", d + i("clr.handling"), front_need(i)),
             check("turn on lift" if turning else "shift sideways into passage", math.hypot(d, RACK_PANEL_W) + i("clr.turn") if turning else RACK_PANEL_W + 2 * i("clr.turn"), passage),
             check("travel passage", RACK_PANEL_W + 2 * i("clr.turn"), passage),
             check("end door width", RACK_PANEL_W + 2 * i("clr.turn"), e["door_w"])]
    return dict(unit=unit, mass_kg=i(f"{unit}.mass"), steps=steps, complete=all(s["ok"] for s in steps),
                hold="lift selection, rated capacity and manual-handling assessment are open")

def rack_fill(i, unit, power_kw=None):
    """Units per rack with the binding limit, before and after the U reserve."""
    lim = {}
    for tag, res in (("no_reserve", 0), ("reserve", i("rack.reserve_u"))):
        c = {"space": (i("rack.u") - res) // i(f"{unit}.u"),
             "mass": (i("rack.dynamic") - i("rack.mass") - i("rack.acc_mass")) // i(f"{unit}.mass")}
        if power_kw is not None:
            c["power"] = power_kw * 1000 // i(f"{unit}.max_w")
        b = min(c, key=c.get)
        lim[tag] = dict(units=int(c[b]), bound=b, limits={k: int(v) for k, v in c.items()})
    return lim

def survey(i):
    out = []
    for enc in ENCLOSURES:
        n = 22 if enc == "c40hc" else 2 * int((envelope(i, enc)["len"] - i("clr.end")) // i("rack.w"))
        for r in (two_rows_long(i, enc, n), one_row_long(i, enc), one_row_long(i, enc, rear="doors"), transverse(i, enc)):
            out.append(dict(enclosure=enc, **r))
    return out

def historical_22(i):
    """Tests most favourable to 22 racks in a 40 ft box: bare steel, no lining, no end zone, no person."""
    L, W, w, d = i("c40hc.len"), i("c40hc.wid"), i("rack.w"), i("rack.d")
    return [check("one row of 22, bare shell length", 22 * w, L),
            check("two rows of 11, bare shell, with egress", 2 * d + i("clr.egress"), W),
            check("two rows of 11, bare shell, with unit withdrawal", 2 * d + i("dgxh200.depth"), W),
            check("transverse 3 across (8 rows), withdrawal aisles only", 8 * d + 4 * i("dgxh200.depth"), L)]

def rack_scale(i, enc):
    """Pre-integrated GB200-class rack against the same envelope."""
    e = envelope(i, enc)
    return [check("height under services", i("gb200.h"), e["hgt"]), check("through end door on floor build-up", i("gb200.h") + i("clr.floor"), e["door_h"]),
            check("one row: rear + rack + front", 2 * i("clr.service") + i("gb200.d"), e["wid"])]
