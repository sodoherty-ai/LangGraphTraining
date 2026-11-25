"""Day 4 demo: drawing a graph.

Run it:
    uv run python week01_graphs_without_llm/demos/day4_draw_graph.py

Paste the Mermaid output into https://mermaid.live to see the picture,
or into a ```mermaid block in any markdown file (PyCharm and GitHub both
render it).
"""

from pathlib import Path

from day3_order_pipeline import graph

mermaid = graph.get_graph().draw_mermaid()
print(mermaid)

out = Path(__file__).with_name("order_pipeline.md")
out.write_text(f"# Order pipeline\n\n```mermaid\n{mermaid}```\n")
print(f"Wrote {out}")

# Two other options, both need extras so they are left as comments:
#
# 1. ASCII art in the terminal (needs: uv add --dev grandalf)
#    print(graph.get_graph().draw_ascii())
#
# 2. A PNG. This sends the diagram to the mermaid.ink web service:
#    Path("graph.png").write_bytes(graph.get_graph().draw_mermaid_png())
