"""Tests for the nightly report capstone.

These use fake models, or none at all, so they're free and need no .env.
The sessions are reviewed at the same time, so the fake model picks each
reply by the words of the session it's asked about, instead of handing
out replies in turn.

From this day's folder, run one step at a time as you go:

    uv run pytest -k step1
    uv run pytest -k step2
    uv run pytest -k step3
    uv run pytest -k step4

Or everything:

    uv run pytest
"""

import threading
import time

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.runtime import Runtime
from langgraph.types import Send
from pydantic import PrivateAttr

DONT_KNOW_REPLY = "I don't know. The rulebook doesn't say, and I won't make up a rule."


@pytest.fixture
def report(capstone):
    return capstone('grafholt.report')


def make_session(player: str, *turns: tuple[str, str], ending: str = 'quit') -> dict:
    """A session for a test. Each turn is (action, reply), in the Whispering Wood."""
    return {
        'player': player,
        'hero': f'{player.title()} the Bold',
        'ending': ending,
        'turns': [
            {'action': action, 'reply': reply, 'room': 'the Whispering Wood'}
            for action, reply in turns
        ],
    }


MAZE = make_session(
    'bram',
    ('go north', 'You go north to the Whispering Wood.'),
    ('go north', 'You are lost in the maze, and stumble back to where you started.'),
    ('How do I get through the maze?', DONT_KNOW_REPLY),
    ('go north', 'You are lost in the maze, and stumble back to where you started.'),
)
SHOP = make_session(
    'dev',
    ('buy torch', 'You buy a torch for 5 gold. You have -2 gold left.'),
    ('Can I sell my sword?', 'No. The shop never buys things back [1].'),
    ending='dead',
)
QUIET = make_session(
    'ada',
    ('go north', 'You go north to the Whispering Wood.'),
    ('go east', 'You go east to the Watchtower. You escaped!'),
    ending='escaped',
)


# ---------- Step 1: questions with no answer ----------


def test_step1_finds_unanswered_questions(report):
    assert report.unanswered(MAZE) == ['How do I get through the maze?']


def test_step1_answered_questions_are_not_listed(report):
    assert report.unanswered(SHOP) == [], 'only replies that start with DONT_KNOW'
    assert report.unanswered(QUIET) == []


def test_step1_keeps_the_order(report):
    session = make_session(
        'elif',
        ('What is beyond the Watchtower?', DONT_KNOW_REPLY),
        ('go north', 'You go north to the Whispering Wood.'),
        ('Can I fight wolves?', DONT_KNOW_REPLY),
    )
    assert report.unanswered(session) == ['What is beyond the Watchtower?', 'Can I fight wolves?']


# ---------- Step 2: one session's review ----------


def make_review(report, stuck=(), **broken):
    """A SessionReview for a fake model to return. Name a rule as True to break it."""
    rules = {rule: broken.get(rule, False) for rule in report.BUGS}
    return report.SessionReview(stuck=list(stuck), **rules)


def maze_review(report):
    return make_review(
        report, stuck=[report.StuckPoint(room='the Hedge Maze', trying='find a way through')]
    )


def test_step2_a_review(report, fake_model):
    model = fake_model(maze_review(report))
    update = report.review_session(MAZE, Runtime(context=report.Context(model=model)))
    assert update == {
        'reviews': [
            {
                'player': 'bram',
                'ending': 'quit',
                'turns': 4,
                'read': True,
                'stuck': [{'room': 'the Hedge Maze', 'trying': 'find a way through'}],
                'bugs': [],
                'unanswered': ['How do I get through the maze?'],
            }
        ]
    }


def test_step2_the_prompt(report, fake_model):
    model = fake_model(maze_review(report))
    report.review_session(MAZE, Runtime(context=report.Context(model=model)))
    prompt = model.prompts[0]
    assert [message.type for message in prompt] == ['system', 'human']
    assert prompt[0].text == report.REVIEW_PROMPT
    assert prompt[1].text == report.transcript(MAZE), 'send the session fenced, with transcript()'


