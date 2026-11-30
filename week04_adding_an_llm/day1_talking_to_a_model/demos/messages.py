"""Day 1 demo: messages, and why the model has no memory.

Run it from this day's folder:
    uv run demos/messages.py

The numbered comments match the lesson.
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from lanternfell.llm import get_model

if __name__ == '__main__':
    model = get_model()

    # 1. A SystemMessage sets the rules. A HumanMessage is what the user says.
    messages = [
        SystemMessage('You are Brom, a grumpy innkeeper. Answer in one short sentence.'),
        HumanMessage('Have you got a room for the night?'),
    ]
    reply = model.invoke(messages)
    print('Section 1 (in character):', reply.text)

    # 2. A second call knows nothing about the first one.
    reply = model.invoke([HumanMessage('What did I just ask you for?')])
    print("Section 2 (no history sent, so it can't know):", reply.text)

    # 3. To carry on a conversation, send the whole history every time,
    #    including the model's own earlier replies as AIMessages.
    history = [
        SystemMessage('You are Brom, a grumpy innkeeper. Answer in one short sentence.'),
        HumanMessage('Have you got a room for the night?'),
        AIMessage('One room left, and it costs five gold.'),
        HumanMessage('What did I just ask you for?'),
    ]
    reply = model.invoke(history)
    print('Section 3 (history sent, so it knows):', reply.text)
