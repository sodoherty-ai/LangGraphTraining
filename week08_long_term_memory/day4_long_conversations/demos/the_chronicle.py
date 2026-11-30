"""Day 4 demo: the chronicle.

Run it from this day's folder, after setting up .env:
    uv run demos/the_chronicle.py

Chat with the town chronicler. Once the conversation gets long, the
oldest messages are summarised into a short chronicle, and removed from
the thread. The chronicler still knows what happened, from the summary,
but the thread stays small. The numbered comments match the lesson.
"""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, RemoveMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model
from lanternfell.notes import notes_block

MAX_TURNS = 8
MAX_MESSAGES = 6  # summarise once the thread holds more than this
KEEP = 2  # the newest messages, kept as they are
CHRONICLER_PROMPT = (
    'You are the chronicler of Lanternfell. Chat with the traveller about their '
    'journey in one or two short sentences.'
)
SUMMARY_PROMPT = (
    'Write a short summary of this conversation in three sentences at most, '
    'keeping every name, place and promise.'
)


@dataclass
class Context:
    model: BaseChatModel


# 1. The summary lives in the state, next to the messages, so the
#    checkpointer saves it on the thread.
class ChronicleState(MessagesState):
    summary: str


def reply(state: ChronicleState, runtime: Runtime[Context]) -> dict:
    # 2. The summary goes into the system prompt, so the model still knows
    #    what was said in the messages that were removed. It's fenced as
    #    notes, like day 3's memories: it was written from what people said.
    prompt = CHRONICLER_PROMPT
    if state.get('summary'):
        prompt += f'\n\nWhat was said earlier:\n{notes_block([state["summary"]])}'

    answer = runtime.context.model.invoke([SystemMessage(prompt)] + state['messages'])
    return {'messages': [answer]}


def route_after_reply(state: ChronicleState) -> str:
    return 'summarise' if len(state['messages']) > MAX_MESSAGES else END


def summarise(state: ChronicleState, runtime: Runtime[Context]) -> dict:
    old = state['messages'][:-KEEP]

    # 3. The old summary goes in too, so nothing from before it is lost.
    earlier = f'An earlier summary: {state["summary"]}\n\n' if state.get('summary') else ''
    lines = '\n'.join(f'{message.type}: {message.text}' for message in old)
    summary = runtime.context.model.invoke(
        [SystemMessage(SUMMARY_PROMPT), HumanMessage(earlier + lines)]
    )
    print(f'  (the chronicler writes up {len(old)} old messages: {summary.text})')

    # 4. RemoveMessage(id=...) tells the add_messages reducer to delete that
    #    message from the state. The old messages are gone from the thread.
    return {'summary': summary.text, 'messages': [RemoveMessage(id=message.id) for message in old]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(ChronicleState, context_schema=Context)
    builder.add_node(reply)
    builder.add_node(summarise)
    builder.add_edge(START, 'reply')
    builder.add_conditional_edges('reply', route_after_reply, ['summarise', END])
    builder.add_edge('summarise', END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    config = {'configurable': {'thread_id': 'journey'}}
    context = Context(model=get_model())
    print('Tell the chronicler about your journey: where you went, who you met.')
    print(f'Press Enter on an empty line to leave. The chronicle closes after {MAX_TURNS} turns.\n')
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        result = graph.invoke({'messages': [HumanMessage(said)]}, config, context=context)
        print(f'Chronicler: {result["messages"][-1].text}')
        print(f'  (the thread now holds {len(result["messages"])} messages)\n')


if __name__ == '__main__':
    main()
