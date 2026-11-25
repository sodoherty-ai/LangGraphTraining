"""Shared pytest setup for the whole course.

You don't need to read or change this file.

By default the tests check YOUR code: the files in a day's exercises/
folder, and the hollowmere/ package at the top of the repo. Pass
--solutions to run the same tests against the reference answers instead:

    uv run pytest              # your work
    uv run pytest --solutions  # the reference answers
"""

import importlib
import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent


def pytest_addoption(parser):
    parser.addoption(
        '--solutions',
        action='store_true',
        default=False,
        help='Run the tests against the reference solutions instead of your exercises.',
    )


@pytest.fixture(scope='session')
def use_solutions(request) -> bool:
    return request.config.getoption('--solutions')


def _day_dir(request) -> Path:
    """The day folder that the running test file belongs to (the parent of tests/)."""
    return Path(request.path).resolve().parent.parent


@pytest.fixture
def load(request, use_solutions):
    """Load one of this day's exercises by file name, e.g. load('ex1_welcome')."""
    folder = _day_dir(request) / ('solutions' if use_solutions else 'exercises')

    def _load(stem: str):
        path = folder / f'{stem}.py'
        name = '_course_' + '_'.join(path.relative_to(REPO_ROOT).with_suffix('').parts)
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module

    return _load


@pytest.fixture
def capstone(request, use_solutions):
    """Import a hollowmere module: yours, or this day's reference version.

    Usage in a test: character = capstone('hollowmere.character')
    """
    root = _day_dir(request) / 'solutions' if use_solutions else REPO_ROOT

    def _import(module_name: str):
        stale = [loaded for loaded in sys.modules if loaded.split('.')[0] == 'hollowmere']
        for loaded in stale:
            del sys.modules[loaded]
        sys.path.insert(0, str(root))
        try:
            return importlib.import_module(module_name)
        finally:
            sys.path.remove(str(root))

    return _import
