"""Expert challenge B: the incident response agent. Yours to build.

Read the brief in this challenge's README.md first. The tests import
build_graph() from this file, so keep that name. Everything else is
your design. kit.py and lab.py are done for you.

From the challenge's folder:

    uv run starter/respond.py bad_deploy      # a recorded incident
    uv run starter/respond.py --live          # the lab, after lab.py up and break
    uv run pytest
"""


def build_graph(model, servers, *, max_steps=4, checkpointer=None):
    """Return the compiled incident response graph. The README's brief
    lists what it must do, and what the tests check."""
    raise NotImplementedError('Build the incident response graph.')


def main() -> None:
    """Respond to the incident named on the command line, asking before any
    fix: kit.RecordedIncident(name), or lab.Lab() when given --live."""
    raise NotImplementedError('Run your graph.')


if __name__ == '__main__':
    main()
