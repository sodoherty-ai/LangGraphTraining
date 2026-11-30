"""Day 3 demo: structured output.

Run it from this day's folder:
    uv run demos/booking.py

The model reads a messy message and fills in a Pydantic class. The
numbered comments match the lesson.
"""

from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from lanternfell.llm import get_model


# 1. The shape you want, as a Pydantic class. The docstring and each
#    Field's description describe the shape, so write them for the model.
class RoomBooking(BaseModel):
    """A booking for a room at the inn."""

    name: str = Field(description="The guest's name")
    nights: int = Field(description='How many nights they want to stay', ge=1)
    room: Literal['single', 'double', 'suite'] = Field(description='The kind of room')
    breakfast: bool = Field(description='True if they asked for breakfast')


if __name__ == '__main__':
    model = get_model()

    # 2. with_structured_output() wraps the model. The wrapped model
    #    returns a RoomBooking instead of a message.
    booking_model = model.with_structured_output(RoomBooking)

    message = (
        "Evening! It's Tam here. Me and my wife need somewhere for the weekend, "
        "so two nights, and a big room please. Oh, and we'll want eggs in the morning."
    )
    booking = booking_model.invoke(
        [SystemMessage('Fill in the room booking from this message.'), HumanMessage(message)]
    )

    # 3. A real Python object. Your code can trust every field's type.
    print(repr(booking))
    print(f'{booking.name} stays {booking.nights} nights. Breakfast: {booking.breakfast}')
