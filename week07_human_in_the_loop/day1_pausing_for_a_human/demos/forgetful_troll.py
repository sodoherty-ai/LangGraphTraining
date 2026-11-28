"""Day 1 demo: the troll who forgets.

Run it from this day's folder, after troll_bridge.py:
    uv run demos/forgetful_troll.py

This is the same graph as troll_bridge.py, built without a checkpointer.
It still pauses and asks, but resuming fails on purpose: nothing was
saved, so there is nothing to carry on from.
"""

from langgraph.types import Command
from troll_bridge import build_graph

if __name__ == '__main__':
    # 2. No checkpointer this time.
    graph = build_graph()

    # The graph still pauses, and the question still comes back.
    result = graph.invoke({'password': '', 'outcome': ''})
    print('The troll asks:', result['__interrupt__'][0].value)
    answer = input('Your answer:    ').strip()

    # Resuming fails, because no save was made when the graph paused.
    try:
        graph.invoke(Command(resume=answer))
    except RuntimeError as error:
        print('Resuming fails:', error)
