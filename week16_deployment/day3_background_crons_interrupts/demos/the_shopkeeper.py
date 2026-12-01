"""Day 3 demo: the shopkeeper asks first.

Start the server first, in its own terminal, from this day's folder:
    uv run --directory demos langgraph dev --no-browser

Then run this in a second terminal, from this day's folder:
    uv run demos/the_shopkeeper.py

The shop graph stops with interrupt() to ask the player. The question
comes back with the run's result, and a second run answers it. The
numbered comments match the lesson.
"""

from langgraph_sdk import get_sync_client

SERVER_URL = 'http://127.0.0.1:2024'


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    thread_id = client.threads.create()['thread_id']

    # 8. A run that hits interrupt() stops, and its result holds the question.
    result = client.runs.wait(thread_id, 'shop', input={'item': 'lantern'})
    question = result['__interrupt__'][0]['value']

    # 9. The thread waits for the answer: its state shows the node waiting.
    state = client.threads.get_state(thread_id)
    print(f'The thread is waiting at: {state["next"]}')

    # 10. Answer with a Command, as in week 7, sent as a dict.
    answer = input(f'Shopkeeper: {question} ')
    result = client.runs.wait(thread_id, 'shop', command={'resume': answer})
    print(f'Shopkeeper: {result["reply"]}')


if __name__ == '__main__':
    main()
