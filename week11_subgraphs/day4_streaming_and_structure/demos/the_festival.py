"""Day 4 demo: the festival.

Run it from this day's folder, after setting up .env:
    uv run demos/the_festival.py

The harvest festival has two acts, and each is a subgraph: the juggler,
and the bard, who writes a verse with your model. The festival graph is
streamed with subgraphs=True, so you see every step inside each act, and
the bard's words as they're written. The numbered comments match the lesson.
"""

from dataclasses import dataclass
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

BARD_PROMPT = (
    'You are a bard at the harvest festival in Lanternfell, a misty fantasy village. '
    'Sing four short lines of verse about the topic. Reply with the verse only.'
)


@dataclass
class Context:
    model: BaseChatModel


class FestivalState(TypedDict):
    topic: str
    juggled: int
    verse: str


def toss(state: FestivalState) -> dict:
    return {'juggled': 3}


def catch(state: FestivalState) -> dict:
    return {}


def build_juggler() -> CompiledStateGraph:
    builder = StateGraph(FestivalState)
    builder.add_node(toss)
    builder.add_node(catch)
    builder.add_edge(START, 'toss')
    builder.add_edge('toss', 'catch')
    builder.add_edge('catch', END)
    return builder.compile()


def tune_lute(state: FestivalState) -> dict:
    return {}


def sing(state: FestivalState, runtime: Runtime[Context]) -> dict:
    asked = f'The topic: {state["topic"]}'
    reply = runtime.context.model.invoke([SystemMessage(BARD_PROMPT), HumanMessage(asked)])
    return {'verse': reply.text}


def build_bard() -> CompiledStateGraph:
    builder = StateGraph(FestivalState, context_schema=Context)
    builder.add_node(tune_lute)
    builder.add_node(sing)
    builder.add_edge(START, 'tune_lute')
    builder.add_edge('tune_lute', 'sing')
    builder.add_edge('sing', END)
    return builder.compile()


def open_gates(state: FestivalState) -> dict:
    return {}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(FestivalState, context_schema=Context)
    builder.add_node(open_gates)
    builder.add_node('juggler', build_juggler())
    builder.add_node('bard', build_bard())
    builder.add_edge(START, 'open_gates')
    builder.add_edge('open_gates', 'juggler')
    builder.add_edge('juggler', 'bard')
    builder.add_edge('bard', END)
    return builder.compile()


def who(namespace: tuple[str, ...]) -> str:
    # 2. An empty namespace is the festival itself. Inside a subgraph, the
    #    first part is the subgraph's node name and an id, like 'bard:1f0c...'.
    if not namespace:
        return 'festival'

    return namespace[0].split(':')[0]


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    singing = False

    # 1. subgraphs=True passes on the parts from inside each subgraph too.
    parts = graph.stream(
        {'topic': 'the first frost'},
        context=context,
        stream_mode=['updates', 'messages'],
        subgraphs=True,
        version='v2',
    )
    for part in parts:
        if part['type'] == 'messages':
            # 3. The bard's words, one piece at a time, as in week 9. The
            #    data is (chunk, metadata), and only the chunk is needed here.
            chunk = part['data'][0]
            if not singing:
                print(f'{who(part["ns"])} sings:')
                singing = True

            print(chunk.text, end='', flush=True)
        else:
            if singing:
                print()
                singing = False

            # 4. Each update says which node finished, and where.
            for node in part['data']:
                print(f'{who(part["ns"])}: {node}')


if __name__ == '__main__':
    main()
