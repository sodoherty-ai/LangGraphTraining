"""Day 2, exercise 2: the bard's voices.

One bard graph, many voices. Make an assistant for each voice, reusing
it if the server has it already, then stream the bard's song, so the
listener sees each step as it finishes.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then, with the server running in another terminal (see inn.py):
    uv run exercises/ex2_the_bard.py
"""

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
VOICES = {'merry': 'merry, bouncing', 'mournful': 'slow, mournful'}
TOPIC = 'the night the inn ran out of cider'


def assistant_for(client: SyncLangGraphClient, name: str, style: str) -> str:
    """Return the assistant_id of the bard's assistant with this name.

    1. Look for it: client.assistants.search(graph_id='bard', name=name).
       If it finds any, return the first one's 'assistant_id'.
    2. If not, make it: client.assistants.create('bard',
       context={'style': style}, name=name), and return its
       'assistant_id'."""

    found = client.assistants.search(graph_id='bard', name=name)
    if found:
        return found[0]['assistant_id']

    return client.assistants.create('bard', context={'style': style}, name=name)['assistant_id']


def sing(client: SyncLangGraphClient, assistant_id: str, topic: str) -> str:
    """Stream the bard's song, and return it.

    Call client.runs.stream(None, assistant_id, input={'topic': topic},
    stream_mode='updates'). None means a run without a thread. Loop over
    the parts it yields. For each part whose .event is 'updates', loop
    over part.data.items(), which gives each node and its update:
        - print(f'  ({node} done)')
        - if 'song' is in the update, keep update['song']
    Return the song."""

    song = ''
    for part in client.runs.stream(
        None, assistant_id, input={'topic': topic}, stream_mode='updates'
    ):
        if part.event == 'updates':
            for node, update in part.data.items():
                print(f'  ({node} done)')
                if 'song' in update:
                    song = update['song']

    return song


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    for name, style in VOICES.items():
        print(f'The {name} bard:')
        print(sing(client, assistant_for(client, name, style), TOPIC))
        print()


if __name__ == '__main__':
    main()
