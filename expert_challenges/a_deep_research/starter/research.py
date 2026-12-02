"""Expert challenge A: the deep research agent. Yours to build.

Read the brief in this challenge's README.md first. The tests import
build_graph() from this file, and evals.py's three functions, so keep
those names. Everything else is your design. kit.py is done for you.

From the challenge's folder:

    uv run starter/research.py "Why did the Tacoma Narrows Bridge collapse?"
    uv run starter/research.py --offline "Why did the Tay Bridge fall?"
    uv run pytest
"""


def build_graph(model, library, *, budget_tokens=40_000, max_rounds=2, checkpointer=None):
    """Return the compiled research graph. The README's brief lists what
    it must do, and what the tests check."""
    raise NotImplementedError('Build the research graph.')


def main() -> None:
    """Ask a question, show the plan, approve or edit it, print the report.
    Use kit.Wikipedia(), or kit.RecordedLibrary() when --offline is given."""
    raise NotImplementedError('Run your graph.')


if __name__ == '__main__':
    main()
