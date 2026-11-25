"""Ticket triage graph. Helpdesk v0.1 (week 1).

Build this graph (spec in week01_graphs_without_llm/capstone.md):

    START -> normalise -> extract_order_id -> classify -> prioritise -> END

Check your work:
    uv run pytest week01_graphs_without_llm -k capstone
"""

from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

Category = Literal["billing", "technical", "general"]
Priority = Literal["low", "normal", "high"]


class TicketState(TypedDict, total=False):
    message: str  # what the customer typed, untouched
    text: str  # normalised copy used by the rules
    order_id: str | None
    category: Category
    priority: Priority


def normalise(state: TicketState) -> dict:
    # TODO
    raise NotImplementedError


def extract_order_id(state: TicketState) -> dict:
    # TODO
    raise NotImplementedError


def classify(state: TicketState) -> dict:
    # TODO
    raise NotImplementedError


def prioritise(state: TicketState) -> dict:
    # TODO
    raise NotImplementedError


def build_graph() -> CompiledStateGraph:
    # TODO
    raise NotImplementedError


def triage(message: str) -> TicketState:
    """Run a customer message through the triage graph and return the final state."""
    # TODO
    raise NotImplementedError
