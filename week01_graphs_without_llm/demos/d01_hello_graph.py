"""Demo 1: the smallest useful graph.

Run it:
    uv run python week01_graphs_without_llm/demos/d01_hello_graph.py
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# 1. State: the shared data every node can read and update.
class GreetingState(TypedDict):
    name: str
    greeting: str


# 2. Nodes: plain functions. They receive the current state and return
#    a dict with ONLY the keys they want to change.
def make_greeting(state: GreetingState) -> dict:
    return {"greeting": f"Hello, {state['name']}!"}


# 3. Wire it up.
builder = StateGraph(GreetingState)
builder.add_node("make_greeting", make_greeting)
builder.add_edge(START, "make_greeting")
builder.add_edge("make_greeting", END)

# 4. Compile. The builder is a blueprint; the compiled graph is what runs.
graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({"name": "Simon"})
    print(result)
    # {'name': 'Simon', 'greeting': 'Hello, Simon!'}
