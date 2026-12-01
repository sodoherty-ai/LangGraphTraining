"""Day 3, exercise 2: the ferryman.

The ferryman takes no one across until they've agreed to the fare. His
graph stops with interrupt() to ask. Write the client side: answer his
question, and find out if he's still waiting for an answer, for a
passenger who wandered off and came back.

Check your work, from this day's folder:
    uv run pytest -k ex2

Then, with the server running in another terminal (see village.py):
    uv run exercises/ex2_the_ferryman.py
"""

from collections.abc import Callable

from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'


def cross(
    client: SyncLangGraphClient, thread_id: str, place: str, answer_for: Callable[[str], str]
) -> str:
    """Ask the ferryman to cross to place, and return his last reply.

    1. Run the 'ferry' graph with client.runs.wait() on the thread, with
       input={'place': place}.
    2. If '__interrupt__' is in the result, he's asking a question: it's
       result['__interrupt__'][0]['value']. Get the passenger's answer
       with answer_for(question), and resume with another runs.wait() on
       the thread, with command={'resume': answer}, instead of input.
    3. Return the result's 'reply'."""

    result = client.runs.wait(thread_id, 'ferry', input={'place': place})
    if '__interrupt__' in result:
        question = result['__interrupt__'][0]['value']
        result = client.runs.wait(thread_id, 'ferry', command={'resume': answer_for(question)})

    return result['reply']


def waiting_question(client: SyncLangGraphClient, thread_id: str) -> str | None:
    """Return the question the ferryman is waiting on, or None.

    client.threads.get_state(thread_id) returns the state. Its 'tasks' is
    a list, and each task has a list of 'interrupts', each with a 'value'.
    Return the first interrupt's value you find, or None if there are no
    interrupts."""

    state = client.threads.get_state(thread_id)
    for task in state['tasks']:
        for waiting in task['interrupts']:
            return waiting['value']

    return None


def ask_the_passenger(question: str) -> str:
    return input(f'Ferryman: {question} ')


def main() -> None:
    client = get_sync_client(url=SERVER_URL)
    thread_id = client.threads.create()['thread_id']

    # A passenger asks, and wanders off before answering.
    client.runs.wait(thread_id, 'ferry', input={'place': 'the far bank'})
    print(f'Still waiting: {waiting_question(client, thread_id)}\n')

    # Another asks, and answers.
    thread_id = client.threads.create()['thread_id']
    print(f'Ferryman: {cross(client, thread_id, "Ashby", ask_the_passenger)}')
    print(f'Still waiting: {waiting_question(client, thread_id)}')


if __name__ == '__main__':
    main()
