"""Choose the chat model for the whole course, in one place.

You don't need to change this file. Week 4, day 1 walks through it.

Your choices live in a file called .env at the top of the repo (copy
.env.example to start). Then any code can do:

    from grafholt.llm import get_model

    model = get_model()
"""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from grafholt.waiting import WaitingTimer

# The model each provider uses unless LLM_MODEL in .env says otherwise.
# Small, cheap models are plenty for this course.
DEFAULT_MODELS = {
    'anthropic': 'claude-haiku-5-5',
    'openai': 'gpt-5-mini',
    'ollama': 'qwen3:8b',
}

# The setting in .env that holds each provider's API key. Ollama runs on
# your own computer, so it doesn't need one.
KEY_NAMES = {'anthropic': 'ANTHROPIC_API_KEY', 'openai': 'OPENAI_API_KEY'}

# Many other servers speak the same language as OpenAI (LM Studio, vLLM,
# llama.cpp, LiteLLM and others). Set OPENAI_BASE_URL to use one of them.
# A local server usually doesn't check the key, so this one is sent instead.
LOCAL_KEY = 'not-needed'

# Replies are capped at this many tokens, so a runaway answer can't cost much.
MAX_TOKENS = 1000

# Some Ollama models (granite4.2, qwen3) can "think" before they answer.
# Left unset, they think anyway but the thinking is thrown away, and it can
# use up all of MAX_TOKENS so the reply comes back empty. So thinking is
# off unless LLM_THINKING=true in .env. Only turn it on for a model that
# can think: llama3.2 has no thinking mode, and Ollama refuses the call.


def get_model(model_name: str = '') -> BaseChatModel:
    """Return a chat model for the provider named in .env.

    Pass a model_name to use that model instead of LLM_MODEL (week 14
    uses this for a backup model)."""

    # 1. Copy the settings from .env into the environment. Settings that are
    #    already in the environment win, so .env never overwrites them.
    load_dotenv()

    # 2. Which provider? Stop with a clear message if it's missing or unknown.
    provider = os.getenv('LLM_PROVIDER', '').strip().lower()
    if provider not in DEFAULT_MODELS:
        choices = ', '.join(DEFAULT_MODELS)
        raise ValueError(f'Set LLM_PROVIDER in your .env file to one of: {choices}.')

    # 3. Check the key is there now, rather than failing later on the first call.
    #    An OpenAI-compatible server (OPENAI_BASE_URL) doesn't need one.
    base_url = os.getenv('OPENAI_BASE_URL') if provider == 'openai' else None
    key_name = KEY_NAMES.get(provider)
    if key_name and not os.getenv(key_name) and not base_url:
        raise ValueError(f'Set {key_name} in your .env file to use {provider}.')

    # 4. Build the model. Each provider has its own class, but they all share
    #    the same methods, so the rest of your code never needs to know which.
    model = model_name or os.getenv('LLM_MODEL') or DEFAULT_MODELS[provider]
    if provider == 'anthropic':
        chat_model = ChatAnthropic(model=model, max_tokens=MAX_TOKENS)
    elif provider == 'openai' and base_url:
        api_key = os.getenv('OPENAI_API_KEY') or LOCAL_KEY
        chat_model = ChatOpenAI(
            model=model, base_url=base_url, api_key=api_key, max_tokens=MAX_TOKENS
        )
    elif provider == 'openai':
        chat_model = ChatOpenAI(model=model, max_tokens=MAX_TOKENS)
    else:
        thinking = os.getenv('LLM_THINKING', '').strip().lower() == 'true'
        chat_model = ChatOllama(model=model, num_predict=MAX_TOKENS, reasoning=thinking)

    # 5. Show a ticking timer while the model works, so a slow model never
    #    looks stuck. It's in waiting.py, and you don't need to read it yet.
    chat_model.callbacks = [WaitingTimer(model)]
    return chat_model


def get_backup_model() -> BaseChatModel:
    """Return the backup model, from LLM_BACKUP_MODEL in .env (week 14).

    It uses the same provider as get_model(). If LLM_BACKUP_MODEL is
    empty, it's the same model too: still a fresh second try."""
    load_dotenv()
    return get_model(os.getenv('LLM_BACKUP_MODEL', '').strip())
