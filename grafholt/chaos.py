"""Trouble on purpose: a provider that goes down, and a server that crashes.

You don't need to change this file. Week 14's capstone uses it to show
Grafholt surviving things that happen to real games, at moments you
choose, so you can watch what happens.

    from grafholt.chaos import Crashes, FlakyModel

    crashes = Crashes({'round 2'})       # crash once, in round 2
    model = FlakyModel(inner=get_model(), failures=3)  # the first 3 calls fail
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatResult


class ProviderDown(ConnectionError):
    """The model provider can't be reached. A ConnectionError, so it's retried by default."""


class ServerCrash(Exception):
    """The server running the game went down."""


class Crashes:
    """Places where the server crashes, once each.

    crash_once(place) raises ServerCrash the first time it's called with
    a place in the set, and does nothing after that, like a server that
    goes down once and comes back."""

    def __init__(self, places: set[str] | None = None):
        self.places = set(places or ())

    def crash_once(self, place: str) -> None:
        if place in self.places:
            self.places.remove(place)
            print(f'  ** The server crashes ({place})! **')
            raise ServerCrash(f'the server crashed ({place})')


class FlakyModel(BaseChatModel):
    """A model whose provider is down for its first few calls.

    Each of the first `failures` calls raises ProviderDown. After that,
    every call goes to the real model inside, `inner`."""

    inner: BaseChatModel
    failures: int = 0

    @property
    def _llm_type(self) -> str:
        return 'flaky'

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        if self.failures > 0:
            self.failures -= 1
            print('  (The model provider is down.)')
            raise ProviderDown('the model provider is down')

        reply = self.inner.invoke(messages, stop=stop, **kwargs)
        return ChatResult(generations=[ChatGeneration(message=reply)])
