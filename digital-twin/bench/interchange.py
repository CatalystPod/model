#!/usr/bin/env python3
"""Round-trip real files through OpenCascade, KiCad and OpenSCAD (CP-H2).

Needs cadquery-ocp, kicad-cli and openscad. Writes results/interchange.json.
These are software measurements of synthetic parts, not product evidence.
"""
import hashlib, json, re, subprocess, sys, tempfile
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from twin.interchange import check, mating_error  # noqa: E402

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

PANEL = [[45, 25, 3.2], [135, 25, 3.2], [135, 95, 3.2], [52, 95, 3.2], [170, 60, 12.5]]
BOARD = [[5, 5, 3.2], [95, 5, 3.2], [95, 75, 3.2], [12, 75, 3.2]]
OUT = Path(tempfile.mkdtemp(prefix="h2-"))


def cyl(x, y, d, h, z=-1):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), d / 2, h).Shape()


def plate(w, h, th, holes):
    s = BRepPrimAPI_MakeBox(float(w), float(h), float(th)).Shape()
    for x, y, d in holes:
        s = BRepAlgoAPI_Cut(s, cyl(x, y, d, th + 2)).Shape()
    return s


def transform(shape, **k):
    tr = gp_Trsf()
    if "scale" in k:
        tr.SetScale(gp_Pnt(0, 0, 0), k["scale"])
    elif "mirror_w" in k:
        tr.SetMirror(gp_Ax2(gp_Pnt(k["mirror_w"] / 2, 0, 0), gp_Dir(1, 0, 0)))
    else:
        tr.SetTranslation(gp_Vec(*k["move"]))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def write_step(shape, path, name, unit="MM"):
    w = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.unit", unit)
    Interface_Static.SetCVal_s("write.step.product.name", name)
    w.Transfer(shape, STEPControl_AsIs)
    assert w.Write(str(path)) == IFSelect_RetDone
    return path


