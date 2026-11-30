"""Day 2 demo: the minstrels' contest.

Run it from this day's folder, after setting up .env:
    uv run demos/the_contest.py

A minstrel sings a verse about whatever you name, then a judge scores it.
Both are model calls, in two nodes, and both stream. The metadata on
each piece says which node it came from. The numbered comments match the
lesson.
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

MAX_ROUNDS = 3
MINSTREL_PROMPT = 'You are a minstrel at the Lantern Inn. Sing a four-line verse about the topic.'
JUDGE_PROMPT = (
    'You judge a minstrels contest. Score the last verse out of 10, with one short reason.'
)


@dataclass
class Context:
    model: BaseChatModel


def sing(state: MessagesState, runtime: Runtime[Context]) -> dict:
    verse = runtime.context.model.invoke([SystemMessage(MINSTREL_PROMPT)] + state['messages'])
    return {'messages': [verse]}


def judge(state: MessagesState, runtime: Runtime[Context]) -> dict:
    verse = state['messages'][-1].text
    score = runtime.context.model.invoke([SystemMessage(JUDGE_PROMPT), HumanMessage(verse)])
    return {'messages': [score]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(sing)
    builder.add_node(judge)
    builder.add_edge(START, 'sing')
    builder.add_edge('sing', 'judge')
    builder.add_edge('judge', END)
    return builder.compile()


def main() -> None:
    graph = build_graph()
    context = Context(model=get_model())
    print('Name a topic for the minstrel, like: the lantern festival.')
    print('Press Enter on an empty line to leave.\n')
    for contest_round in range(MAX_ROUNDS):
        topic = input('Topic: ').strip()
        if not topic:
            break

        start = {'messages': [HumanMessage(topic)]}
        speaking = None
        for chunk, metadata in graph.stream(start, context=context, stream_mode='messages'):
            # 4. metadata['langgraph_node'] is the node the piece came from.
            node = metadata['langgraph_node']
            if node != speaking:
                print(f'\n[{node}] ', end='', flush=True)
                speaking = node

            print(chunk.text, end='', flush=True)

        print('\n')


if __name__ == '__main__':
    main()
