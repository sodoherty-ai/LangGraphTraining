"""The shop's API: it takes orders, prices them with an outside pricing
service, and saves them in Postgres. Run by uvicorn in the lab."""

import os
import random
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from logline import log

VERSION = os.environ.get('APP_VERSION', '2.0.0')
PROVIDER_CONCURRENCY = int(os.environ.get('PROVIDER_CONCURRENCY', '4'))
PROVIDER_URL = os.environ.get('PROVIDER_URL', 'http://provider:8000')
DATABASE_URL = os.environ['DATABASE_URL']
ITEMS_PER_ORDER = 12
MAX_PRICE_TRIES = 3

app = FastAPI()
recent = deque()  # (time, ok, milliseconds) for each order in the last minutes
recent_lock = threading.Lock()


def connect():
    return psycopg.connect(DATABASE_URL, application_name='api', connect_timeout=5)


@app.on_event('startup')
def startup() -> None:
    for _attempt in range(30):
        try:
            with connect() as connection:
                connection.execute(
                    'create table if not exists orders '
                    '(id serial primary key, item text, total numeric, created timestamptz default now())'
                )
            break
        except psycopg.OperationalError:
            time.sleep(1)

    log('info', f'api {VERSION} started, PROVIDER_CONCURRENCY={PROVIDER_CONCURRENCY}')


def price(item: str) -> float:
    """One price from the pricing service. It allows only a few calls at a
    time: past that it answers 429, and we wait and try again."""
    for attempt in range(1, MAX_PRICE_TRIES + 1):
        reply = httpx.get(f'{PROVIDER_URL}/price', params={'item': item}, timeout=10)
        if reply.status_code != 429:
            reply.raise_for_status()
            return reply.json()['price']

        log('warning', f'pricing service replied 429 Too Many Requests, retrying in 2s ({attempt})')
        time.sleep(2)

    raise RuntimeError('pricing service kept replying 429 Too Many Requests')


def remember(began: float, ok: bool) -> None:
    now = time.time()
    with recent_lock:
        recent.append((now, ok, (now - began) * 1000))
        while recent and recent[0][0] < now - 300:
            recent.popleft()


@app.post('/orders')
def create_order(order: dict) -> dict:
    began = time.time()
    try:
        # 2.1.0 added coupons, and assumed every order has one.
        discount = order['coupon'] if VERSION == '2.1.0' else order.get('coupon')
        items = [f'{order["item"]}-{number}' for number in range(ITEMS_PER_ORDER)]
        with ThreadPoolExecutor(max_workers=PROVIDER_CONCURRENCY) as pool:
            total = sum(pool.map(price, items)) * (0.9 if discount else 1.0)

        with connect() as connection:
            connection.execute(
                'insert into orders (item, total) values (%s, %s)', (order['item'], total)
            )
    except Exception as error:
        log('error', f'POST /orders failed: {type(error).__name__}: {error}')
        remember(began, ok=False)
        raise HTTPException(status_code=500, detail='The order failed.') from error

    remember(began, ok=True)
    if random.random() < 0.1:
        log('info', f'POST /orders 200 in {(time.time() - began) * 1000:.0f} ms')

    return {'ok': True, 'total': round(total, 2)}


@app.get('/health')
def health() -> dict:
    return {'ok': True, 'version': VERSION}


@app.get('/metrics')
def metrics(seconds: int = 60) -> dict:
    """Orders over the last few seconds: how many, the share that failed,
    and how long the slowest tenth took."""
    now = time.time()
    with recent_lock:
        window = [entry for entry in recent if entry[0] >= now - seconds]

    times = sorted(entry[2] for entry in window)
    return {
        'seconds': seconds,
        'orders': len(window),
        'error_rate': round(sum(1 for entry in window if not entry[1]) / len(window), 2)
        if window
        else 0.0,
        'p90_ms': round(times[int(len(times) * 0.9)]) if times else 0,
    }
