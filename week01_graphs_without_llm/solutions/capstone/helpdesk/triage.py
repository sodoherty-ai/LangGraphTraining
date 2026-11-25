"""Ticket triage graph. Helpdesk v0.1 (reference solution, end of week 1).

    START -> normalise -> extract_order_id -> classify -> prioritise -> END
"""

import re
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


ORDER_ID = re.compile(r"(?:\border(?:\s+(?:number|no\.?))?\s*#?\s*|#)(\d{4,6})\b")

BILLING_WORDS = ["refund", "charge", "charged", "invoice", "payment", "paid", "billing", "bill", "price"]
TECHNICAL_WORDS = [
    "error", "crash", "crashed", "crashes", "login", "log in", "password",
    "app", "website", "bug", "broken", "not working",
]  # fmt: skip
URGENT_WORDS = ["urgent", "asap", "immediately", "emergency", "right now"]


def _contains_any(text: str, phrases: list[str]) -> bool:
    """True if any phrase appears as whole words (so "app" doesn't match "happy")."""
    return any(re.search(rf"\b{re.escape(p)}\b", text) for p in phrases)


def normalise(state: TicketState) -> dict:
    return {"text": re.sub(r"\s+", " ", state["message"]).strip().lower()}


def extract_order_id(state: TicketState) -> dict:
    match = ORDER_ID.search(state["text"])
    return {"order_id": match.group(1) if match else None}


def classify(state: TicketState) -> dict:
    text = state["text"]
    if _contains_any(text, BILLING_WORDS):
        category = "billing"
    elif _contains_any(text, TECHNICAL_WORDS):
        category = "technical"
    else:
        category = "general"
    return {"category": category}


def prioritise(state: TicketState) -> dict:
    if _contains_any(state["text"], URGENT_WORDS):
        priority = "high"
    elif state["category"] == "general":
        priority = "low"
    else:
        priority = "normal"
    return {"priority": priority}


def build_graph() -> CompiledStateGraph:
    builder = StateGraph(TicketState)
    builder.add_sequence([normalise, extract_order_id, classify, prioritise])
    builder.add_edge(START, "normalise")
    builder.add_edge("prioritise", END)
    return builder.compile()


graph = build_graph()


def triage(message: str) -> TicketState:
    """Run a customer message through the triage graph and return the final state."""
    return graph.invoke({"message": message})
