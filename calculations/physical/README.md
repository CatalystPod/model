# Physical engineering calculations

Reproducible desk calculations behind `hardware/mechanical/`, `power/` and `cooling/`. Python 3.10 or later, standard library only, no network needed. Run from the repository root.

```bash
python3 calculations/physical/run.py            # recompute outputs, figures and document tables
python3 calculations/physical/run.py --check    # fail if any committed result is stale
python3 -m unittest tests/test_physical.py
```

| Path | Contents |
|---|---|
| `data/inputs.json` | Every input with base, low, high, unit, evidence class and source |
| `data/sources.json` | Source register. `excerpt` means seen through a search excerpt, not verified in the document |
| `data/weather/` | Hourly NREL TMY3 data for three sites, with hashes and the script that derived it |
| `physcalc/` | Models, one module per topic |
| `outputs/envelopes.json` | Candidate envelopes for other sessions |

## Evidence classes

- **manufacturer**: published by the maker or its catalogue.
- **measured**: published measurement on a stated configuration.
- **assumption**: a CatalystPod planning value that a qualified reviewer must replace or ratify.
- **physical**: constants and fluid or material properties.

To change an input, edit `inputs.json`, run `run.py`, and read the prose again. Tables and figures update themselves. Text does not.
