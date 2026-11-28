"""Temporal voting: one frame is never enough to unlock a door.

At 25 fps a single bad frame is worth about 40 ms of doubt.  Requiring three
*consecutive* agreeing frames costs 120 ms of latency and removes both the
single-frame false accept and the stale-window false accept that a plain
majority vote produces when the person in front of the camera changes: with
a majority window, the previous visitor's votes survive for up to five frames
and can unlock the robot for the next person.  A trailing run cannot.
"""

from __future__ import annotations

from dataclasses import dataclass

from .vision.recognizer import Prediction


@dataclass
class Vote:
    label: str
    votes: int
    window: int
    score: float
    current: str

    @property
    def known(self) -> bool:
        return self.label != "unknown"


class VoteBuffer:
    """Consecutive-agreement filter over recogniser predictions."""

    def __init__(self, window: int = 5, min_votes: int = 3, min_score: float = 0.0):
        if min_votes > window:
            raise ValueError("min_votes cannot exceed the window")
        self.window = int(window)
        self.min_votes = int(min_votes)
        self.min_score = float(min_score)
        self._history: list[Prediction] = []

    def reset(self) -> None:
        self._history.clear()

    def push(self, prediction: Prediction) -> Vote:
        self._history.append(prediction)
        if len(self._history) > self.window:
            self._history.pop(0)

        run: list[Prediction] = []
        for item in reversed(self._history):
            if not item.known or item.score < self.min_score:
                break
            if run and item.label != run[-1].label:
                break
            run.append(item)

        if run and len(run) >= self.min_votes:
            label = run[0].label
            score = sum(p.score for p in run) / len(run)
            return Vote(label, len(run), len(self._history), score, prediction.label)
        return Vote("unknown", len(run) if run else 0, len(self._history), prediction.score, prediction.label)

    @property
    def history(self) -> list[Prediction]:
        return list(self._history)
