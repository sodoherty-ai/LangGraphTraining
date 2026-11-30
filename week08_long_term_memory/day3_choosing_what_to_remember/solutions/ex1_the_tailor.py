"""Day 3, exercise 1: the tailor.

The tailor keeps one card for each customer: their name, size and
favourite colour. As customers chat, the model picks out anything new for
the card, and the card is updated, never thrown away and started again.
Pydantic checks the card on its way into the store and out again, because
the store itself checks nothing.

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

from lanternfell.llm import get_model
from lanternfell.notes import notes_block

MAX_TURNS = 4
MAX_FIELD = 40  # a name or a colour is short, so a long one isn't saved
CARD = 'card'
CARD_PROMPT = (
    'You help a tailor keep a card for each customer. From what the customer just '
    'said, fill in only what they actually told you. Leave the rest empty.'
)
TAILOR_PROMPT = (
    'You are the tailor in Lanternfell. Chat with the customer about the clothes they '
    'want, in one or two short sentences. Use what is on their card.'
)


@dataclass
class Context:
    customer: str
    model: BaseChatModel


# max_length is checked by Pydantic, like the types: a card with a longer
# value is turned away, on the way in and on the way out of the store.
class Card(BaseModel):
    name: str | None = Field(None, max_length=MAX_FIELD, description="The customer's name")
    size: str | None = Field(
        None, max_length=MAX_FIELD, description='Their size: small, medium or large'
    )
    colour: str | None = Field(None, max_length=MAX_FIELD, description='Their favourite colour')


def card_namespace(customer: str) -> tuple[str, ...]:
    """Done for you. Where the customer's card is kept."""
    return ('tailor', customer.lower())


def load_card(store: BaseStore, customer: str) -> Card:
    """Get the customer's card from the store, checked by Pydantic.

    The store will hand back any dict that was put there, right or wrong.
    Get the item with card_namespace(customer) and the key CARD. If there
    is none, return an empty Card(). If there is, return
    Card.model_validate(item.value), which raises a ValidationError if
    the saved card has the wrong shape."""
    saved = store.get(card_namespace(customer), CARD)
    if saved is None:
        return Card()

    return Card.model_validate(saved.value)


def save_card(store: BaseStore, customer: str, card: Card) -> None:
    """Put the card in the store, under card_namespace(customer) and the
    key CARD. The store only takes dicts, so save card.model_dump()."""
    store.put(card_namespace(customer), CARD, card.model_dump())


def update_card(card: Card, news: Card) -> Card:
    """Return a new Card: the old card, with each field of news that isn't
    None written over it.

    news.model_dump(exclude_none=True) gives only the fields that have a
    value, like {'colour': 'green'}. Build the new card with
    Card.model_validate(), from card.model_dump() with those fields
    written over it, so the new card is checked too."""
    return Card.model_validate({**card.model_dump(), **news.model_dump(exclude_none=True)})


def take_measure(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """A node. Update the customer's card from what they just said, and
    return {}.

    1. Load the card with load_card(runtime.store, customer).
    2. Ask the model for a Card, with
       runtime.context.model.with_structured_output(Card, include_raw=True)
       invoked with [SystemMessage(CARD_PROMPT), HumanMessage(said)], where
       said is the text of the last message in the state. The news is
       result['parsed']. If it's None, the reply wasn't a Card (week 4,
       day 4), so leave the card as it is and return {}.
    3. Save update_card(card, news) with save_card()."""
    customer = runtime.context.customer
    card = load_card(runtime.store, customer)
    said = state['messages'][-1].text
    extractor = runtime.context.model.with_structured_output(Card, include_raw=True)
    result = extractor.invoke([SystemMessage(CARD_PROMPT), HumanMessage(said)])
    news = result['parsed']
    if news is None:
        return {}

    save_card(runtime.store, customer, update_card(card, news))
    return {}


def reply(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. The tailor answers, with the card in the system prompt,
    fenced as notes like the barkeep's memories."""
    card = load_card(runtime.store, runtime.context.customer)
    filled_in = [f'{field}: {value}' for field, value in card.model_dump().items() if value]
    prompt = f'{TAILOR_PROMPT}\n\nThe card:\n{notes_block(filled_in, empty="blank")}'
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
        print(f'  (the card: {load_card(graph.store, context.customer).model_dump()})\n')


if __name__ == '__main__':
    main()
