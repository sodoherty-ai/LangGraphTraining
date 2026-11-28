"""Day 3, exercise 1: the tailor.

The tailor keeps one card for each customer: their name, size and
favourite colour. As customers chat, the model picks out anything new for
the card, and the card is updated, never thrown away and started again.

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel, Field

from hollowmere.llm import get_model

MAX_TURNS = 4
CARD = 'card'
CARD_PROMPT = (
    'You help a tailor keep a card for each customer. From what the customer just '
    'said, fill in only what they actually told you. Leave the rest empty.'
)
TAILOR_PROMPT = (
    'You are the tailor in Hollowmere. Chat with the customer about the clothes they '
    'want, in one or two short sentences. Use what is on their card.'
)


@dataclass
class Context:
    customer: str
    model: BaseChatModel


class Card(BaseModel):
    name: str | None = Field(default=None, description="The customer's name")
    size: str | None = Field(default=None, description='Their size: small, medium or large')
    colour: str | None = Field(default=None, description='Their favourite colour')


def card_namespace(customer: str) -> tuple[str, ...]:
    """Done for you. Where the customer's card is kept."""
    return ('tailor', customer.lower())


def update_card(card: dict, news: Card) -> dict:
    """Return a new card: everything in card, with each field of news that
    isn't None written over it.

    news.model_dump() turns news into a dict like {'name': 'Ada',
    'size': None, 'colour': 'green'}. Don't change the card you were
    given: build a new dict."""
    updated = dict(card)
    for field, value in news.model_dump().items():
        if value is not None:
            updated[field] = value
    return updated


def take_measure(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """A node. Update the customer's card in runtime.store from what they
    just said, and return {}.

    1. Get the card from the store, with card_namespace(customer) and the
       key CARD. If there is none yet, start from {}.
    2. Ask the model for a Card: runtime.context.model.with_structured_output(Card),
       invoked with [SystemMessage(CARD_PROMPT), HumanMessage(said)], where
       said is the text of the last message in the state.
    3. Put update_card(card, news) back under the same key."""
    namespace = card_namespace(runtime.context.customer)
    saved = runtime.store.get(namespace, CARD)
    card = saved.value if saved else {}
    said = state['messages'][-1].text
    extractor = runtime.context.model.with_structured_output(Card)
    news = extractor.invoke([SystemMessage(CARD_PROMPT), HumanMessage(said)])
    runtime.store.put(namespace, CARD, update_card(card, news))
    return {}


def reply(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. The tailor answers, with the card in the system prompt."""
    saved = runtime.store.get(card_namespace(runtime.context.customer), CARD)
    card = saved.value if saved else {}
    prompt = f'{TAILOR_PROMPT}\n\nThe card: {card}'
    answer = runtime.context.model.invoke([SystemMessage(prompt)] + state['messages'])
    return {'messages': [answer]}


def build_graph(store: BaseStore) -> CompiledStateGraph:
    """Done for you. START -> take_measure -> reply -> END."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(take_measure)
    builder.add_node(reply)
    builder.add_edge(START, 'take_measure')
    builder.add_edge('take_measure', 'reply')
    builder.add_edge('reply', END)
    return builder.compile(checkpointer=InMemorySaver(), store=store)


def main() -> None:
    graph = build_graph(InMemoryStore())
    context = Context(customer='customer', model=get_model())
    config = {'configurable': {'thread_id': 'fitting'}}
    print('Tell the tailor your name, size and favourite colour, a bit at a time.')
    print('Press Enter on an empty line to leave.\n')
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break
        result = graph.invoke({'messages': [HumanMessage(said)]}, config, context=context)
        print(f'Tailor: {result["messages"][-1].text}')
        print(f'  (the card: {graph.store.get(card_namespace(context.customer), CARD).value})\n')


if __name__ == '__main__':
    main()
