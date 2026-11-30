"""Day 1 demo: your first call to an LLM.

Run it from this day's folder, after setting up .env:
    uv run demos/first_call.py

The numbered comments match the lesson.
"""

from lanternfell.llm import get_model

if __name__ == '__main__':
    # 1. One line gets the model you chose in .env.
    model = get_model()
    print('Using:', type(model).__name__)

    # 2. invoke() sends your text and waits for the reply.
    reply = model.invoke('In one sentence, what is a text adventure game?')

    # 3. The reply is a message. Its .text is what the model wrote.
    print('Reply:', reply.text)

    # 4. Every call is measured in tokens (small chunks of words), and
    #    tokens are what you pay for.
    print('Tokens:', reply.usage_metadata)
