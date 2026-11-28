"""Day 1 demo: the store, on its own.

Run it from this day's folder. It doesn't need .env:
    uv run demos/store_basics.py

A store is a place to keep memories that don't belong to any one thread.
This demo uses one with no graph at all, so you can see its four main
methods: put, get, search and delete. The numbered comments match the
lesson.
"""

from langgraph.store.memory import InMemoryStore

if __name__ == '__main__':
    # 1. InMemoryStore keeps everything in memory, like InMemorySaver did
    #    for threads. Day 5 uses one that saves to a file.
    store = InMemoryStore()

    # 2. A namespace is a tuple of strings, like a folder path. Each guest
    #    gets their own, so their memories stay apart.
    ada = ('guests', 'ada')
    bram = ('guests', 'bram')

    # 3. put(namespace, key, value) saves a dict under a key. The same
    #    namespace and key again replaces it.
    store.put(ada, 'room', {'number': 3, 'view': 'the lake'})
    store.put(ada, 'drink', {'name': 'cider'})
    store.put(bram, 'drink', {'name': 'tea'})
    store.put(ada, 'drink', {'name': 'mulled wine'})

    # 4. get(namespace, key) returns an Item, or None. The dict is in .value.
    item = store.get(ada, 'drink')
    print('Ada drinks:', item.value['name'])
    print('The item also knows its key and namespace:', item.key, item.namespace)
    print('Nothing saved here:', store.get(bram, 'room'))

    # 5. search(prefix) finds every item in a namespace, and any namespace
    #    inside it. ('guests',) finds both guests' items.
    print('\nEverything about Ada:')
    for item in store.search(ada):
        print(' ', item.key, item.value)
    print('Every drink at the inn:')
    for item in store.search(('guests',)):
        if item.key == 'drink':
            print(' ', item.namespace[-1], item.value['name'])

    # 6. delete(namespace, key) removes one item.
    store.delete(ada, 'room')
    print('\nAfter delete:', [item.key for item in store.search(ada)])
    print('Namespaces:', store.list_namespaces())
