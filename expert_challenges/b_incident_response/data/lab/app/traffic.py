"""Pretend customers: a couple of orders a second, spread out over the
second, about half with a coupon. Not part of the shop, so the agent
never looks at it."""

import os
import random
import threading
import time

import httpx

API_URL = os.environ.get('API_URL', 'http://api:8000')
ORDERS_PER_SECOND = 2


def order() -> None:
    body = {'item': random.choice(['tea', 'map', 'boots', 'lamp'])}
    if random.random() < 0.5:
        body['coupon'] = 'WELCOME10'

    try:
        httpx.post(f'{API_URL}/orders', json=body, timeout=60)
    except httpx.HTTPError:
        pass


if __name__ == '__main__':
    while True:
        threading.Thread(target=order, daemon=True).start()
        time.sleep(1 / ORDERS_PER_SECOND)
