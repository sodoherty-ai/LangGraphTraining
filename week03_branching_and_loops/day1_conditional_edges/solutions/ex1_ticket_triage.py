"""Day 1, exercise 1: ticket triage. (Reference solution)

A help desk graph reads a support ticket and sends it to the right team:

    START -> read_ticket -> (route_ticket) -> refunds | engineering | general -> END

Write the router, then add the conditional edge in build_graph().

Check your work, from this day's folder:
    uv run pytest -k ex1
"""

from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph


class TicketState(TypedDict, total=False):
    ticket: str
    team: str
    reply: str


def read_ticket(state: TicketState) -> dict:
    return {'ticket': state['ticket'].lower()}


def refunds(state: TicketState) -> dict:
    return {'team': 'refunds', 'reply': 'Your refund request is with our refunds team.'}


def engineering(state: TicketState) -> dict:
    return {'team': 'engineering', 'reply': 'Thanks for the bug report. Engineering is on it.'}


def general(state: TicketState) -> dict:
    return {'team': 'general', 'reply': 'Thanks for getting in touch. We will reply soon.'}


def route_ticket(state: TicketState) -> Literal['refunds', 'engineering', 'general']:
    """Return the name of the node that should handle the ticket.

    'refund' anywhere in the ticket         -> 'refunds'
    otherwise 'error' or 'crash' anywhere   -> 'engineering'
    anything else                           -> 'general'

    The ticket is already lowercase by the time this runs. Refunds win,
    so 'refund please, the app crashed' goes to refunds.
    """
    ticket = state['ticket']
    if 'refund' in ticket:
        return 'refunds'

    if 'error' in ticket or 'crash' in ticket:
        return 'engineering'

    return 'general'


def build_graph() -> CompiledStateGraph:
    """The nodes and the other edges are done. Add ONE line: a conditional
    edge from 'read_ticket' that uses route_ticket."""
    builder = StateGraph(TicketState)
    builder.add_node(read_ticket)
    builder.add_node(refunds)
    builder.add_node(engineering)
    builder.add_node(general)
    builder.add_edge(START, 'read_ticket')
    builder.add_conditional_edges('read_ticket', route_ticket)
    builder.add_edge('refunds', END)
    builder.add_edge('engineering', END)
    builder.add_edge('general', END)
    return builder.compile()


if __name__ == '__main__':
    graph = build_graph()
    for ticket in ['I want a REFUND', 'The app shows an error', 'Love the game!']:
        print(graph.invoke({'ticket': ticket}))

    mermaid = graph.get_graph().draw_mermaid()
    out = Path(__file__).with_name('ticket_graph.md')
    out.write_text(f'# Ticket triage\n\n```mermaid\n{mermaid}```\n')
    print(f'Saved the drawing to {out.name}')
