"""Day 4 demo: the bard, on the web.

Run it from this day's folder, after setting up .env:
    uv run demos/the_bard_server.py

Then open http://127.0.0.1:8000 in your web browser, name a topic, and
watch the bard's song appear as it's written. Press Ctrl+C in the
terminal to stop the server. The numbered comments match the lesson.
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

BARD_PROMPT = 'You are a bard at the Lantern Inn. Sing a four-line verse about the topic.'

# The web page. It's done for you: the lesson explains the part that matters.
PAGE = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>The bard</title></head>
<body style="font-family: Georgia, serif; max-width: 40em; margin: 2em auto;">
  <h1>The bard of the Lantern Inn</h1>
  <form id="ask">
    Sing about: <input id="topic" value="the lantern festival"> <button>Sing!</button>
  </form>
  <p id="song" style="white-space: pre-wrap; font-size: 1.2em;"></p>
  <script>
    document.getElementById('ask').onsubmit = (event) => {
      event.preventDefault();
      const song = document.getElementById('song');
      song.textContent = '';
      const topic = encodeURIComponent(document.getElementById('topic').value);
      // 4. EventSource opens the stream, and hands over each event as it arrives.
      const source = new EventSource('/sing?topic=' + topic);
      source.addEventListener('words', (event) => {
        song.textContent += JSON.parse(event.data);
      });
      // 5. Close it when the song is done, or the browser opens it again.
      source.addEventListener('done', () => source.close());
    };
  </script>
</body>
</html>
"""


@dataclass
class Context:
    model: BaseChatModel


async def sing(state: MessagesState, runtime: Runtime[Context]) -> dict:
    messages = [SystemMessage(BARD_PROMPT)] + state['messages']
    return {'messages': [await runtime.context.model.ainvoke(messages)]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(sing)
    builder.add_edge(START, 'sing')
    builder.add_edge('sing', END)
    return builder.compile()


def create_app(context: Context) -> FastAPI:
    # 1. A FastAPI app is a set of routes: an address, and the function
    #    that answers it.
    app = FastAPI()
    graph = build_graph()

    @app.get('/', response_class=HTMLResponse)
    def page() -> str:
        return PAGE

    # 2. response_class=EventSourceResponse makes this route a stream of
    #    server-sent events. topic comes from the address: /sing?topic=...
    @app.get('/sing', response_class=EventSourceResponse)
    async def sing_song(topic: str) -> AsyncIterator[ServerSentEvent]:
        start = {'messages': [HumanMessage(topic)]}
        async for chunk, metadata in graph.astream(start, context=context, stream_mode='messages'):
            if chunk.text:
                # 3. Each event goes to the browser the moment it's yielded.
                yield ServerSentEvent(event='words', data=chunk.text)

        yield ServerSentEvent(event='done', data='')

    return app


def main() -> None:
    model = get_model()

    # The page shows the words as they come, so the server's terminal
    # doesn't need the waiting timer.
    model.callbacks = []
    app = create_app(Context(model=model))
    print('The bard is ready. Open http://127.0.0.1:8000 in your web browser.')
    print('Press Ctrl+C to stop the server.\n')
    uvicorn.run(app, host='127.0.0.1', port=8000)


if __name__ == '__main__':
    main()
