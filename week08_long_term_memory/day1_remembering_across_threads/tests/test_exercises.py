"""Tests for day 1's exercises.

These need no model and no .env.

From this day's folder:

    uv run pytest          # every exercise for today
    uv run pytest -k ex1   # just exercise 1
"""

from langgraph.store.memory import InMemoryStore

# ---------- Exercise 1: the guestbook ----------


def test_ex1_sign_saves_an_entry(load):
    exercise = load('ex1_the_guestbook')
    store = InMemoryStore()
    exercise.sign(store, 'Ada', 'Lovely stew.')
    items = store.search(exercise.GUESTBOOK)
    assert len(items) == 1, 'put() one item in the GUESTBOOK namespace'
    assert items[0].value == {'guest': 'Ada', 'message': 'Lovely stew.'}


def test_ex1_each_entry_has_its_own_key(load):
    exercise = load('ex1_the_guestbook')
    store = InMemoryStore()
    exercise.sign(store, 'Ada', 'Lovely stew.')
    exercise.sign(store, 'Ada', 'Lovely stew.')
    assert len(store.search(exercise.GUESTBOOK)) == 2, 'use a new str(uuid4()) key every time'


def test_ex1_read_oldest_first(load):
    exercise = load('ex1_the_guestbook')
    store = InMemoryStore()
    for number in range(1, 13):
        exercise.sign(store, 'Ada', f'Visit {number}.')

    entries = exercise.read_guestbook(store)
    assert len(entries) == 12, 'search() stops at 10 unless you pass limit=MAX_ENTRIES'
    assert entries[0] == 'Ada: Visit 1.'
    assert entries[-1] == 'Ada: Visit 12.'


class BackwardsStore(InMemoryStore):
    """A store whose search() lists the newest items first, as some stores do."""

    def search(self, *args, **kwargs):
        return list(reversed(super().search(*args, **kwargs)))


def test_ex1_read_sorts_by_created_at(load):
    exercise = load('ex1_the_guestbook')
    store = BackwardsStore()
    exercise.sign(store, 'Ada', 'First.')
    exercise.sign(store, 'Bram', 'Second.')
    assert exercise.read_guestbook(store) == ['Ada: First.', 'Bram: Second.'], (
        'sort the items by .created_at: search() does not promise an order'
    )


def test_ex1_tear_out(load):
    exercise = load('ex1_the_guestbook')
    store = InMemoryStore()
    exercise.sign(store, 'Ada', 'Lovely stew.')
    exercise.sign(store, 'Bram', 'The bed squeaks.')
    exercise.sign(store, 'Bram', 'Still squeaks.')
    assert exercise.tear_out(store, 'Bram') == 2
    assert exercise.read_guestbook(store) == ['Ada: Lovely stew.']
    assert exercise.tear_out(store, 'Cara') == 0


# ---------- Exercise 2: the two travellers ----------


def visit(exercise, graph, traveller, order='', thread='visit'):
    config = {'configurable': {'thread_id': thread}}
    context = exercise.Context(traveller=traveller)
    return graph.invoke({'order': order}, config, context=context)['reply']


def test_ex2_namespace(load):
    exercise = load('ex2_the_two_travellers')
    assert exercise.traveller_namespace(' Ada ') == ('travellers', 'ada')


def test_ex2_build_graph_has_the_store(load):
    exercise = load('ex2_the_two_travellers')
    store = InMemoryStore()
    graph = exercise.build_graph(store)
    assert graph.store is store, 'pass store= to compile()'
    assert graph.checkpointer is not None, 'pass checkpointer=InMemorySaver() to compile()'


def test_ex2_first_visit(load):
    exercise = load('ex2_the_two_travellers')
    graph = exercise.build_graph(InMemoryStore())
    assert visit(exercise, graph, 'Ada') == 'What will it be, Ada?'


def test_ex2_order_is_saved(load):
    exercise = load('ex2_the_two_travellers')
    store = InMemoryStore()
    graph = exercise.build_graph(store)
    assert visit(exercise, graph, 'Ada', 'cider') == 'One cider, coming right up.'
    assert store.get(('travellers', 'ada'), 'usual').value == {'order': 'cider'}


def test_ex2_remembered_on_a_new_thread(load):
    exercise = load('ex2_the_two_travellers')
    graph = exercise.build_graph(InMemoryStore())
    visit(exercise, graph, 'Ada', 'cider', thread='monday')
    assert visit(exercise, graph, 'ada', thread='tuesday') == 'Your usual cider, ada?'


def test_ex2_travellers_never_mix_up(load):
    exercise = load('ex2_the_two_travellers')
    graph = exercise.build_graph(InMemoryStore())
    visit(exercise, graph, 'Ada', 'cider', thread='monday')
    assert visit(exercise, graph, 'Bram', thread='tuesday') == 'What will it be, Bram?'
    visit(exercise, graph, 'Bram', 'tea', thread='wednesday')
    assert visit(exercise, graph, 'Ada', thread='thursday') == 'Your usual cider, Ada?'


def test_ex2_forget(load):
    exercise = load('ex2_the_two_travellers')
    store = InMemoryStore()
    graph = exercise.build_graph(store)
    visit(exercise, graph, 'Ada', 'cider', thread='monday')
    visit(exercise, graph, 'Bram', 'tea', thread='monday-2')
    exercise.forget(store, 'ADA')
    assert visit(exercise, graph, 'Ada', thread='tuesday') == 'What will it be, Ada?'
    assert visit(exercise, graph, 'Bram', thread='tuesday-2') == 'Your usual tea, Bram?'
    exercise.forget(store, 'Cara')  # no usual: nothing happens
