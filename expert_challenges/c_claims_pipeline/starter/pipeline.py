"""Expert challenge C: the claims pipeline. Yours to build.

Read the brief in this challenge's README.md first. The tests import
build_graph() from this file, so keep that name. Everything else is
your design. kit.py is done for you.

From the challenge's folder:

    uv run starter/pipeline.py
    uv run pytest
"""


def build_graph(model, *, checkpointer=None):
    """Return the compiled claims pipeline. The README's brief lists what
    it must do, and what the tests check."""
    raise NotImplementedError('Build the claims pipeline.')


def main() -> None:
    """Process today's batch, ask a person about the doubtful claims, print the decisions."""
    raise NotImplementedError('Run your graph.')


if __name__ == '__main__':
    main()
