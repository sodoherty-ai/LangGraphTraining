"""Choose the embedding model for the whole course, in one place.

You don't need to change this file. Week 8, day 2 walks through it.

An embedding model turns text into a list of numbers, so a store can find
memories that mean something close to a question. Like the chat model, it
is chosen in your .env file:

    EMBEDDINGS_PROVIDER=words    # the default: built in, no setup, matches words only
    EMBEDDINGS_PROVIDER=ollama   # a real embedding model on your computer
    EMBEDDINGS_PROVIDER=openai   # OpenAI, or any OpenAI-compatible server

Then any code can do:

    from lanternfell.embeddings import memory_index

    store = InMemoryStore(index=memory_index())
"""

import math
import os
import re
import zlib

from dotenv import load_dotenv
from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings

# The model each provider uses unless EMBEDDINGS_MODEL in .env says otherwise.
# For Ollama, fetch it once first with: ollama pull nomic-embed-text
DEFAULT_MODELS = {
    'ollama': 'nomic-embed-text',
    'openai': 'text-embedding-3-small',
}
PROVIDERS = ['words', *DEFAULT_MODELS]

# Common words that say little about what a sentence means, so the
# built-in embedder leaves them out.
COMMON_WORDS = (
    'a an and are as at be by did do does for from has have he her his how i in is it its '
    'me my no not of on or our she so that the their them they this to was we were what '
    'when where which who why will with you your'
)
STOP_WORDS = set(COMMON_WORDS.split())


class WordEmbeddings(Embeddings):
    """A tiny embedder that needs no model, no key and no download.

    Each word (apart from the STOP_WORDS) adds 1 to one of `size` slots,
    chosen from the word itself. Two texts that share words get similar
    numbers, so search finds them. It only matches words, not meaning:
    'ale' and 'beer' look nothing alike to it. A real embedding model
    knows they're close. The course's tests use this one, because it
    gives the same numbers every time.
    """

    def __init__(self, size: int = 4096):
        self.size = size

    def embed_query(self, text: str) -> list[float]:
        slots = [0.0] * self.size
        for word in re.findall(r'[a-z]+', text.lower()):
            if word not in STOP_WORDS:
                # crc32, not hash(): Python's hash() changes every run.
                slots[zlib.crc32(word.encode()) % self.size] += 1.0

        length = math.sqrt(sum(value * value for value in slots)) or 1.0
        return [value / length for value in slots]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]


def get_embeddings() -> Embeddings:
    """Return the embedding model named by EMBEDDINGS_PROVIDER in .env."""
    load_dotenv()
    provider = os.getenv('EMBEDDINGS_PROVIDER', 'words').strip().lower()
    if provider not in PROVIDERS:
        raise ValueError(
            f'Set EMBEDDINGS_PROVIDER in your .env file to one of: {", ".join(PROVIDERS)}.'
        )

    if provider == 'words':
        return WordEmbeddings()

    model = os.getenv('EMBEDDINGS_MODEL') or DEFAULT_MODELS[provider]
    if model.strip().lower() in PROVIDERS:
        raise ValueError(
            f'EMBEDDINGS_MODEL is set to {model!r}, which is a provider. It should name a '
            f'model, like {DEFAULT_MODELS[provider]}. Leave it empty to use that default.'
        )

    if provider == 'ollama':
        return OllamaEmbeddings(model=model)

    # OpenAI, or an OpenAI-compatible server when OPENAI_BASE_URL is set, as
    # for the chat model. Other servers want plain text, not OpenAI's own
    # word pieces, so the length check that needs them is turned off.
    base_url = os.getenv('OPENAI_BASE_URL')
    if base_url:
        api_key = os.getenv('OPENAI_API_KEY') or 'not-needed'
        return OpenAIEmbeddings(
            model=model, base_url=base_url, api_key=api_key, check_embedding_ctx_length=False
        )

    if not os.getenv('OPENAI_API_KEY'):
        raise ValueError('Set OPENAI_API_KEY in your .env file to use openai embeddings.')

    return OpenAIEmbeddings(model=model)


def describe(embeddings: Embeddings) -> str:
    """A short name for an embedding model, like 'ollama, nomic-embed-text',
    so a program can say which one it's using."""
    if isinstance(embeddings, WordEmbeddings):
        return 'words, built in'

    provider = 'ollama' if isinstance(embeddings, OllamaEmbeddings) else 'openai'
    return f'{provider}, {embeddings.model}'


def memory_index(embeddings: Embeddings | None = None, fields: list[str] | None = None) -> dict:
    """The index settings for a store that searches by meaning.

    embed is the embedding model, dims is how many numbers it makes for
    each text (found by embedding one word), and fields says which parts
    of each saved dict to embed. The default is the 'text' key."""
    embeddings = embeddings or get_embeddings()
    dims = len(embeddings.embed_query('hello'))
    return {'embed': embeddings, 'dims': dims, 'fields': fields or ['text']}
