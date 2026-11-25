import importlib
import importlib.util
import sys
from pathlib import Path

import pytest

WEEK_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = WEEK_DIR.parent


def load_module(path: Path):
    """Import a single .py file by path and return the module."""
    name = f"_course_{path.parent.parent.name}_{path.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def load(use_solutions):
    """Load an exercise by file name, e.g. load("day1_ex1_welcome")."""
    folder = WEEK_DIR / ("solutions" if use_solutions else "exercises")

    def _load(stem: str):
        return load_module(folder / f"{stem}.py")

    return _load


@pytest.fixture(scope="session")
def character(use_solutions):
    """Import hollowmere.character: yours, or this week's reference version."""
    root = WEEK_DIR / "solutions" / "capstone" if use_solutions else REPO_ROOT
    for name in [m for m in sys.modules if m == "hollowmere" or m.startswith("hollowmere.")]:
        del sys.modules[name]
    sys.path.insert(0, str(root))
    try:
        return importlib.import_module("hollowmere.character")
    finally:
        sys.path.remove(str(root))
