"""Day 2, exercise 1: the herbalist.

Customers ask the herbalist of Grafholt what a herb is good for. Each
time, she looks it up in her great herbal, which takes a while. But
mint is good for the same things whoever asks, so she should only look
each herb up once in a while. Write the cache key, then build_graph().

    START -> look_up_herb (cached) -> serve -> END

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it:
    uv run exercises/ex1_the_herbalist.py
"""

import time
from typing import TypedDict

from langgraph.cache.memory import InMemoryCache
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import CachePolicy

READING_SECONDS = 0.5  # how long a look in the herbal takes
KEEP_SECONDS = 60  # how long the herbalist remembers what she read
HERBAL = {
    'mint': 'settles the stomach',
    'sage': 'sharpens the memory',
    'willow bark': 'eases aches and fevers',
}
CUSTOMERS = [
    ('Brin', 'mint'),
    ('Wren', 'Sage'),
    ('Aunt Hilde', 'mint'),
    ('Oskar', 'sage '),
    ('Marta', 'nightshade'),
]

pages_read: list[str] = []  # every herb looked up, for the tests


class ShopState(TypedDict, total=False):
    customer: str
    herb: str
    use: str
    reply: str


def look_up_herb(state: ShopState) -> dict:
    """Done for you. A slow look in the herbal."""
    herb = state['herb'].strip().lower()
    pages_read.append(herb)
    time.sleep(READING_SECONDS)
    return {'use': HERBAL.get(herb, '')}


def serve(state: ShopState) -> dict:
    """Done for you. The herbalist answers the customer."""
    herb = state['herb'].strip().lower()
    if not state['use']:
        return {'reply': f"Sorry, {state['customer']}, I don't sell {herb}."}

    return {'reply': f'{herb.capitalize()} {state["use"]}, {state["customer"]}.'}


def herb_key(state: ShopState) -> str:
    """The cache key for look_up_herb: the herb, with spaces stripped
    from both ends and in lower case, so 'Sage ' and 'sage' share a key.
    Leave the customer out: what a herb is good for doesn't depend on who asks."""
    return state['herb'].strip().lower()


def build_graph() -> CompiledStateGraph:
    """Add the node look_up_herb with
        cache_policy=CachePolicy(key_func=herb_key, ttl=KEEP_SECONDS)
    and the node serve. Then the edges: START to look_up_herb, then to
    serve, then to END.

    Compile with cache=InMemoryCache(), or the policy has nowhere to keep
    what it remembers."""
    policy = CachePolicy(key_func=herb_key, ttl=KEEP_SECONDS)

    builder = StateGraph(ShopState)
    builder.add_node('look_up_herb', look_up_herb, cache_policy=policy)
    builder.add_node('serve', serve)
    builder.add_edge(START, 'look_up_herb')
    builder.add_edge('look_up_herb', 'serve')
    builder.add_edge('serve', END)
    return builder.compile(cache=InMemoryCache())


def main() -> None:
    graph = build_graph()
    started = time.monotonic()
    for customer, herb in CUSTOMERS:
        result = graph.invoke({'customer': customer, 'herb': herb})
        print(f'  {result["reply"]}')

    print(f'{len(CUSTOMERS)} customers, {len(pages_read)} looks in the herbal, ', end='')
    print(f'{time.monotonic() - started:.1f} seconds.')


if __name__ == '__main__':
    main()
