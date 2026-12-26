# CatalystPod engineering model

Engineering intelligence repository for CatalystPod: requirements, evidence, architecture,
economics and the terrestrial product roadmap.

**Status: research and planning only.** Nothing here releases a design, authorizes procurement,
or permits energized work. A `held` or `proposed` item is not a qualified product.
Numbers marked *assumption* are not measurements.

## Where things are

| Path | Holds | Owner |
|---|---|---|
| `strategy/` | Customer and programme framing | Session 1 |
| `research/` | Source register and historical-claim ledger | Session 1 |
| `architecture/` | Epic A packages, components, interfaces, variants | Session 1 |
| `requirements/` | Ledger schema, records and synthetic examples | Schema: Session 1. Records: each epic |
| `economics/` | Reproducible delivered-work cost model | Session 1 |
| `earth/` | Terrestrial product and pilot (Epic J) | Session 1 |
| `roadmap/` | Issue dependency graph and gates | Session 1 |
| `risk-register/` | One risk file per epic | Each epic |
| `validation/`, `decisions/` | One file per package, for example `validation/D1.md` | Package owner |
| `software/` `automation/` `hardware/` `power/` `cooling/` `electronics/` `digital-twin/` `manufacturing/` `safety/` `operations/` `subsea/` `space/` | Epics B–I, K–N | Session holding the epic's issues |

Start with [`architecture/index.md`](architecture/index.md) for the baseline and
[`roadmap/README.md`](roadmap/README.md) for what blocks what.

## Check everything

Python 3.11+ is enough; `jsonschema` checks record structure and the firmware tests need `cryptography`.

```bash
pip install jsonschema -r firmware/requirements.txt
```

```bash
python tools/check.py
```

That command validates the ledger, runs the unit tests, confirms that generated tables are current and
scans for private links. See [`CONTRIBUTING.md`](CONTRIBUTING.md) before changing anything.
