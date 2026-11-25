"""Stretch goal: `uv run python -m helpdesk "my order #1042 never arrived"`"""

import sys

from helpdesk.triage import triage

if len(sys.argv) < 2:
    sys.exit('usage: python -m helpdesk "customer message"')

result = triage(" ".join(sys.argv[1:]))
for key in ("order_id", "category", "priority"):
    print(f"{key:>9}: {result[key]}")
