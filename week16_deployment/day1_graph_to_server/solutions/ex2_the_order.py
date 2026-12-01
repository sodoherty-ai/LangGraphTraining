"""Day 1, exercise 2: order from the baker.

The baker is on the server now. Write the client side: open a tab for a
customer, place orders on it, and read back what's been ordered.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then, with the server from exercise 1 running in another terminal:
    uv run exercises/ex2_the_order.py
"""

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
ORDERS = ['Two loaves, please.', 'And a honey cake for my sister.']


def open_tab(client: SyncLangGraphClient) -> str:
    """Open a tab for a new customer: a new thread on the server. Use
    client.threads.create(), and return the new thread's 'thread_id'."""

    thread = client.threads.create()
    return thread['thread_id']


def place_order(client: SyncLangGraphClient, thread_id: str, order: str) -> str:
    """Run the baker once on the tab, and return her reply.

    Use client.runs.wait() with the thread_id, the graph's name 'baker',
    and input={'order': order}. It returns the final state, as a dict:
    return its 'reply'."""

    result = client.runs.wait(thread_id, 'baker', input={'order': order})
    return result['reply']


def orders_so_far(client: SyncLangGraphClient, thread_id: str) -> list[str]:
    """Return every order placed on the tab.

    client.threads.get_state(thread_id) returns the thread's state, as a
    dict. Its 'values' hold the graph's state: return the 'orders'."""

    state = client.threads.get_state(thread_id)
    return state['values']['orders']


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    thread_id = open_tab(client)
    for order in ORDERS:
        print(f'You: {order}')
        print('The baker is thinking...')
        print(f'Baker: {place_order(client, thread_id, order)}\n')

    print(f'On your tab: {orders_so_far(client, thread_id)}')


if __name__ == '__main__':
    main()
