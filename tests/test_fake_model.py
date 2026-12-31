from handoff.model.base import ModelReply, TurnInput
from handoff.model.fake_model import FakeModel
import pytest

def test_order_recording():
    r1 = ModelReply(text="Hello, world!")
    r2 = ModelReply(text="How can I assist you today?")
    model = FakeModel([r1, r2])

    assert r1 == model.generate(TurnInput(text="Hi"))
    assert r2 == model.generate(TurnInput(text="What can you do?"))
    assert model.turns == [TurnInput(text="Hi"), TurnInput(text="What can you do?")]

def test_exhausted_script():
    r1 = ModelReply(text="Hello, world!")
    model = FakeModel([r1])

    model.generate(TurnInput(text="Hi"))
    with pytest.raises(RuntimeError, match="No more scripted replies available."):
        model.generate(TurnInput(text="What can you do?"))

    assert len(model.turns) == 2

def test_copy_caller_list():
    r1 = ModelReply(text="Hello, world!")
    r2 = ModelReply(text="How can I assist you today?")
    model = FakeModel(caller_list:=[r1, r2])
    model.generate(TurnInput(text="Hi"))

    assert len(caller_list) == 2
