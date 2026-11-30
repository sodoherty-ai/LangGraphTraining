"""Day 1, exercise 1: the smithy. (Reference solution)

The smith's forge heats the metal, hammers it into shape, and quenches it
in cold water. That's a graph of its own. The smithy's order book uses
the forge as one step: take the order, forge the blade, hand it over.
Your code builds both graphs.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

FORGE_HEAT = 900  # degrees
WATER_HEAT = 20


class ForgeState(TypedDict):
    metal: str  # shared with the order
    heat: int  # the forge's own
    blade: str  # shared with the order


def heat_metal(state: ForgeState) -> dict:
    """Done for you."""
    print(f'  forge: heat the {state["metal"]} to {FORGE_HEAT} degrees')
    return {'heat': FORGE_HEAT}


def hammer(state: ForgeState) -> dict:
    """Done for you."""
    print(f'  forge: hammer the {state["metal"]} into a blade')
    return {'blade': f'a rough {state["metal"]} blade'}


def quench(state: ForgeState) -> dict:
    """Done for you."""
    print('  forge: quench the blade in cold water')
    return {'blade': state['blade'].replace('rough', 'tempered'), 'heat': WATER_HEAT}


def build_forge() -> CompiledStateGraph:
    """Build and compile the forge, with ForgeState:

    START -> heat_metal -> hammer -> quench -> END
    """
    builder = StateGraph(ForgeState)
    builder.add_node(heat_metal)
    builder.add_node(hammer)
    builder.add_node(quench)
    builder.add_edge(START, 'heat_metal')
    builder.add_edge('heat_metal', 'hammer')
    builder.add_edge('hammer', 'quench')
    builder.add_edge('quench', END)
    return builder.compile()


class OrderState(TypedDict):
    customer: str
    metal: str
    blade: str
    note: str


def take_order(state: OrderState) -> dict:
    """Done for you."""
    note = f'{state["customer"]} orders a {state["metal"]} blade.'
    print(f'take_order: {note}')
    return {'note': note}


def hand_over(state: OrderState) -> dict:
    """Done for you."""
    note = f'{state["customer"]} collects {state["blade"]}.'
    print(f'hand_over: {note}')
    return {'note': note}


def build_graph() -> CompiledStateGraph:
    """Build and compile the order book, with OrderState:

        START -> take_order -> forge -> hand_over -> END

    The forge node is the compiled graph from build_forge(), added with
    the name 'forge'."""
    builder = StateGraph(OrderState)
    builder.add_node(take_order)
    builder.add_node('forge', build_forge())
    builder.add_node(hand_over)
    builder.add_edge(START, 'take_order')
    builder.add_edge('take_order', 'forge')
    builder.add_edge('forge', 'hand_over')
    builder.add_edge('hand_over', END)
    return builder.compile()


def main() -> None:
    result = build_graph().invoke({'customer': 'Bram', 'metal': 'steel'})
    print(f'\nThe order: {result}')


if __name__ == '__main__':
    main()
