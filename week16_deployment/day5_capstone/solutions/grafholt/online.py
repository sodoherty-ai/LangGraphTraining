"""Week 16 capstone: play Grafholt online. (Reference solution)

The terminal client: it plays on the LangGraph server, with your key, in
one of your save slots. Start the server first, in its own terminal,
from the top of the repo:
    uv run langgraph dev --no-browser

Then, in a second terminal, from the top of the repo:
    uv run -m grafholt.online ada          # play as ada, in slot one
    uv run -m grafholt.online ada two      # play as ada, in slot two
    uv run -m grafholt.online keeper report  # the keeper runs the nightly report

Check your work, from week16_deployment/day5_capstone:
    uv run pytest
"""

import os
import sys
from datetime import UTC, datetime

from dotenv import load_dotenv
from langgraph_sdk import get_sync_client
from langgraph_sdk.client import SyncLangGraphClient

SERVER_URL = 'http://127.0.0.1:2024'
DAWN = '0 6 * * *'  # six in the morning, every day, in UTC
QUIT_WORDS = ['', 'quit', 'q']
MAX_TURNS = 50


def key_for(player: str) -> str:
    """Done for you. The player's key, from PLAYER_KEYS in .env. A real
    player would type theirs in, or their app would keep it."""
    for pair in os.getenv('PLAYER_KEYS', '').split(','):
        name, _, key = pair.partition(':')
        if name.strip() == player:
            return key.strip()

    raise ValueError(f'Add a key for {player} to PLAYER_KEYS in your .env.')


def todays_quest(client: SyncLangGraphClient) -> str:
    """Done for you. The day's quest, from the server's store. If the
    cron hasn't posted today's yet, run daily_quest now, and wait for it."""
    item = client.store.get_item(('quests',), 'today')
    if item is None or item['value']['date'] != datetime.now(UTC).date().isoformat():
        quest = client.runs.wait(None, 'daily_quest', input={})['quest']
    else:
        quest = item['value']

    return f'{quest["text"]} Reward: {quest["reward"]} gold.'


# ---------- Step 4: a save slot, and a turn ----------


def save_for(client: SyncLangGraphClient, slot: str) -> str:
    """Step 4a. Return the thread_id of the player's save in this slot,
    making the save if it's new.

    Search for a thread with metadata {'slot': slot}. The server's auth
    only shows the player their own threads, so there's no need to say
    whose. If one is found, return its 'thread_id'. If not, make one with
    that metadata, and return its 'thread_id'."""

    found = client.threads.search(metadata={'slot': slot})
    if found:
        return found[0]['thread_id']

    return client.threads.create(metadata={'slot': slot})['thread_id']


def play_online(client: SyncLangGraphClient, thread_id: str, action: str) -> str:
    """Step 4b. Play one turn on the save, and return the game's reply.

    Run the 'game' graph with client.runs.wait() on the thread, with
    input={'action': action}, and multitask_strategy='reject', so a
    second move sent before the first is done is turned away. Return the
    result's 'reply'."""

    result = client.runs.wait(
        thread_id, 'game', input={'action': action}, multitask_strategy='reject'
    )
    return result['reply']


# ---------- Step 5: the daily quest, and the nightly report ----------


def schedule_daily_quest(client: SyncLangGraphClient) -> str:
    """Step 5a. Make sure the daily_quest graph runs every day at DAWN,
    and return the cron's 'cron_id'. Never make a second one.

    As on day 3: find the 'daily_quest' assistant with
    client.assistants.search(graph_id='daily_quest', name='daily_quest'),
    and look for its crons with client.crons.search(assistant_id=...).
    If there's one, return its 'cron_id'. If not, make one with
    client.crons.create('daily_quest', schedule=DAWN, input={}), and
    return its 'cron_id'."""

    assistant = client.assistants.search(graph_id='daily_quest', name='daily_quest')[0]
    crons = client.crons.search(assistant_id=assistant['assistant_id'])
    if crons:
        return crons[0]['cron_id']

    return client.crons.create('daily_quest', schedule=DAWN, input={})['cron_id']


def nightly_report(client: SyncLangGraphClient) -> str:
    """Step 5b. Run the nightly report in the background, and return it.

    1. Make a thread, and start a background run of 'nightly_report' on
       it, with input={}.
    2. print('The nightly report is running...')
    3. Wait for it with client.runs.join(), and return the result's
       'report'."""

    thread_id = client.threads.create()['thread_id']
    run = client.runs.create(thread_id, 'nightly_report', input={})
    print('The nightly report is running...')
    return client.runs.join(thread_id, run['run_id'])['report']


def play(client: SyncLangGraphClient, slot: str) -> None:
    """Done for you. Play turns until the player quits."""
    print(f'Quest of the day: {todays_quest(client)}')
    thread_id = save_for(client, slot)
    print(f'Playing in slot {slot}. Type quit to stop.\n')
    for _ in range(MAX_TURNS):
        action = input('> ').strip()
        if action.lower() in QUIT_WORDS:
            break

        print('The game master is thinking...')
        print(f'{play_online(client, thread_id, action)}\n')


def main() -> None:
    load_dotenv()
    player = sys.argv[1] if len(sys.argv) > 1 else 'ada'
    choice = sys.argv[2] if len(sys.argv) > 2 else 'one'
    client = get_sync_client(url=SERVER_URL, headers={'x-player-key': key_for(player)})

    schedule_daily_quest(client)
    if choice == 'report':
        print(nightly_report(client))
    else:
        play(client, choice)


if __name__ == '__main__':
    main()
