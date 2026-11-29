"""A timer that ticks while the model is working.

You don't need to change this file, or understand it yet. get_model() in
llm.py switches it on, so a slow model never looks stuck:

    ⠹ Waiting for granite4.2... 4s

The line disappears when the reply arrives. It's written to stderr, the
terminal's second output, so it never mixes with what your code prints.

It uses a callback: an object the model calls when a request starts and
when it ends. Week 9 goes further, and streams the reply word by word as
the model writes it.
"""

import sys
import threading
import time

from langchain_core.callbacks import BaseCallbackHandler

SPINNER = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
TICK_SECONDS = 0.1


class WaitingTimer(BaseCallbackHandler):
    """Shows a ticking timer on stderr while a model call is running."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self.calls_running = 0
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.ticker: threading.Thread | None = None

    def on_chat_model_start(self, serialized, messages, **kwargs) -> None:
        with self.lock:
            self.calls_running += 1
            if self.calls_running > 1:
                return

            self.stopped.clear()
            self.ticker = threading.Thread(target=self.tick, daemon=True)
            self.ticker.start()

    def on_llm_end(self, response, **kwargs) -> None:
        self.finish()

    def on_llm_error(self, error, **kwargs) -> None:
        self.finish()

    def finish(self) -> None:
        with self.lock:
            self.calls_running = max(0, self.calls_running - 1)
            if self.calls_running or self.ticker is None:
                return

            ticker, self.ticker = self.ticker, None

        self.stopped.set()
        ticker.join()

    def tick(self) -> None:
        started = time.monotonic()
        frame = 0
        line = ''
        while not self.stopped.wait(TICK_SECONDS):
            seconds = int(time.monotonic() - started)
            line = f'{SPINNER[frame % len(SPINNER)]} Waiting for {self.model_name}... {seconds}s'
            sys.stderr.write('\r' + line)
            sys.stderr.flush()
            frame += 1

        # Rub the line out, so the next print starts on a clean line.
        if line:
            sys.stderr.write('\r' + ' ' * len(line) + '\r')
            sys.stderr.flush()
