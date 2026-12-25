"""Offline reference models for advisory automation. Synthetic inputs only."""
import sys
from pathlib import Path

_REF = str(Path(__file__).resolve().parents[3] / "software" / "reference")
if _REF not in sys.path:
    sys.path.insert(0, _REF)
