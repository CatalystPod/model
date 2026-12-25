"""Shared helpers: canonical digests, UTC time, schema loading."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONTRACT_DIRS = (ROOT / "software" / "contracts", ROOT / "automation" / "contracts")


def canonical(obj) -> bytes:
    """Sorted-key, no-whitespace UTF-8 JSON. NaN and infinity are refused."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(obj, omit=("digest",)) -> str:
    if isinstance(obj, dict):
        obj = {k: v for k, v in obj.items() if k not in omit}
    return "sha256:" + hashlib.sha256(canonical(obj)).hexdigest()


def ts(text: str) -> datetime:
    """Parse an RFC 3339 timestamp. A timestamp without an offset is an error."""
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError(f"timestamp has no UTC offset: {text}")
    return value.astimezone(timezone.utc)


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def plus(text: str, seconds: float) -> str:
    return iso(ts(text) + timedelta(seconds=seconds))


def age_s(earlier: str, later: str) -> float:
    return (ts(later) - ts(earlier)).total_seconds()


def load(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def schema(name: str) -> dict:
    for folder in CONTRACT_DIRS:
        path = folder / f"{name}.schema.json"
        if path.exists():
            return load(path)
    raise FileNotFoundError(name)


def schema_errors(name: str, instance) -> list:
    """Return readable schema violations. Formats are checked by ts(), not here."""
    from jsonschema import Draft202012Validator
    found = Draft202012Validator(schema(name)).iter_errors(instance)
    return sorted(f"{'/'.join(map(str, e.path)) or '.'}: {e.message}" for e in found)


def merge(base, patch):
    """RFC 7396 JSON merge patch, used to keep negative fixtures small."""
    if not isinstance(patch, dict):
        return patch
    out = dict(base) if isinstance(base, dict) else {}
    for key, value in patch.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = merge(out.get(key), value)
    return out
