"""Weeks 11 and 12 capstones: a modular game. (Reference solution)

Grafholt is one small graph now. It decides who handles what the
player typed: the game's turn, the rules expert, or the regulars at the
Lantern Inn. Each one is a graph you built in an earlier week, used
here as a subgraph:

    START -> (route_input) -> play_turn -> END    week 8's turn, added as a node
                           -> ask_rules -> END    week 10's rules expert, called from a node
                           -> talk -> END         week 12's cast, called from a node

Type a question, ending with a question mark, and the rules expert
answers it, in the middle of a game. From week 12, type say and your
words at the North Gate, and the regulars at the inn answer.

Check your work, from week11_subgraphs/day5_capstone or
week12_multi_agent/day5_capstone:
    uv run pytest

Play it, from the top of the repo:
    uv run -m grafholt
"""

from dataclasses import dataclass
from typing import Literal

from langchain_core.vectorstores import VectorStoreRetriever
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore

from grafholt import cast, memory, rules
from grafholt.choices import show_question
from grafholt.memory import MemoryState
from grafholt.saves import Context, slot_config


@dataclass
class WorldContext(Context):
    """Week 6's context, with the model, plus the rulebook for the rules expert."""

    retriever: VectorStoreRetriever | None = None


def build_turn_graph() -> CompiledStateGraph:
    """Done for you. Week 8's turn graph, START -> play_turn -> END.

    It's compiled with no checkpointer and no store: as a subgraph, it
    uses the main graph's."""
    builder = StateGraph(MemoryState, context_schema=Context)
    builder.add_node(memory.play_turn)
    builder.add_edge(START, 'play_turn')
    builder.add_edge('play_turn', END)
    return builder.compile()


# ---------- Step 1: who handles it? ----------


def is_question(text: str) -> bool:
    """Step 1a. True if the text, with spaces at either end removed, ends
    with a question mark."""
    return text.strip().endswith('?')


def route_input(state: MemoryState) -> Literal['talk', 'ask_rules', 'play_turn']:
    """Step 1b. A router. 'ask_rules' if the player's action is a
    question, and 'play_turn' if not. (Week 12 adds 'talk', first, for
    words to the regulars at the inn.)"""
    if cast.is_talk(state['action']):
        return 'talk'

    if is_question(state['action']):
        return 'ask_rules'

    return 'play_turn'


# ---------- Step 2: the rules expert, called from a node ----------


def ask_rules(state: MemoryState, runtime: Runtime[WorldContext]) -> dict:
    """Step 2. A node. Ask the rules expert the player's question.

    The question is state['action']. The model and the retriever are in
    runtime.context.

    Without a model (it's None), there's no answer, only the rules that
    match best, as week 10's main() printed them. Call
    retriever.invoke(question). The reply starts with the line
    'The rules that match best:', then one line for each rule:
        f'  ({rules.label(rule)}) {rule.page_content}'
    all joined with '\\n'.

    With a model, translate in and out, as on day 2:
    1. The rules expert's context is rules.Context, with the model and
       the retriever.
    2. Invoke rules.build_graph() with {'question': question}, and that
       context.
    3. The reply starts with f'Rules expert: {answer}', using the
       result's answer. Then comes a line for each label in the result's
       'cited': f'  See {label}'. Join them with '\\n'.

    Return {'reply': reply}, and nothing else. Asking about the rules
    isn't a turn, so the explorer doesn't change."""
    question = state['action']
    model, retriever = runtime.context.model, runtime.context.retriever
    if model is None:
        lines = ['The rules that match best:']
        for rule in retriever.invoke(question):
            lines.append(f'  ({rules.label(rule)}) {rule.page_content}')

        return {'reply': '\n'.join(lines)}

    context = rules.Context(model=model, retriever=retriever)
    result = rules.build_graph().invoke({'question': question}, context=context)
    lines = [f'Rules expert: {result["answer"]}']
    for label in result['cited']:
        lines.append(f'  See {label}')

    return {'reply': '\n'.join(lines)}


# ---------- Step 3: the main graph ----------


def build_graph(checkpointer: BaseCheckpointSaver, store: BaseStore) -> CompiledStateGraph:
    """Step 3. The main graph, with MemoryState and context_schema=WorldContext:

        START -> (route_input) -> play_turn or ask_rules
        play_turn -> END
        ask_rules -> END

    play_turn is build_turn_graph(), added as a node named 'play_turn'.
    That's the name week 6's node had, so new_game(), load_game(), undo()
    and week 7's questions all keep working. Use add_conditional_edges()
    from START, with route_input.

    Compile it with the checkpointer and the store. (Week 12 adds
    cast.talk as a node, with an edge to END.)"""
    builder = StateGraph(MemoryState, context_schema=WorldContext)
    builder.add_node('play_turn', build_turn_graph())
    builder.add_node(ask_rules)
    builder.add_node(cast.talk)
    builder.add_conditional_edges(START, route_input)
    builder.add_edge('play_turn', END)
    builder.add_edge('ask_rules', END)
    builder.add_edge('talk', END)
    return builder.compile(checkpointer=checkpointer, store=store)


# ---------- Step 4: play, with the rules expert's progress ----------


def play(graph: CompiledStateGraph, slot: str, action: str, context: WorldContext) -> str:
    """Step 4. Play what the player typed in the slot, printing the rules
    expert's progress as it works. Return what the player should see.

    Stream {'action': action} with slot_config(slot), context=context,
    stream_mode='updates', subgraphs=True and version='v2'. For each part:

    - From inside ask_rules (part['ns'] isn't empty, and its first entry
      starts with 'ask_rules:'): for each node in part['data'] that's in
      rules.PROGRESS, print(f'  {rules.PROGRESS[node]}'). Skip other
      parts from inside subgraphs.
    - From the main graph (part['ns'] is empty): if the data has the key
      '__interrupt__', the turn is paused on a question. Keep
      show_question(part['data']['__interrupt__'][0].value). If not, the
      data is {node: update}: keep the update's 'reply'.

    Return the question if there was one, and the reply if not."""
    question, reply = None, ''
    parts = graph.stream(
        {'action': action},
        slot_config(slot),
        context=context,
        stream_mode='updates',
        subgraphs=True,
        version='v2',
    )
    for part in parts:
        namespace, data = part['ns'], part['data']
        if namespace:
            if namespace[0].startswith('ask_rules:'):
                for node in data:
                    if node in rules.PROGRESS:
                        print(f'  {rules.PROGRESS[node]}')
        elif '__interrupt__' in data:
            question = show_question(data['__interrupt__'][0].value)
        else:
            for update in data.values():
                reply = update['reply']

    return question or reply
