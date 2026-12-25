"""Input register access. Every number used by a model comes from data/inputs.json."""
import csv, gzip, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLASSES = {"manufacturer", "measured", "assumption", "physical"}

def register():
    return json.loads((ROOT / "data/inputs.json").read_text())

def sources():
    return json.loads((ROOT / "data/sources.json").read_text())

class Inputs:
    """Base values with optional per-key overrides. `case` may be base, low or high."""
    def __init__(self, overrides=None, reg=None):
        self.reg = reg or register()
        self.over = dict(overrides or {})
        unknown = set(self.over) - set(self.reg)
        if unknown:
            raise KeyError(f"unknown inputs: {sorted(unknown)}")
    def __call__(self, key):
        return self.over[key] if key in self.over else self.reg[key]["base"]
    def at(self, **kw):
        """Copy with keys moved to a named case, e.g. at(low=['a'], high=['b'])."""
        o = dict(self.over)
        for case, keys in kw.items():
            for k in keys:
                o[k] = self.reg[k][case]
        return Inputs(o, self.reg)

def sensitivity(fn, keys, base=None):
    """One-at-a-time sensitivity: {key: (fn at low, fn at high)}, widest span first."""
    b = base or Inputs()
    out = {k: (fn(b.at(low=[k])), fn(b.at(high=[k]))) for k in keys}
    return dict(sorted(out.items(), key=lambda kv: -abs(kv[1][1] - kv[1][0])))

def weather(site):
    raw = gzip.decompress((ROOT / f"data/weather/{site}.csv.gz").read_bytes()).decode()
    return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(raw.splitlines())]

def manifest():
    return json.loads((ROOT / "data/weather/MANIFEST.json").read_text())
