"""Day 4, exercise 2: the ship's log.

The ferry captain keeps a log of every crossing, told by the passengers.
When the conversation gets long, the oldest messages are written up in
the log (a summary), and removed from the thread.

Check your work, from this day's folder:
    uv run pytest -k ex2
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
MAX_MESSAGES = 6
KEEP = 2
CAPTAIN_PROMPT = (
    'You are the ferry captain on the river at Lanternfell. Chat with the passenger '
    'in one or two short sentences.'
)
LOG_PROMPT = "Write up this conversation for the ship's log, in three sentences at most."


@dataclass
class Context:
    model: BaseChatModel


class LogState(MessagesState):
    log: str


def reply(state: LogState, runtime: Runtime[Context]) -> dict:
    """Done for you. The captain answers, with the log in the system prompt,
    fenced as notes as on day 3."""
    prompt = CAPTAIN_PROMPT
    if state.get('log'):
        prompt += f'\n\nThe log so far:\n{notes_block([state["log"]])}'

    answer = runtime.context.model.invoke([SystemMessage(prompt)] + state['messages'])
    return {'messages': [answer]}


def route_after_reply(state: LogState) -> str:
    """Return 'write_log' if the state holds more than MAX_MESSAGES
    messages, and END if not."""
    return 'write_log' if len(state['messages']) > MAX_MESSAGES else END


def write_log(state: LogState, runtime: Runtime[Context]) -> dict:
    """A node. Write the old messages up in the log, and remove them.

    The old messages are all but the last KEEP: state['messages'][:-KEEP].

    1. Make the text to write up: one line per old message,
       f'{message.type}: {message.text}', joined with '\\n'. If the state
       already has a log, put f'The log so far: {log}\\n\\n' in front.
    2. Invoke runtime.context.model with
       [SystemMessage(LOG_PROMPT), HumanMessage(text)].
    3. Return the reply's text as the new 'log', and in 'messages', a
       RemoveMessage(id=message.id) for each old message."""
    old = state['messages'][:-KEEP]
    lines = '\n'.join(f'{message.type}: {message.text}' for message in old)
    if state.get('log'):
        lines = f'The log so far: {state["log"]}\n\n{lines}'

    written = runtime.context.model.invoke([SystemMessage(LOG_PROMPT), HumanMessage(lines)])
    return {'log': written.text, 'messages': [RemoveMessage(id=message.id) for message in old]}


def build_graph() -> CompiledStateGraph:
    """START -> reply, then route_after_reply goes to write_log or END.
    write_log -> END. Compile with InMemorySaver() as the checkpointer."""
    builder = StateGraph(LogState, context_schema=Context)
    builder.add_node(reply)
    builder.add_node(write_log)
    builder.add_edge(START, 'reply')
    builder.add_conditional_edges('reply', route_after_reply, ['write_log', END])
    builder.add_edge('write_log', END)
    return builder.compile(checkpointer=InMemorySaver())


def main() -> None:
    graph = build_graph()
    config = {'configurable': {'thread_id': 'crossing'}}
    context = Context(model=get_model())
    print('Tell the captain about your travels. Press Enter on an empty line to leave.\n')
    for turn in range(MAX_TURNS):
        said = input('You say: ').strip()
        if not said:
            break

        result = graph.invoke({'messages': [HumanMessage(said)]}, config, context=context)
        print(f'Captain: {result["messages"][-1].text}')
        print(f'  (the thread holds {len(result["messages"])} messages)')
        if result.get('log'):
            print(f'  (the log: {result["log"]})')

        print()


if __name__ == '__main__':
    main()
