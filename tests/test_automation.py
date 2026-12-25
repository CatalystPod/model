"""Runs automation/tests from the shared CI folder."""
from pathlib import Path


def load_tests(loader, tests, pattern):
    folder = str(Path(__file__).resolve().parents[1] / "automation" / "tests")
    return type(loader)().discover(folder, "test_*.py", folder)
