"""Day 2 demo: the two voices.

Start the server first, in its own terminal, from this day's folder:
    uv run --directory demos langgraph dev --no-browser

Then run this in a second terminal, from this day's folder:
    uv run demos/the_two_voices.py

One storyteller graph, two assistants: a cheerful voice and a gloomy one.
A listener's thread is found again by its metadata, and each tale is
streamed, so you see each step as it finishes. The numbered comments
match the lesson.
"""

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
VOICES = {'cheerful': 'cheerful, sunny', 'gloomy': 'gloomy, dramatic'}
LISTENER = 'Ada'
TOPIC = "a goose that steals the baker's pies"


# 2. An assistant is a graph plus its settings. The server keeps them, so
#    look for one by name before making it again.
def assistant_for(client: SyncLangGraphClient, name: str, style: str) -> str:
    found = client.assistants.search(graph_id='storyteller', name=name)
    if found:
        return found[0]['assistant_id']

    assistant = client.assistants.create('storyteller', context={'style': style}, name=name)
    print(f'Made the {name} assistant')
    return assistant['assistant_id']


# 3. Metadata labels a thread, so it can be found again: one per listener.
def thread_for(client: SyncLangGraphClient, listener: str) -> str:
    found = client.threads.search(metadata={'listener': listener})
    if found:
        print(f"Found {listener}'s thread")
        return found[0]['thread_id']

    print(f'Made a thread for {listener}')
    return client.threads.create(metadata={'listener': listener})['thread_id']


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    thread_id = thread_for(client, LISTENER)

    for name, style in VOICES.items():
        print(f'\nThe {name} storyteller:')
        assistant_id = assistant_for(client, name, style)

        # 4. stream() sends each step's update as soon as it finishes.
        for part in client.runs.stream(
            thread_id, assistant_id, input={'topic': TOPIC}, stream_mode='updates'
        ):
            if part.event == 'updates':
                for node, update in part.data.items():
                    print(f'  ({node} done)')
                    if 'tale' in update:
                        print(update['tale'])

    # 5. The thread keeps only the latest state: the gloomy tale.
    state = client.threads.get_state(thread_id)
    print(f"\nThe last plot on {LISTENER}'s thread: {state['values']['plot']}")


if __name__ == '__main__':
    main()
