"""CP-H2 acceptance rules, applied to features measured from an exported file.

Works on plain dictionaries, so it needs no CAD kernel. bench/interchange.py
extracts the dictionaries from real files.
"""
from . import units

TOL_MM = 0.01


def scale_suspect(expected, got):
    """Name the unit confusion when every bounding-box ratio is one known factor."""
    ratios = [g / e for e, g in zip(expected, got) if e]
    for name, f in {"inch read as mm": 1 / 25.4, "mm read as inch": 25.4, "m read as mm": 1e-3, "mm read as m": 1e3}.items():
        if all(abs(r / f - 1) < 1e-3 for r in ratios):
            return name
    return None


def check(manifest, measured, tol=TOL_MM):
    """Return a list of failure codes. Empty means the round trip kept what we rely on."""
    out = []
    lic = manifest.get("rights", {})
    if lic.get("redistribution_review") != "approved" or not lic.get("reviewer"):
        out.append("REDISTRIBUTION_NOT_REVIEWED")
    if manifest.get("length_unit") not in units.UNITS:
        out.append("UNIT_NOT_DECLARED")
    if measured.get("length_unit") is None:
        out.append("UNIT_LOST")
    elif measured["length_unit"] != manifest.get("length_unit"):
        out.append("UNIT_CHANGED")
    if measured.get("sha256") != manifest.get("sha256"):
        out.append("HASH_MISMATCH")
    if measured.get("revision_id") != manifest["revision_id"]:
        out.append("REVISION_LOST" if not measured.get("revision_id") else "REVISION_CHANGED")
    exp = manifest["features"]
    if any(abs(a - b) > tol for a, b in zip(exp["bbox_mm"], measured["bbox_mm"])):
        out.append("SILENT_SCALING" if scale_suspect(exp["bbox_mm"], measured["bbox_mm"]) else "ENVELOPE_CHANGED")
    if exp.get("volume_mm3") and abs(measured["volume_mm3"] / exp["volume_mm3"] - 1) > 1e-3:
        out.append("VOLUME_CHANGED")
    want, have = exp["holes"], list(measured.get("holes", []))
    if want and not have:
        out.append("HOLES_NOT_ANALYTIC")  # tessellated: no axis or diameter survives
    elif "SILENT_SCALING" not in out:
        def missing(points):
            return [w for w in points if not any(abs(w[0] - h[0]) <= tol and abs(w[1] - h[1]) <= tol and abs(w[2] - h[2]) <= tol for h in have)]
        if missing(want) or len(want) != len(have):
            w, h = exp["bbox_mm"][:2]
            flips = {"x": [[w - x, y, d] for x, y, d in want], "y": [[x, h - y, d] for x, y, d in want], "180": [[w - x, h - y, d] for x, y, d in want]}
            out.append("ORIENTATION_CHANGED" if any(not missing(p) for p in flips.values()) else "HOLE_MISALIGNED")
    return out


def mating_error(part_holes, panel_holes, offset):
    """Largest centre distance between a part's holes, moved by `offset`, and their panel holes."""
    worst = 0
    for x, y, _ in part_holes:
        worst = max(worst, min(((x + offset[0] - a) ** 2 + (y + offset[1] - b) ** 2) ** 0.5 for a, b, _ in panel_holes))
    return worst
