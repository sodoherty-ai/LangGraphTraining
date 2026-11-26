"""Day 2, exercise 2: a bouncing ball. (Reference solution)

A ball is dropped, and each bounce reaches three quarters of the last
height, until it stops. A high drop takes a lot of bounces. Write
drop_ball(), which gives up when the ball bounces for too long.

Check your work, from this day's folder:
    uv run pytest -k ex2
"""

from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class BallState(TypedDict, total=False):
    height: int
    bounces: int


def bounce(state: BallState) -> dict:
    return {'height': state['height'] * 3 // 4, 'bounces': state['bounces'] + 1}


def still_bouncing(state: BallState) -> Literal['bounce', '__end__']:
    if state['height'] > 0:
        return 'bounce'
    return END


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(BallState)
    builder.add_node(bounce)
    builder.add_edge(START, 'bounce')
    builder.add_conditional_edges('bounce', still_bouncing)
    return builder.compile()


def drop_ball(height: int, max_steps: int) -> int | None:
    """Drop the ball from `height`, and return how many times it bounced.

    Run the graph with {'height': height, 'bounces': 0}, and use
    `max_steps` as the recursion limit. If the graph raises
    GraphRecursionError, the ball bounced for too long: return None.

        drop_ball(100, 30)  ->  14
        drop_ball(100, 10)  ->  None
    """
    try:
        result = build_graph().invoke(
            {'height': height, 'bounces': 0}, {'recursion_limit': max_steps}
        )
    except GraphRecursionError:
        return None
    return result['bounces']


if __name__ == '__main__':
    print('From 100, with room for 30 steps:', drop_ball(100, 30))
    print('From 100, with room for 10 steps:', drop_ball(100, 10))
