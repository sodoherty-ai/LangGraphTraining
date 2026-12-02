"""A stand-in for an outside pricing service. Like many paid APIs, it
allows only a few calls at once, and answers 429 to the rest."""

import random
import threading
import time

from fastapi import FastAPI, HTTPException
from logline import log

MAX_AT_ONCE = 10

app = FastAPI()
in_flight = 0
lock = threading.Lock()


@app.get('/price')
def price(item: str) -> dict:
    global in_flight
    with lock:
        if in_flight >= MAX_AT_ONCE:
            log('warning', f'rate limit: {in_flight} calls in flight, answering 429')
            raise HTTPException(status_code=429, detail='Too Many Requests')

        in_flight += 1

    try:
        time.sleep(0.2)
        return {'item': item, 'price': round(random.uniform(2, 20), 2)}
    finally:
        with lock:
            in_flight -= 1
