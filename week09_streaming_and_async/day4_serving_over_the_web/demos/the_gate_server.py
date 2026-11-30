"""Day 4 demo: the gatekeeper, on the web.

Run it from this day's folder, after setting up .env:
    uv run demos/the_gate_server.py

Then open http://127.0.0.1:8000 in your web browser and knock. The
gatekeeper's graph stops to ask who you are (an interrupt, from week 7),
and the page asks you. Your answer goes back to the server, which resumes
the graph and streams the gatekeeper's reply. Press Ctrl+C in the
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
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from lanternfell.llm import get_model

GATEKEEPER_PROMPT = (
    'You are the gruff gatekeeper of Lanternfell. A traveller has just told you who they '
    'are. Decide whether to let them in, and say so in two short sentences.'
)

# The web page. It's done for you: the lesson explains the parts that matter.
PAGE = """<!doctype html>
<html>
<head><meta charset="utf-8"><title>The gate</title></head>
<body style="font-family: Georgia, serif; max-width: 40em; margin: 2em auto;">
  <h1>The gate of Lanternfell</h1>
  <button id="knock">Knock on the gate</button>
  <p id="story" style="white-space: pre-wrap; font-size: 1.2em;"></p>
  <form id="answer" hidden>
    <span id="question"></span> <input id="reply"> <button>Answer</button>
  </form>
  <script>
    // Each visitor gets their own thread, so two people never share a gate.
    const thread = crypto.randomUUID();
    const story = document.getElementById('story');
    const form = document.getElementById('answer');

    function listen(address) {
      const source = new EventSource(address);
      source.addEventListener('words', (event) => {
        story.textContent += JSON.parse(event.data);
      });
      // 9. A question event shows the question, and waits for the player.
      source.addEventListener('question', (event) => {
        document.getElementById('question').textContent = JSON.parse(event.data);
        form.hidden = false;
      });
      source.addEventListener('done', () => source.close());
    }

    document.getElementById('knock').onclick = () => {
      story.textContent = '';
      listen('/knock?thread=' + thread);
    };
    form.onsubmit = (event) => {
      event.preventDefault();
      form.hidden = true;
      const reply = document.getElementById('reply').value;
      story.textContent += 'You: ' + reply + '\\n';
      // 10. The answer goes to its own route, which resumes the same thread.
      listen('/answer?thread=' + thread + '&reply=' + encodeURIComponent(reply));
    };
  </script>
</body>
</html>
"""


@dataclass
class Context:
    model: BaseChatModel


def ask_name(state: MessagesState) -> dict:
    name = interrupt('Who goes there?')
    return {'messages': [HumanMessage(name)]}


async def decide(state: MessagesState, runtime: Runtime[Context]) -> dict:
    messages = [SystemMessage(GATEKEEPER_PROMPT)] + state['messages']
    return {'messages': [await runtime.context.model.ainvoke(messages)]}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(MessagesState, context_schema=Context)
    builder.add_node(ask_name)
    builder.add_node(decide)
    builder.add_edge(START, 'ask_name')
    builder.add_edge('ask_name', 'decide')
    builder.add_edge('decide', END)

    # Week 7: an interrupt needs a checkpointer, to remember where it stopped.
    return builder.compile(checkpointer=InMemorySaver())


async def gate_events(
    graph: CompiledStateGraph, start: dict | Command, thread: str, context: Context
) -> AsyncIterator[ServerSentEvent]:
    """One run of the graph, from start, as events for the browser."""
    config = {'configurable': {'thread_id': thread}}
    modes = ['messages', 'updates']
    async for part in graph.astream(
        start, config, context=context, stream_mode=modes, version='v2'
    ):
        if part['type'] == 'messages':
            chunk, metadata = part['data']
            if metadata['langgraph_node'] == 'decide' and chunk.text:
                yield ServerSentEvent(event='words', data=chunk.text)

        # 6. When the graph stops on an interrupt, the 'updates' stream sends
        #    one last part, under the key '__interrupt__'.
        elif '__interrupt__' in part['data']:
            question = part['data']['__interrupt__'][0].value
            yield ServerSentEvent(event='question', data=question)

    # 7. Either way, the stream ends here: finished, or waiting for an answer.
    yield ServerSentEvent(event='done', data='')


def create_app(context: Context) -> FastAPI:
    app = FastAPI()
    graph = build_graph()

    @app.get('/', response_class=HTMLResponse)
    def page() -> str:
        return PAGE

    @app.get('/knock', response_class=EventSourceResponse)
    async def knock(thread: str) -> AsyncIterator[ServerSentEvent]:
        async for event in gate_events(graph, {'messages': []}, thread, context):
            yield event

    # 8. The answer resumes the same thread with Command(resume=...), as in
    #    week 7, and streams the rest.
    @app.get('/answer', response_class=EventSourceResponse)
    async def answer(thread: str, reply: str) -> AsyncIterator[ServerSentEvent]:
        async for event in gate_events(graph, Command(resume=reply), thread, context):
            yield event

    return app


def main() -> None:
    model = get_model()

    # The page shows the words as they come, so the server's terminal
    # doesn't need the waiting timer.
    model.callbacks = []
    app = create_app(Context(model=model))
    print('The gate is ready. Open http://127.0.0.1:8000 in your web browser.')
    print('Press Ctrl+C to stop the server.\n')
    uvicorn.run(app, host='127.0.0.1', port=8000)


if __name__ == '__main__':
    main()
