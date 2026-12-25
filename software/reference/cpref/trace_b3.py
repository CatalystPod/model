"""Deterministic telemetry replay and hourly energy balance for CP-B3."""
from .common import load, plus, ROOT
from .telemetry import balance, close_hour, hourly_energy, storage_gb_per_day

FX = load(ROOT / "software" / "fixtures" / "b3-cases.json")


def counter(kw, start=1000.0, skip=(), reset_at=None, asset="asset-mtr-main"):
    """Five-minute cumulative samples across one hour at constant power."""
    rows, value = [], start
    for n in range(13):
        if n:
            value += kw * FX["period_s"] / 3600
        if n == reset_at:
            value = kw * FX["period_s"] / 3600 / 2
        if n in skip:
            continue
        t = plus(FX["hour"], n * FX["period_s"])
        rows.append({"schema": "cp.observation/1.0", "site_id": "site-a", "asset_id": asset, "identity_epoch": 1,
                     "installation_id": "inst-1", "signal": "energy_total", "kind": "counter", "unit": "kW.h",
                     "value": round(value, 6), "event_time": t, "ingest_time": plus(t, 1), "quality": "GOOD", "reasons": [],
                     "source": {"protocol": "MODBUS", "gateway_id": "gw-1", "point": asset, "mapping_rev": "map-3"},
                     "epoch": 1, "seq": n + 1, "calibration_rev": "cal-1"})
    return rows


def hour(rows, **kw):
    return hourly_energy(rows, FX["hour"], FX["max_kw"], FX["period_s"], **kw)


def run():
    b = FX["balance"]
    energy = {name: hour(counter(kw))["kwh"] for name, kw in b["power_kw"].items()}
    full = balance(b["meters"], energy, b["root"])
    missing = balance(b["meters"], {**energy, "it_b": None}, b["root"])
    drift = balance(b["meters"], {**energy, "cooling": energy["cooling"] * 0.8}, b["root"])
    partial = hour(counter(110.6, skip=(12,)))
    first = close_hour(None, partial, 1)
    second = close_hour(first, hour(counter(110.6)), 3)
    return {
        "scenario": "one synthetic clock hour, five-minute counters",
        "hours": {
            "complete": hour(counter(110.6)),
            "missing_interval_inside_hour": hour(counter(110.6, skip=(5, 6, 7))),
            "missing_boundary_sample": partial,
            "counter_reset": hour(counter(110.6, reset_at=6)),
            "no_samples": hour([])},
        "late_data": [first, second, close_hour(second, hour(counter(110.6)), 49)],
        "balance_complete": full, "balance_missing_child": missing, "balance_meter_error": drift,
        "naive_sum_of_all_meters_kwh": round(sum(energy.values()), 3),
        "raw_storage_gb_per_day": {str(p): round(storage_gb_per_day(p, 10, 120), 2) for p in (500, 2000, 20000)},
    }
