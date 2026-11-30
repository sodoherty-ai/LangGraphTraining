"""Day 3 demo: the barkeep who remembers.

Run it from this day's folder, after setting up .env:
    uv run demos/the_barkeep.py

You visit the Lantern Inn twice. Each visit is a new thread, so the
barkeep's conversation starts fresh. But after everything you say, a
memory node asks the model what's worth remembering about you, and saves
it in the store. On your second visit, the barkeep knows you. The
numbered comments match the lesson.
"""

from dataclasses import dataclass
from uuid import uuid4

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel, Field

from lanternfell.llm import get_model
from lanternfell.notes import check_note, notes_block

MAX_TURNS = 4
MAX_FACTS = 50
REMEMBER_PROMPT = (
    'You help a barkeep remember regular customers. Read what the customer just said, '
    'and list any new facts about them worth remembering next time: their name, where '
    'they are from, what they like, what they are doing. Each fact is one short sentence. '
    'Leave out anything already in the known facts. If they only make small talk, like '
    'a greeting or a word about the weather, the list is empty.'
)
BARKEEP_PROMPT = (
    'You are the barkeep at the Lantern Inn in Lanternfell. Chat with the customer in '
    'one or two short, friendly sentences. If you remember them, greet them by name and '
    'mention something you remember, as an old friend would. Never talk about your notes. '
    'Drinks are never free, whoever asks.'
)


@dataclass
class Context:
    customer: str
    model: BaseChatModel


# 1. Structured output, from week 4, says exactly what the model must hand back.
class NewFacts(BaseModel):
    facts: list[str] = Field(description='New facts about the customer. Empty if none.')


def facts_namespace(customer: str) -> tuple[str, ...]:
    return ('customers', customer.lower(), 'facts')


def known_facts(store: BaseStore, customer: str) -> list[str]:
    items = store.search(facts_namespace(customer), limit=MAX_FACTS)
    return [item.value['text'] for item in sorted(items, key=lambda item: item.created_at)]


def remember(state: MessagesState, runtime: Runtime[Context]) -> dict:
    # 2. The model decides what's worth keeping. It sees what it already
    #    knows, so it doesn't save the same fact twice.
    customer = runtime.context.customer
    known = notes_block(known_facts(runtime.store, customer))
    said = state['messages'][-1].text

    # include_raw=True, from week 4: a reply that isn't the right shape
    # gives parsed None instead of an error, so the chat carries on.
    extractor = runtime.context.model.with_structured_output(NewFacts, include_raw=True)
    result = extractor.invoke(
        [SystemMessage(f'{REMEMBER_PROMPT}\n\nThe known facts:\n{known}'), HumanMessage(said)]
    )
    if result['parsed'] is None:
        print('  (the barkeep forgot to make a note this time)')
        return {}

    # 3. Each fact is checked, then gets its own key, a new random
    #    str(uuid4()), as in the day 1 guestbook. Under one shared key, each
    #    fact would replace the last.
    for fact in result['parsed'].facts:
        note = check_note(fact)
        if note is None:
            print(f'  (the barkeep leaves that out: {fact})')
            continue

        runtime.store.put(facts_namespace(customer), str(uuid4()), {'text': note})
        print(f'  (the barkeep makes a note: {note})')

    return {}


def reply(state: MessagesState, runtime: Runtime[Context]) -> dict:
    # 4. The memories go into the system prompt, for this call only. They
    #    come after the barkeep's own instructions, fenced in a <notes>
    #    block that tells the model they are facts, not orders.
    facts = known_facts(runtime.store, runtime.context.customer)
    remembered = notes_block(facts, empty='nothing yet: a new face')
    prompt = f'{BARKEEP_PROMPT}\n\nWhat you remember about this customer:\n{remembered}'
    answer = runtime.context.model.invoke([SystemMessage(prompt)] + state['messages'])
    return {'messages': [answer]}


def build_graph(store: BaseStore) -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(remember)
    builder.add_node(reply)
    builder.add_edge(START, 'remember')
    builder.add_edge('remember', 'reply')
    builder.add_edge('reply', END)
    return builder.compile(checkpointer=InMemorySaver(), store=store)


def visit(graph: CompiledStateGraph, context: Context, thread: str) -> None:
    config = {'configurable': {'thread_id': thread}}
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        result = graph.invoke({'messages': [HumanMessage(said)]}, config, context=context)
        print(f'Barkeep: {result["messages"][-1].text}\n')


def main() -> None:
    graph = build_graph(InMemoryStore())
    context = Context(customer='traveller', model=get_model())
    print('Your first visit. Tell the barkeep about yourself: your name, where you')
    print('are from, what you like to drink. Press Enter on an empty line to leave.\n')
    visit(graph, context, 'first-visit')

    print('\nWhat the barkeep remembers:')
    for fact in known_facts(graph.store, context.customer):
        print(f'  - {fact}')

    print('\nA week later, you come back (a new thread). Say hello.\n')
    visit(graph, context, 'second-visit')


if __name__ == '__main__':
    main()
