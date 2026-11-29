"""Day 2 demo: what the recursion limit counts, and RemainingSteps.

Run it from this day's folder:
    uv run demos/step_budget.py

Section 1 shows that the limit counts every step of the run, not the
repeats of one node. Section 2 shows a node that watches how many steps
are left, and finishes politely before the limit is reached.
"""

from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.managed import RemainingSteps

# ---------- Section 1: a washing machine that never finishes ----------

class WashState(TypedDict, total=False):
    load: str


def wash(state: WashState) -> dict:
    return {}


def rinse(state: WashState) -> dict:
    return {}


def spin(state: WashState) -> dict:
    return {}


def build_washer() -> CompiledStateGraph:
    """wash -> rinse -> spin -> wash -> ... with no way out."""
    builder = StateGraph(WashState)
    builder.add_node(wash)
    builder.add_node(rinse)
    builder.add_node(spin)
    builder.add_edge(START, 'wash')
    builder.add_edge('wash', 'rinse')
    builder.add_edge('rinse', 'spin')
    builder.add_edge('spin', 'wash')
    return builder.compile()


# ---------- Section 2: a robot vacuum that knows when to go home ----------

class VacuumState(TypedDict, total=False):
    rooms_cleaned: int
    status: str
    # 1. A managed value. LangGraph fills it in before each step with the
    #    number of steps left. You never set it yourself.
    remaining_steps: RemainingSteps


def clean(state: VacuumState) -> dict:
    return {'rooms_cleaned': state.get('rooms_cleaned', 0) + 1}


def dock(state: VacuumState) -> dict:
    return {'status': f'docked after {state["rooms_cleaned"]} rooms'}


# 2. The router reads remaining_steps. When only two are left, it sends
#    the robot home, so dock still has a step to run in.
def route_vacuum(state: VacuumState) -> Literal['clean', 'dock']:
    if state['remaining_steps'] <= 2:
        return 'dock'

    return 'clean'


def build_vacuum() -> CompiledStateGraph:
    builder = StateGraph(VacuumState)
    builder.add_node(clean)
    builder.add_node(dock)
    builder.add_edge(START, 'clean')
    builder.add_conditional_edges('clean', route_vacuum)
    builder.add_edge('dock', END)
    return builder.compile()


if __name__ == '__main__':
    # Section 1: with a limit of 7, the run stops after 7 steps in total.
    # wash only ran 3 times, so the limit isn't counting repeats of wash.
    washer = build_washer()
    steps = []
    try:
        for update in washer.stream({'load': 'socks'}, {'recursion_limit': 7}):
            steps.extend(update)
    except GraphRecursionError:
        print('Section 1:', ' -> '.join(steps))
        print(f'Section 1: {len(steps)} steps in total, and wash ran {steps.count("wash")} times')

    # Section 2: the same robot, with two different limits. No error either
    # time, because it goes home before the limit is reached.
    vacuum = build_vacuum()
    print('Section 2:', vacuum.invoke({}, {'recursion_limit': 6}))
    print('Section 2:', vacuum.invoke({}, {'recursion_limit': 10}))
