"""Day 4 demo: what if you'd gone right?

Run it from this day's folder. It doesn't need .env:
    uv run demos/what_if.py

update_state() changes a save, as if a node had returned the change. Use
it on the newest save to edit the state, or on an old save to fork the
story. The numbered comments match the lesson.
"""

import operator
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class JourneyState(TypedDict):
    path: str  # 'left' or 'right'
    gold: Annotated[int, operator.add]
    ending: str


def pack(state: JourneyState) -> dict:
    return {'gold': 5}  # a few coins found in an old coat


def travel(state: JourneyState) -> dict:
    if state['path'] == 'left':
        return {'gold': -10, 'ending': 'A troll blocks the left path. You pay it 10 gold.'}

    return {'gold': 20, 'ending': 'The right path leads to a chest with 20 gold in it.'}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(JourneyState)
    builder.add_node(pack)
    builder.add_node(travel)
    builder.add_edge(START, 'pack')
    builder.add_edge('pack', 'travel')
    builder.add_edge('travel', END)
    return builder.compile(checkpointer=InMemorySaver())


if __name__ == '__main__':
    graph = build_graph()
    config = {'configurable': {'thread_id': 'journey'}}
    result = graph.invoke({'path': 'left', 'gold': 10}, config)
    print('Story:   ', result['ending'], '| gold', result['gold'])

    # 1. update_state() on the newest save edits it. The change goes through
    #    the reducers, as if a node had returned it, so the gold is added.
    graph.update_state(config, {'gold': 100})
    print('Cheat:   ', 'gold', graph.get_state(config).values['gold'])

    # 2. Find the save from before the travel, and change the path there.
    #    update_state() gives back the config of the new save it made.
    before_travel = next(
        snapshot for snapshot in graph.get_state_history(config) if snapshot.next == ('travel',)
    )
    fork = graph.update_state(before_travel.config, {'path': 'right'})

    # 3. Run on from the fork. The old save had no cheat in it, so the gold
    #    starts again from 15.
    result = graph.invoke(None, fork)
    print('What if: ', result['ending'], '| gold', result['gold'])

    # 4. The newest save is the fork now, but the first story is still there.
    endings = {snapshot.values.get('ending') for snapshot in graph.get_state_history(config)}
    print('Newest:  ', graph.get_state(config).values['ending'])
    print('Endings in the history:', sorted(ending for ending in endings if ending))
