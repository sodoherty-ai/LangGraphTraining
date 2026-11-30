"""Day 4, exercise 2: the toll bridge.

A troll guards the bridge over the Hollow river. Nobody crosses without
paying, and the troll always asks what you'll pay before it decides. On
the web, that question is an interrupt: the stream sends it to the page,
the player answers, and a second request resumes the graph.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then run it, and open http://127.0.0.1:8000 in your web browser:
    uv run exercises/ex2_the_toll_bridge.py
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from lanternfell.llm import get_model

TOLL_QUESTION = 'None crosses my bridge for free. What will you pay?'
TROLL_PROMPT = (
    'You are the grumpy troll who guards the bridge over the Hollow river. A traveller '
    'has offered a toll. Say in two short sentences whether you let them cross.'
)

# The web page. It's done for you.
PAGE = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>The toll bridge</title></head>
<body style="font-family: Georgia, serif; max-width: 40em; margin: 2em auto;">
  <h1>The toll bridge</h1>
  <button id="cross">Step onto the bridge</button>
  <p id="story" style="white-space: pre-wrap; font-size: 1.2em;"></p>
  <form id="answer" hidden>
    <span id="question"></span> <input id="reply"> <button>Pay</button>
  </form>
  <script>
    const thread = crypto.randomUUID();
    const story = document.getElementById('story');
    const form = document.getElementById('answer');

    function listen(address) {
      const source = new EventSource(address);
      source.addEventListener('words', (event) => {
        story.textContent += JSON.parse(event.data);
      });
      source.addEventListener('question', (event) => {
        document.getElementById('question').textContent = JSON.parse(event.data);
        form.hidden = false;
      });
      source.addEventListener('done', () => source.close());
    }

    document.getElementById('cross').onclick = () => {
      story.textContent = '';
      listen('/cross?thread=' + thread);
    };
    form.onsubmit = (event) => {
      event.preventDefault();
      form.hidden = true;
      const reply = document.getElementById('reply').value;
      story.textContent += 'You offer: ' + reply + '\\n';
      listen('/answer?thread=' + thread + '&reply=' + encodeURIComponent(reply));
    };
  </script>
</body>
</html>
"""


@dataclass
class Context:
    model: BaseChatModel


def ask_toll(state: MessagesState) -> dict:
    """Done for you. The graph stops here until the player answers."""
    offer = interrupt(TOLL_QUESTION)
    return {'messages': [HumanMessage(offer)]}


async def judge_toll(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. The troll decides."""
    messages = [SystemMessage(TROLL_PROMPT)] + state['messages']
    return {'messages': [await runtime.context.model.ainvoke(messages)]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> ask_toll -> judge_toll -> END."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(ask_toll)
    builder.add_node(judge_toll)
    builder.add_edge(START, 'ask_toll')
    builder.add_edge('ask_toll', 'judge_toll')
    builder.add_edge('judge_toll', END)
    return builder.compile(checkpointer=InMemorySaver())


async def bridge_events(
    graph: CompiledStateGraph, start: dict | Command, thread: str, context: Context
) -> AsyncIterator[ServerSentEvent]:
    """One run of the graph, from start, as events for the browser.

    Loop with async for over graph.astream(start, config, ...), where
    config is {'configurable': {'thread_id': thread}}, with
    context=context, stream_mode=['messages', 'updates'] and version='v2'.
    - For a 'messages' part, the data is (chunk, metadata). If the piece
      came from judge_toll, and its text isn't empty, yield
      ServerSentEvent(event='words', data=chunk.text).
    - For an 'updates' part whose data has the key '__interrupt__', yield
      ServerSentEvent(event='question', data=question), where question is
      part['data']['__interrupt__'][0].value.
    When the loop ends, yield ServerSentEvent(event='done', data='')."""
    config = {'configurable': {'thread_id': thread}}
    modes = ['messages', 'updates']
    async for part in graph.astream(
        start, config, context=context, stream_mode=modes, version='v2'
    ):
        if part['type'] == 'messages':
            chunk, metadata = part['data']
            if metadata['langgraph_node'] == 'judge_toll' and chunk.text:
                yield ServerSentEvent(event='words', data=chunk.text)

        elif '__interrupt__' in part['data']:
            question = part['data']['__interrupt__'][0].value
            yield ServerSentEvent(event='question', data=question)

    yield ServerSentEvent(event='done', data='')


def create_app(context: Context) -> FastAPI:
    """The page and /cross routes are done for you. Add the /answer route:

    @app.get('/answer', response_class=EventSourceResponse), on an
    async def that takes thread: str and reply: str. It resumes the same
    thread: loop with async for over
    bridge_events(graph, Command(resume=reply), thread, context), and
    yield each event."""
    app = FastAPI()
    graph = build_graph()

    @app.get('/', response_class=HTMLResponse)
    def page() -> str:
        return PAGE

    @app.get('/cross', response_class=EventSourceResponse)
    async def cross(thread: str) -> AsyncIterator[ServerSentEvent]:
        async for event in bridge_events(graph, {'messages': []}, thread, context):
            yield event

    @app.get('/answer', response_class=EventSourceResponse)
    async def answer(thread: str, reply: str) -> AsyncIterator[ServerSentEvent]:
        async for event in bridge_events(graph, Command(resume=reply), thread, context):
            yield event

    return app


def main() -> None:
    model = get_model()

    # The page shows the words as they come, so the server's terminal
    # doesn't need the waiting timer.
    model.callbacks = []
    app = create_app(Context(model=model))
    print('The troll is waiting. Open http://127.0.0.1:8000 in your web browser.')
    print('Press Ctrl+C to stop the server.\n')
    uvicorn.run(app, host='127.0.0.1', port=8000)


if __name__ == '__main__':
    main()