def measure(shape):
    box = Bnd_Box(); BRepBndLib.AddOptimal_s(shape, box, False, False)
    a, b = box.CornerMin(), box.CornerMax()
    x0, y0, z0, x1, y1, z1 = a.X(), a.Y(), a.Z(), b.X(), b.Y(), b.Z()
    p = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, p)
    holes, ex = set(), TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current()) if hasattr(TopoDS, "Face_s") else TopoDS.Face(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Cylinder and f.Orientation() == TopAbs_REVERSED:
            c = s.Cylinder(); o = c.Axis().Location()
            holes.add((round(o.X() - x0, 4), round(o.Y() - y0, 4), round(2 * c.Radius(), 4)))
        ex.Next()
    return {"bbox_mm": [round(v, 4) for v in (x1 - x0, y1 - y0, z1 - z0)], "origin_mm": [round(v, 4) for v in (x0, y0, z0)],
            "volume_mm3": round(p.Mass(), 3), "holes": sorted(map(list, holes))}


def read_step(path):
    r = STEPControl_Reader(); assert r.ReadFile(str(path)) == IFSelect_RetDone
    r.TransferRoots()
    txt = Path(path).read_text(errors="replace")
    unit = "[in_i]" if re.search(r"CONVERSION_BASED_UNIT\s*\(\s*'INCH'", txt) else "mm" if re.search(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.", txt) else None
    m = re.search(r"PRODUCT\s*\(\s*'([^']*)'", txt)
    name = m.group(1) if m else ""  # OpenCascade appends " <counter>"; ids never contain spaces
    return {**measure(r.OneShape()), "length_unit": unit, "product_name": name, "revision_id": name.split()[0] if name.startswith("cp:rev:") else None,
            "schema": re.search(r"FILE_SCHEMA\s*\(\(\s*'([^']*)'", txt).group(1), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}


def manifest(rev, features, sha, unit="mm", review="approved"):
    return {"revision_id": rev, "length_unit": unit, "sha256": sha, "features": features,
            "rights": {"redistribution_review": review, "reviewer": "synthetic-reviewer" if review == "approved" else ""}}


cases = []


def case(name, expect, man, got, note=""):
    codes = check(man, got)
    cases.append({"case": name, "expected": sorted(expect), "reported": sorted(codes), "as_expected": sorted(codes) == sorted(expect), "note": note, "measured": {k: v for k, v in got.items() if k != "sha256"}})  # hash covers a timestamp


rp = "cp:rev:SYN-PANEL/A"
panel = plate(200, 120, 3, PANEL); fp = measure(panel)
f = write_step(panel, OUT / "panel.step", rp); g = read_step(f); case("panel, STEP mm", [], manifest(rp, fp, g["sha256"]), g)
f = write_step(panel, OUT / "panel_in.step", rp, "INCH"); g = read_step(f)
case("panel, STEP written in inch", ["UNIT_CHANGED"], manifest(rp, fp, g["sha256"]), g, "Geometry is right because the reader converts, but the declared unit changed.")
bad = transform(panel, scale=1 / 25.4)
g = read_step(write_step(bad, OUT / "panel_scaled.step", rp)); case("panel, inch numbers labelled mm", ["SILENT_SCALING", "VOLUME_CHANGED"], manifest(rp, fp, g["sha256"]), g)
g = read_step(write_step(transform(panel, mirror_w=200), OUT / "panel_mirror.step", rp)); case("panel, mirrored", ["ORIENTATION_CHANGED"], manifest(rp, fp, g["sha256"]), g, "Bounding box and volume are unchanged; only the hole pattern reveals it.")
moved = plate(200, 120, 3, [[45.3, 25, 3.2]] + PANEL[1:])
g = read_step(write_step(moved, OUT / "panel_moved.step", rp)); case("panel, one hole moved 0.3 mm", ["HOLE_MISALIGNED"], manifest(rp, fp, g["sha256"]), g)
g = read_step(write_step(panel, OUT / "panel_anon.step", "Open CASCADE STEP")); case("panel, revision not written", ["REVISION_LOST"], manifest(rp, fp, g["sha256"]), g)
g = read_step(OUT / "panel.step"); case("panel, no redistribution review", ["REDISTRIBUTION_NOT_REVIEWED"], manifest(rp, fp, g["sha256"], review="pending"), g)

rc = "cp:rev:SYN-CONN-M12/A"
conn = BRepAlgoAPI_Fuse(BRepPrimAPI_MakeBox(20.0, 20.0, 2.0).Shape(), cyl(10, 10, 12, 12, 2)).Shape()
conn = BRepAlgoAPI_Cut(conn, cyl(10, 10, 8, 20)).Shape(); fc = measure(conn)
g = read_step(write_step(conn, OUT / "conn.step", rc)); case("connector, STEP mm", [], manifest(rc, fc, g["sha256"]), g)

rb = "cp:rev:SYN-PCB-AGG/B"
brd = ROOT / "fixtures/cad/board.kicad_pcb"
log = subprocess.run(["kicad-cli", "pcb", "export", "step", "--force", "--board-only", "-o", str(OUT / "board.step"), str(brd)], capture_output=True, text=True)
gb = read_step(OUT / "board.step")
fb = {"bbox_mm": [100, 80, gb["bbox_mm"][2]], "volume_mm3": None, "holes": BOARD}
case("board, KiCad STEP against KiCad-frame datums", ["ORIENTATION_CHANGED", "REVISION_LOST"], manifest(rb, fb, gb["sha256"]), gb,
     "KiCad's y axis points down and STEP's points up; title-block revision is not carried into PRODUCT.")
fb2 = {**fb, "holes": [[x, 80 - y, d] for x, y, d in BOARD]}
case("board, KiCad STEP against converted datums", ["REVISION_LOST"], manifest(rb, fb2, gb["sha256"]), gb)

subprocess.run(["openscad", "-o", str(OUT / "panel.stl"), str(ROOT / "fixtures/cad/panel.scad")], capture_output=True, check=True)
pts = [tuple(map(float, m)) for m in re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", (OUT / "panel.stl").read_text())]
lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in zip(pts[::3], pts[1::3], pts[2::3])) / 6
stl = {"bbox_mm": [round(h - l, 4) for l, h in zip(lo, hi)], "volume_mm3": round(vol, 3), "holes": [], "length_unit": None, "revision_id": None,
       "sha256": hashlib.sha256((OUT / "panel.stl").read_bytes()).hexdigest(), "triangles": len(pts) // 3}
case("panel, OpenSCAD STL", ["HOLES_NOT_ANALYTIC", "REVISION_LOST", "UNIT_LOST"], manifest(rp, fp, stl["sha256"]), stl)

off = (40, 20)  # board corner on the panel
res = {"evidence_class": "software measurement of synthetic parts",
       "tools": {"cadquery-ocp": version("cadquery-ocp"), "kicad-cli": subprocess.run(["kicad-cli", "version"], capture_output=True, text=True).stdout.strip(),
                 "openscad": subprocess.run(["openscad", "--version"], capture_output=True, text=True).stderr.strip()},
       "tolerance_mm": 0.01,
       "board_to_panel_mm": {"KiCad file frame": round(mating_error(BOARD, PANEL, off), 4), "raw STEP frame, no conversion": round(mating_error(gb["holes"], PANEL, off), 4)},
       "cases": cases}
(ROOT / "bench/results/interchange.json").write_text(json.dumps(res, indent=1) + "\n")
for c in cases:
    print("ok  " if c["as_expected"] else "DIFF", c["case"], c["reported"])
print(res["tools"], res["board_to_panel_mm"], gb["bbox_mm"], gb["product_name"], gb["schema"], gb["origin_mm"])
sys.exit(not all(c["as_expected"] for c in cases))
