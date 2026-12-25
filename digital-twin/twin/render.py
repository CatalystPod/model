#!/usr/bin/env python3
"""Static engineering view from synthetic fixtures (CP-H4). Contains no script and no form.

usage: python3 twin/render.py OUT.html
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from twin import graph as g, reconcile as rc  # noqa: E402

TT = "cp:pos:s01.c01.cool.tt101"
CASES = [("Normal", "2027-02-28T12:00:10Z"), ("Between removal and replacement", "2027-03-01T10:05:00Z"), ("Just after replacement", "2027-03-01T10:12:40Z"),
         ("Before the new sensor reports", "2027-03-01T10:12:10Z"), ("Stream stopped", "2027-03-05T13:00:00Z"), ("Open circuit", "2027-03-06T12:00:10Z"),
         ("Plausibility doubt", "2027-03-07T12:00:10Z"), ("Removed serial still reporting", "2027-03-08T12:00:10Z")]
MARK = {"measured": "●", "sensor_replaced": "◆", "uncertain": "▲", "bad": "✕", "missing": "○", "stale": "◷", "calibration_expired": "!", "identity_conflict": "≠", "not_installed": "□"}
CSS = """body{font:16px/1.5 system-ui,sans-serif;max-width:68rem;margin:2rem auto;padding:0 1rem;color:#1b2430;background:#fff}
h1{font-size:1.6rem}h2{font-size:1.15rem;margin-top:2.2rem}.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:.45rem .7rem;border-bottom:1px solid #d5dbe3;vertical-align:top}td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
.s{white-space:nowrap;font-weight:600}.warn{color:#8a4b00}.err{color:#a31621}.ok{color:#1d5c3a}.note{color:#4a5665}svg{width:100%;height:auto;min-width:40rem}
@media(prefers-color-scheme:dark){body{background:#12171d;color:#e4e9ef}th,td{border-color:#34404d}.note{color:#a9b4c1}.warn{color:#f0b265}.err{color:#ff9a9a}.ok{color:#8bd3a7}}"""


def esc(x):
    return html.escape("" if x is None else str(x))


def tone(state):
    return "ok" if state == "measured" else "warn" if state in ("sensor_replaced", "uncertain", "model_uncorrelated") else "err"


def page(records, observations):
    rows = []
    for name, at in CASES:
        r = rc.stream_state(records, TT, observations, at, 60)
        val = "no value" if r["value"] is None else f"{r['value']:.1f} °C"
        rows.append(f"<tr><td>{esc(name)}</td><td class=n>{at[:19].replace('T', ' ')}</td><td class='s {tone(r['state'])}'>{MARK[r['state']]} {esc(r['state'].replace('_', ' '))}</td>"
                    f"<td class=n>{val}</td><td>{esc((r['serial'] or 'none').split(':')[-1])}</td><td class=note>{esc(r['note'])}</td></tr>")
    at = "2027-04-02T00:00:00Z"
    over = []
    for pos, u in g.flatten(g.snapshot(records, "cp:pos:s01", at)["view"]).items():
        _, edges = g.split(g.current(records))
        spec = next((e["to"] for e in edges.values() if e["type"] == "specified_by" and e["from"] == pos and g.active(e, at)), None)
        if spec:
            built = u and u["as_built"]
            word, t = ("not installed", "warn") if not u else ("as specified", "ok") if built == spec else ("approved substitute", "warn") if built in g.allowed_revisions(edges, spec) else ("unapproved", "err")
            over.append(f"<tr><td>{esc(pos[7:])}</td><td>{esc(spec[7:])}</td><td>{esc(built and built[7:]) or 'none'}</td><td class='s {t}'>{word}</td></tr>")
    m = rc.model_state(records, "cp:sim:loop-s2", at)
    tt = rc.stream_state(records, TT, observations, at, 60)
    fitted = lambda bay: esc((g.occupant(records, f"cp:pos:s01.c01.it.{bay}", at) or "cp:ser:empty").split(":")[-1])
    box = lambda x, y, a, b: f"<rect x='{x}' y='{y}' width='150' height='56' rx='4' fill='none' stroke='currentColor'/><text x='{x + 75}' y='{y + 24}' text-anchor='middle'>{a}</text><text x='{x + 75}' y='{y + 43}' text-anchor='middle' font-size='12'>{b}</text>"
    link = lambda x1, y1, x2, y2: f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='currentColor' stroke-width='2'/>"
    svg = ("<svg viewBox='0 0 820 240' font-size='15' fill='currentColor' role='img' aria-label='One-line electrical view above the cooling loop view'>"
           + "<text x='0' y='50'>Power</text>" + box(90, 16, "Feed A", "no meter record") + link(240, 44, 330, 44) + box(330, 16, "Rack bay 01", fitted("bay01")) + link(285, 44, 285, 90) + link(285, 90, 570, 90) + link(570, 90, 570, 72)
           + box(495, 16, "Rack bay 02", fitted("bay02"))
           + "<text x='0' y='180'>Cooling</text>" + box(90, 146, "Exchanger", "no record") + link(240, 174, 330, 174) + box(330, 146, "TT-101 supply", f"{MARK[tt['state']]} {tt['state'].replace('_', ' ')}") + link(480, 174, 570, 174) + box(570, 146, "IT load", "model only") + "</svg>")
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Twin view, synthetic site s01</title><style>{CSS}</style>
<h1>Twin view: synthetic site s01</h1><p>Every record here is invented for testing. The page is read only.</p>
<h2>Supply temperature, one position over time</h2><div class=wrap><table><tr><th>Situation<th>UTC<th>State<th>Reading<th>Serial fitted<th>Why</tr>{''.join(rows)}</table></div>
<h2>Power and cooling at {at[:10]}</h2><div class=wrap>{svg}</div>
<h2>Specified and installed at {at[:10]}</h2><div class=wrap><table><tr><th>Position<th>Specified<th>Installed<th>Result</tr>{''.join(over)}</table></div>
<h2>Model</h2><p>{esc(m['model'])}: <span class='s {tone(m['state'])}'>{esc(m['state'].replace('_', ' '))}</span>. {esc(m['note'])}.</p></html>
"""


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(page(g.load(ROOT / "fixtures/site01.json")["records"], json.loads((ROOT / "fixtures/telemetry.json").read_text())["observations"]))
