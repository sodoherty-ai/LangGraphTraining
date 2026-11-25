"""Acceptance tests for Helpdesk v0.1 (week 1 capstone).

    uv run pytest week01_graphs_without_llm -k capstone
"""

import pytest
from langgraph.graph.state import CompiledStateGraph


def test_build_graph_returns_compiled_graph(helpdesk):
    assert isinstance(helpdesk.build_graph(), CompiledStateGraph)


def test_graph_shape(helpdesk):
    edges = {(e.source, e.target) for e in helpdesk.build_graph().get_graph().edges}
    assert edges == {
        ("__start__", "normalise"),
        ("normalise", "extract_order_id"),
        ("extract_order_id", "classify"),
        ("classify", "prioritise"),
        ("prioritise", "__end__"),
    }


def test_original_message_is_kept(helpdesk):
    message = "  My ORDER   #1042\nhasn't arrived  "
    result = helpdesk.triage(message)
    assert result["message"] == message
    assert result["text"] == "my order #1042 hasn't arrived"


@pytest.mark.parametrize(
    ("message", "order_id"),
    [
        ("Where is order 1042?", "1042"),
        ("Order #55120 arrived damaged", "55120"),
        ("order number 998877 is late", "998877"),
        ("Re: order no. 7777", "7777"),
        ("Problem with #88231", "88231"),
        ("ORDER#4321 please help", "4321"),
        ("I've been a customer since 2024", None),
        ("order 12 is wrong", None),
        ("order 1234567 is wrong", None),
        ("Hello there", None),
        ("order 1111 and order 2222", "1111"),
    ],
)
def test_order_id(helpdesk, message, order_id):
    assert helpdesk.triage(message)["order_id"] == order_id


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("I want a refund for order 1042", "billing"),
        ("You charged me twice!", "billing"),
        ("Can I get a copy of my invoice?", "billing"),
        ("The app keeps crashing with an error", "technical"),
        ("I can't log in to the website", "technical"),
        ("My password reset link is broken", "technical"),
        ("The app is broken and I want a refund", "billing"),
        ("Do you ship to Ireland?", "general"),
        ("I'm so happy with my order", "general"),  # "happy" must not match "app"
        ("Is this approved?", "general"),  # nor "approved"
    ],
)
def test_category(helpdesk, message, category):
    assert helpdesk.triage(message)["category"] == category


@pytest.mark.parametrize(
    ("message", "priority"),
    [
        ("URGENT: charged twice for order 1042", "high"),
        ("I need this fixed ASAP, the app won't open", "high"),
        ("Please call me right now", "high"),
        ("I want a refund", "normal"),
        ("The website shows an error", "normal"),
        ("Do you sell gift cards?", "low"),
        ("Not urgently needed, but do you sell gift cards?", "low"),  # "urgently" is not "urgent"
    ],
)
def test_priority(helpdesk, message, priority):
    assert helpdesk.triage(message)["priority"] == priority


def test_full_ticket(helpdesk):
    result = helpdesk.triage("URGENT!!! Order #1042: you charged my card twice")
    assert {k: result[k] for k in ("order_id", "category", "priority")} == {
        "order_id": "1042",
        "category": "billing",
        "priority": "high",
    }
