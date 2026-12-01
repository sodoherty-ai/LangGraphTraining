"""Day 4, exercise 2: the treasury, on a server of your own.

Grafholt's treasury keeps a purse of coins for every player. Write its
web API, with FastAPI. Then run it in a container, with its savings in a
Postgres container next to it, from compose.yaml.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then, from this day's folder:
    docker compose --env-file ../../.env -f exercises/compose.yaml up --build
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
from pydantic import BaseModel, Field


class PurseState(TypedDict, total=False):
    coins: Annotated[int, operator.add]  # each deposit is added to the purse
    deposits: Annotated[int, operator.add]  # how many deposits so far


class Deposit(BaseModel):
    """What a deposit request sends: a number of coins, more than 0."""

    coins: int = Field(gt=0)


def count_deposit(state: PurseState) -> dict:
    return {'deposits': 1}


def build_graph(checkpointer: BaseCheckpointSaver) -> CompiledStateGraph:
    """Done for you. The purse: START -> count_deposit -> END."""
    builder = StateGraph(PurseState)
    builder.add_node(count_deposit)
    builder.add_edge(START, 'count_deposit')
    builder.add_edge('count_deposit', END)
    return builder.compile(checkpointer=checkpointer)


def make_app(graph: CompiledStateGraph) -> FastAPI:
    """Return the treasury's web API. Each player's purse is a thread,
    with the player's name as its thread_id.

    1. POST /purses/{player}/deposit, which takes a Deposit as its body.
       Invoke the graph with {'coins': deposit.coins}, and the config
       {'configurable': {'thread_id': player}}. Return
           {'player': player, 'coins': the result's 'coins'}
    2. GET /purses/{player}. Get the graph's state for the player's
       thread. If its .values are empty, the player has no purse yet:
           raise HTTPException(status_code=404, detail=f'{player} has no purse')
       Otherwise return {'player': player, 'coins': the values' 'coins'}

    demos/guest_book.py shows the way."""

    app = FastAPI(title='The treasury')

    @app.post('/purses/{player}/deposit')
    def deposit(player: str, deposit: Deposit) -> dict:
        result = graph.invoke({'coins': deposit.coins}, {'configurable': {'thread_id': player}})
        return {'player': player, 'coins': result['coins']}

    @app.get('/purses/{player}')
    def purse(player: str) -> dict:
        state = graph.get_state({'configurable': {'thread_id': player}})
        if not state.values:
            raise HTTPException(status_code=404, detail=f'{player} has no purse')

        return {'player': player, 'coins': state.values['coins']}

    return app


def main() -> None:
    database_url = os.environ['DATABASE_URL']
    with PostgresSaver.from_conn_string(database_url) as checkpointer:
        checkpointer.setup()
        app = make_app(build_graph(checkpointer))
        uvicorn.run(app, host='0.0.0.0', port=8000)


if __name__ == '__main__':
    main()
