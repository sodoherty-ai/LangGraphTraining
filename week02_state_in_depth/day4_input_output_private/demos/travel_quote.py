"""Day 4 demo: input and output schemas.

Run it from this day's folder:
    uv run demos/travel_quote.py

A coach company quotes a price for a trip. The caller says where they
want to go and how many people are going. The graph works out the
distance and a price per person along the way, but the caller only
wants the final price and a message.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

DISTANCES = {'Lanternfell': 12, 'Stonebridge': 30, 'the coast': 55}


# 1. The OVERALL state: every key any node uses.
class QuoteState(TypedDict, total=False):
    destination: str
    party_size: int
    distance: int
    price_per_person: int
    price: int
    message: str


# 2. The INPUT schema: the only keys a caller can pass in.
class QuoteInput(TypedDict):
    destination: str
    party_size: int


# 3. The OUTPUT schema: the only keys invoke() returns.
class QuoteOutput(TypedDict):
    price: int
    message: str


def look_up_distance(state: QuoteState) -> dict:
    return {'distance': DISTANCES[state['destination']]}


def price_each(state: QuoteState) -> dict:
    return {'price_per_person': 2 * state['distance']}


def write_quote(state: QuoteState) -> dict:
    price = state['price_per_person'] * state['party_size']
    message = f'{state['party_size']} to {state['destination']}: {price} gold'
    return {'price': price, 'message': message}


def build_graph(with_schemas: bool) -> CompiledStateGraph:
    """Build the quote graph. with_schemas=True adds the input and output
    schemas, so you can see the difference."""
    if with_schemas:
        # 4. Pass the schemas as well as the overall state.
        builder = StateGraph(QuoteState, input_schema=QuoteInput, output_schema=QuoteOutput)
    else:
        builder = StateGraph(QuoteState)

    builder.add_sequence([look_up_distance, price_each, write_quote])
    builder.add_edge(START, 'look_up_distance')
    builder.add_edge('write_quote', END)
    return builder.compile()


if __name__ == '__main__':
    request = {'destination': 'Stonebridge', 'party_size': 3}

    # 5. Without schemas: every key comes back, including the working-out.
    print('Without schemas:', build_graph(with_schemas=False).invoke(request))

    # 6. With schemas: only the price and the message come back.
    print('With schemas:', build_graph(with_schemas=True).invoke(request))

    # 7. The input schema also shows what the graph accepts, and the output
    #    schema shows what it returns. Tools and other code can read these.
    graph = build_graph(with_schemas=True)
    print('Accepts:', list(graph.get_input_jsonschema()['properties']))
    print('Returns:', list(graph.get_output_jsonschema()['properties']))
