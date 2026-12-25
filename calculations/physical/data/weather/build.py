"""Derive compact hourly weather from NREL TMY3 EPW files. Usage: build.py EPW_DIR"""
import csv, gzip, hashlib, io, json, pathlib, sys
SITES = {"chicago": "USA_IL_Chicago-OHare.Intl.AP.725300_TMY3", "phoenix": "USA_AZ_Phoenix-Sky.Harbor.Intl.AP.722780_TMY3", "tampa": "USA_FL_Tampa.Intl.AP.722110_TMY3"}
BASE = "https://raw.githubusercontent.com/NREL/EnergyPlus/develop/weather/"
def main(src):
    here, man = pathlib.Path(__file__).parent, {}
    for name, stem in SITES.items():
        raw = (pathlib.Path(src) / f"{stem}.epw").read_bytes()
        rows = list(csv.reader(io.StringIO(raw.decode("latin-1"))))
        loc, data = rows[0], rows[8:]
        out = io.StringIO(); w = csv.writer(out, lineterminator="\n")
        w.writerow("month day hour tdb_c tdp_c rh_pct p_pa ghi dni dhi".split())
        for r in data:
            w.writerow([r[1], r[2], r[3], r[6], r[7], r[8], r[9], r[13], r[14], r[15]])
        body = out.getvalue().encode()
        (here / f"{name}.csv.gz").write_bytes(gzip.compress(body, mtime=0))
        man[name] = dict(source=BASE + stem + ".epw", source_sha256=hashlib.sha256(raw).hexdigest(), csv_sha256=hashlib.sha256(body).hexdigest(), rows=len(data), lat=float(loc[6]), lon=float(loc[7]), tz=float(loc[8]), elev_m=float(loc[9]))
    (here / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n")
if __name__ == "__main__": main(sys.argv[1])
