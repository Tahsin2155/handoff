from handoff.model.base import ModelReply, TurnInput


class FakeModel:
    def __init__(self, model_replies: list[ModelReply]):
        self.model_replies = model_replies.copy()
        self.turns = []

    def generate(self, turn: TurnInput) -> ModelReply:
        self.turns.append(turn)
        if not self.model_replies:
            raise RuntimeError("No more scripted replies available.")
        return self.model_replies.pop(0)
