"""Day 1 demo: ask the town crier, on the server.

Start the server first, in its own terminal, from this day's folder:
    uv run --directory demos langgraph dev --no-browser

Then run this in a second terminal, from this day's folder:
    uv run demos/ask_the_crier.py

The numbered comments match the lesson.
"""

from langgraph_sdk import get_sync_client

SERVER_URL = 'http://127.0.0.1:2024'
NEWS = ['The bridge reopens on Monday.', 'A pie contest at the harvest fair.']


def main() -> None:
    # 3. A client for the server. It knows the server's API, so you call
    #    methods instead of writing web requests by hand.
    client = get_sync_client(url=SERVER_URL)

    # 4. The server made an assistant for each graph in langgraph.json.
    for assistant in client.assistants.search():
        print(f'Assistant {assistant["name"]}, for the graph {assistant["graph_id"]}')

    # 5. A thread holds one conversation's saves, like a thread_id in week 6.
    thread = client.threads.create()
    thread_id = thread['thread_id']
    print(f'New thread: {thread_id}\n')

    # 6. A run: the graph runs once, on the server, on that thread.
    #    wait() waits for it to finish, and returns the final state.
    for news in NEWS:
        print(f'News: {news}')
        print('The crier is thinking...')
        result = client.runs.wait(thread_id, 'town_crier', input={'news': news})
        print(f'{result["announcement"]}\n')

    # 7. The server kept the thread's state, so it can be read back any time.
    state = client.threads.get_state(thread_id)
    print(f'Announcements on this thread: {len(state["values"]["announcements"])}')


if __name__ == '__main__':
    main()
