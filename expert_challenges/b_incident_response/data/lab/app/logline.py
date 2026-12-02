"""Every service in the lab logs one line per event: the time, the level
and the message, like '09:41:07 error: something broke'."""

import sys
import threading
import time

_lock = threading.Lock()


def log(level: str, message: str) -> None:
    # One write per line, under a lock, so lines from threads never run together.
    line = f'{time.strftime("%H:%M:%S")} {level}: {message}\n'
    with _lock:
        sys.stdout.write(line)
        sys.stdout.flush()
