"""Day 3 demo: the same state written three ways.

Run it from this day's folder:
    uv run demos/typed_state.py

Each state class and its node are under a '# Section N' comment. The
block at the bottom runs each section in order, under the same comments.
"""

from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, ValidationError, field_validator


def run(label: str, state_class: type, *nodes, start: dict) -> None:
    """Build a NEW straight-line graph from the given nodes, run it, and
    print the result after the label.

    If the run fails, print the kind of error and its message instead.
    """
    builder = StateGraph(state_class)
    builder.add_sequence(list(nodes))
    builder.add_edge(START, nodes[0].__name__)
    builder.add_edge(nodes[-1].__name__, END)
    try:
        result = builder.compile().invoke(start)
        print(f'{label}:', result)
    except TypeError as error:
        print(f'{label}: TypeError: {error}')
    except ValidationError as error:
        print(f'{label}: ValidationError: {error.errors()[0]['msg']}')


# Section 1: TypedDict. A dict with type hints. Nothing is checked or filled in.
class TypedDictHero(TypedDict, total=False):
    name: str
    level: int
    items: list[str]


def level_up_typed_dict(state: TypedDictHero) -> dict:
    return {'level': state['level'] + 1}


# Section 2: dataclass. Fields can have defaults. Nodes use state.level.
@dataclass
class DataclassHero:
    name: str
    level: int = 1
    items: list[str] = field(default_factory=list)


def level_up_dataclass(state: DataclassHero) -> dict:
    return {'level': state.level + 1}


# Section 3: Pydantic. Defaults, and the input is checked and converted.
class PydanticHero(BaseModel):
    name: str
    level: int = 1
    items: list[str] = Field(default_factory=list)

    @field_validator('level')
    @classmethod
    def level_is_positive(cls, value: int) -> int:
        if value < 1:
            raise ValueError('level must be 1 or more')

        return value


def level_up_pydantic(state: PydanticHero) -> dict:
    return {'level': state.level + 1}


# Section 4: Pydantic checks the state as each node READS it. A bad value
# returned by the LAST node is never checked.
def break_the_level(state: PydanticHero) -> dict:
    return {'level': -5}


if __name__ == '__main__':
    # Section 1: TypedDict. A good input works. 'seven' gets all the way
    # into the node, and only fails when the node does the maths.
    run('1. TypedDict', TypedDictHero, level_up_typed_dict, start={'name': 'Ada', 'level': 1})
    run('1. level is text', TypedDictHero, level_up_typed_dict, start={'level': 'seven'})

    # Section 2: dataclass. level and items get their defaults, but only
    # what a node returned shows up in the result. A missing name fails
    # straight away. 'seven' still gets through to the node.
    run('2. dataclass', DataclassHero, level_up_dataclass, start={'name': 'Ada'})
    run('2. no name', DataclassHero, level_up_dataclass, start={'level': 3})
    run(
        '2. level is text',
        DataclassHero,
        level_up_dataclass,
        start={'name': 'Ada', 'level': 'seven'},
    )

    # Section 3: Pydantic. '3' is converted to the number 3. 'seven' and 0
    # are rejected before the node runs.
    run('3. Pydantic', PydanticHero, level_up_pydantic, start={'name': 'Ada', 'level': '3'})
    run(
        '3. level is text',
        PydanticHero,
        level_up_pydantic,
        start={'name': 'Ada', 'level': 'seven'},
    )
    run('3. level is 0', PydanticHero, level_up_pydantic, start={'name': 'Ada', 'level': 0})

    # Section 4: break_the_level returns -5. If another node runs after it,
    # the bad value is caught when that node reads the state. If it's the
    # last node, nothing checks it.
    run('4. then a node', PydanticHero, break_the_level, level_up_pydantic, start={'name': 'Ada'})
    run('4. last node', PydanticHero, break_the_level, start={'name': 'Ada'})
