"""Shared pytest setup for the whole course.

By default the tests check YOUR code (the files in each week's exercises/
folder, and the helpdesk/ package). Pass --solutions to run the same tests
against the reference solutions instead:

    uv run pytest week01_graphs_without_llm              # your work
    uv run pytest week01_graphs_without_llm --solutions  # reference answers
"""

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--solutions",
        action="store_true",
        default=False,
        help="Run the tests against the reference solutions instead of your exercises.",
    )


@pytest.fixture(scope="session")
def use_solutions(request) -> bool:
    return request.config.getoption("--solutions")

