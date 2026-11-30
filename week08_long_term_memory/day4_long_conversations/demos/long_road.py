"""Day 4 demo: the long road.

Run it from this day's folder. It doesn't need .env:
    uv run demos/long_road.py

A conversation on a long walk gets longer with every turn. This demo
trims it, so a model would only be sent the most recent part. No model
is called: you just see what would be sent. The numbered comments match
the lesson.
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately

SYSTEM_PROMPT = 'You are a guide walking with the player through Lanternfell.'
WALK = [
    ('We set off from the North Gate.', 'The gate creaks shut behind us.'),
    ('What is that sound?', 'Only crows, circling the wood.'),
    ('Into the Whispering Wood, then.', 'The trees close in. Keep to the path.'),
    ('I see the Old Ruins ahead.', 'Careful: the stones are loose.'),
    ('Is there a way down into the Crypt?', 'Yes, but they say it is trapped.'),
]


def show(title: str, messages: list) -> None:
    print(f'{title} ({len(messages)} messages):')
    for message in messages:
        print(f'  {message.type:<6} {message.text}')

    print()


if __name__ == '__main__':
    messages = [SystemMessage(SYSTEM_PROMPT)]
    for said, answered in WALK:
        messages += [HumanMessage(said), AIMessage(answered)]
    print(f'The whole walk has {len(messages)} messages.\n')

    # 1. trim_messages() keeps the end of the conversation. With
    #    token_counter=len, each message counts as one "token", so
    #    max_tokens is simply how many messages to keep.
    last_four = trim_messages(messages, max_tokens=4, token_counter=len, strategy='last')
    show('The last 4', last_four)

    # 2. include_system=True keeps the system prompt too, and it counts as
    #    one of the max_tokens. start_on='human' drops a reply that was cut
    #    off from its question, so the model never starts mid-exchange.
    trimmed = trim_messages(
        messages,
        max_tokens=4,
        token_counter=len,
        strategy='last',
        include_system=True,
        start_on='human',
    )
    show('With the system prompt, starting on a question', trimmed)

    # 3. A real limit is in tokens. count_tokens_approximately guesses them
    #    from the text, with no model needed.
    by_tokens = trim_messages(
        messages,
        max_tokens=80,
        token_counter=count_tokens_approximately,
        strategy='last',
        include_system=True,
        start_on='human',
    )
    show('About 80 tokens', by_tokens)

    # 4. Trimming makes a new, shorter list. The conversation itself is
    #    untouched, so nothing is lost.
    print(f'The whole walk still has {len(messages)} messages.')