def test_step2_a_reply_that_does_not_fit(report, fake_model):
    model = fake_model('The player seemed a bit lost, I suppose.')
    update = report.review_session(MAZE, Runtime(context=report.Context(model=model)))
    review = update['reviews'][0]
    assert review['read'] is False, "when 'parsed' is None, the session couldn't be read"
    assert review['stuck'] == [] and review['bugs'] == []
    assert review['unanswered'] == ['How do I get through the maze?'], (
        'code still finds the unanswered questions, even when the model fails'
    )


def test_step2_broken_rules_become_bugs(report, fake_model):
    model = fake_model(make_review(report, gold_below_zero=True))
    update = report.review_session(SHOP, Runtime(context=report.Context(model=model)))
    assert update['reviews'][0]['bugs'] == ['Gold went below zero.'], (
        "one line from BUGS for each rule that's True"
    )


# ---------- Step 3: every session at once ----------


def test_step3_the_router(report):
    sends = report.route_sessions({'sessions': [MAZE, SHOP]})
    assert sends == [Send('review_session', MAZE), Send('review_session', SHOP)]


def test_step3_a_quiet_night(report):
    assert report.route_sessions({'sessions': []}) == 'write_report'


def test_step3_the_graph(report, fake_model_for):
    model = fake_model_for(
        {
            'lost in the maze': maze_review(report),
            '-2 gold': make_review(report, gold_below_zero=True),
            'You escaped': make_review(report),
        }
    )
    result = report.build_graph().invoke(
        {'sessions': [MAZE, SHOP, QUIET], 'reviews': []}, context=report.Context(model=model)
    )
    assert len(model.prompts) == 3, 'one review for each session'
    assert sorted(review['player'] for review in result['reviews']) == ['ada', 'bram', 'dev']
    text = result['report']
    assert '3 sessions, 8 turns. 1 escaped, 1 fell, 1 quit.' in text
    assert '- the Hedge Maze (1 player)\n  - bram: find a way through' in text
    assert '- dev: Gold went below zero.' in text
    assert '- "How do I get through the maze?" (bram)' in text


def test_step3_no_sessions(report, fake_model):
    result = report.build_graph().invoke(
        {'sessions': [], 'reviews': []}, context=report.Context(model=fake_model())
    )
    assert result['report'] == '# Nightly report\n\nNo one played yesterday.', (
        "add 'write_report' to the conditional edge's list, so a quiet night is reported"
    )


# ---------- Step 4: run the night ----------


class SlowReviewer(BaseChatModel):
    """A fake model that takes a moment over each session, finds nothing,
    and counts the most reviews it ever had running at once."""

    _running: int = PrivateAttr(default=0)
    _lock: threading.Lock = PrivateAttr(default_factory=threading.Lock)
    peak: int = 0
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return 'slow-reviewer'

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        with self._lock:
            self._running += 1
            self.calls += 1
            self.peak = max(self.peak, self._running)

        time.sleep(0.05)
        with self._lock:
            self._running -= 1

        args = {
            'gold_below_zero': False,
            'rusty_key_found_twice': False,
            'stranger_treated_as_known': False,
            'stuck': [],
        }
        call = {'name': 'SessionReview', 'args': args, 'id': 'call_1'}
        return ChatResult(generations=[ChatGeneration(message=AIMessage('', tool_calls=[call]))])


def test_step4_the_whole_night(report):
    model = SlowReviewer()
    text = report.nightly(report.load_sessions(), model, 3)
    assert model.calls == 10
    assert text.startswith('# Nightly report\n\n10 sessions, 68 turns. 6 escaped, 1 fell, 3 quit.')
    assert '- "Is there a limit on how many save slots I can have?" (finnegan)' in text


def test_step4_a_few_at_a_time(report):
    model = SlowReviewer()
    report.nightly(report.load_sessions(), model, 3)
    assert model.peak == 3, (
        f'{model.peak} reviews ran at once: pass {{"max_concurrency": at_once}} as the config'
    )
