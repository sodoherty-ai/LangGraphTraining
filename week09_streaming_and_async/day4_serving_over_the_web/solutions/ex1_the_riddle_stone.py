"""Day 4, exercise 1: the riddle stone.

On the hill above Lanternfell stands an old stone that speaks in riddles.
Now it has a web page: name a topic, and the stone's riddle appears in
your browser as it's written.

Check your work, from this day's folder:
    uv run pytest -k ex1

Then run it, and open http://127.0.0.1:8000 in your web browser:
    uv run exercises/ex1_the_riddle_stone.py
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from lanternfell.llm import get_model

STONE_PROMPT = 'You are an ancient talking stone. Ask a short riddle about the topic.'

# The web page. It's done for you.
PAGE = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>The riddle stone</title></head>
<body style="font-family: Georgia, serif; max-width: 40em; margin: 2em auto;">
  <h1>The riddle stone</h1>
  <form id="ask">
    A riddle about: <input id="topic" value="the moon"> <button>Ask the stone</button>
  </form>
  <p id="riddle" style="white-space: pre-wrap; font-size: 1.2em;"></p>
  <script>
    document.getElementById('ask').onsubmit = (event) => {
      event.preventDefault();
      const riddle = document.getElementById('riddle');
      riddle.textContent = '';
      const topic = encodeURIComponent(document.getElementById('topic').value);
      const source = new EventSource('/riddle?topic=' + topic);
      source.addEventListener('words', (event) => {
        riddle.textContent += JSON.parse(event.data);
      });
      source.addEventListener('done', () => source.close());
    };
  </script>
</body>
</html>
"""


@dataclass
class Context:
    model: BaseChatModel


async def speak(state: MessagesState, runtime: Runtime[Context]) -> dict:
    """Done for you. The stone asks its riddle."""
    messages = [SystemMessage(STONE_PROMPT)] + state['messages']
    return {'messages': [await runtime.context.model.ainvoke(messages)]}


def build_graph() -> CompiledStateGraph:
    """Done for you. START -> speak -> END."""
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(speak)
    builder.add_edge(START, 'speak')
    builder.add_edge('speak', END)
    return builder.compile()


async def riddle_events(
    graph: CompiledStateGraph, topic: str, context: Context
) -> AsyncIterator[ServerSentEvent]:
    """Yield the riddle as events for the browser.

    Loop with async for over graph.astream(), from
    {'messages': [HumanMessage(topic)]}, with context=context and
    stream_mode='messages'. For each piece whose text isn't empty, yield
    ServerSentEvent(event='words', data=chunk.text). When the loop ends,
    yield ServerSentEvent(event='done', data='')."""
    start = {'messages': [HumanMessage(topic)]}
    async for chunk, metadata in graph.astream(start, context=context, stream_mode='messages'):
        if chunk.text:
            yield ServerSentEvent(event='words', data=chunk.text)

    yield ServerSentEvent(event='done', data='')


def create_app(context: Context) -> FastAPI:
    """The page route is done for you. Add a second route, under it:

    @app.get('/riddle', response_class=EventSourceResponse), on an
    async def that takes topic: str. It loops with async for over
    riddle_events(graph, topic, context), and yields each event."""
    app = FastAPI()
    graph = build_graph()

    @app.get('/', response_class=HTMLResponse)
    def page() -> str:
        return PAGE

    @app.get('/riddle', response_class=EventSourceResponse)
    async def riddle(topic: str) -> AsyncIterator[ServerSentEvent]:
        async for event in riddle_events(graph, topic, context):
            yield event

    return app


def main() -> None:
    model = get_model()

    # The page shows the words as they come, so the server's terminal
    # doesn't need the waiting timer.
    model.callbacks = []
    app = create_app(Context(model=model))
    print('The stone is listening. Open http://127.0.0.1:8000 in your web browser.')
    print('Press Ctrl+C to stop the server.\n')
    uvicorn.run(app, host='127.0.0.1', port=8000)


if __name__ == '__main__':
    main()
