"""Day 4 demo: the guest book, on a server of your own.

A small web server, made with FastAPI from week 9, that runs a graph and
saves every thread in Postgres. It runs in a container, next to a
Postgres container, from compose.yaml. From this day's folder:
    docker compose --env-file ../../.env -f demos/compose.yaml up --build

Then visit http://127.0.0.1:8000/docs. The numbered comments match the
lesson.
"""

import operator
import os
from typing import Annotated, TypedDict

import uvicorn
from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class GuestState(TypedDict, total=False):
    visits: Annotated[int, operator.add]


def sign(state: GuestState) -> dict:
    return {'visits': 1}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    builder = StateGraph(GuestState)
    builder.add_node(sign)
    builder.add_edge(START, 'sign')
    builder.add_edge('sign', END)
    return builder.compile(checkpointer=checkpointer)


# 1. The app gets the graph, so a test can pass one with an InMemorySaver.
def make_app(graph: CompiledStateGraph) -> FastAPI:
    app = FastAPI(title='The guest book')

    # 2. Each guest is a thread, like a thread on the LangGraph server.
    @app.post('/guests/{name}/visit')
    def visit(name: str) -> dict:
        result = graph.invoke({}, {'configurable': {'thread_id': name}})
        return {'name': name, 'visits': result['visits']}

    @app.get('/guests/{name}')
    def guest(name: str) -> dict:
        state = graph.get_state({'configurable': {'thread_id': name}})
        if not state.values:
            raise HTTPException(status_code=404, detail=f'{name} has never visited')

        return {'name': name, 'visits': state.values['visits']}

    return app


def main() -> None:
    # 3. Settings and secrets come from the environment, never from the code.
    database_url = os.environ['DATABASE_URL']

    # 4. PostgresSaver keeps every save in Postgres. setup() makes its tables,
    #    the first time, and does nothing after that.
    with PostgresSaver.from_conn_string(database_url) as checkpointer:
        checkpointer.setup()
        app = make_app(build_graph(checkpointer))

        # 5. 0.0.0.0 listens on every network, so it can be reached from
        #    outside its container. 127.0.0.1 would only hear itself.
        uvicorn.run(app, host='0.0.0.0', port=8000)


if __name__ == '__main__':
    main()
