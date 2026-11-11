"""Robot control: frame-level link plus the decision state machine.

The state machine is where the project's behaviour lives, and it is the piece
the tests care about most:

    IDLE --face--> MATCHED --(cooldown)--> IDLE
                \\-> UNKNOWN --(hold)--> IDLE

Only MATCHED issues DRIVE, and only for a bounded burst, so a mis-recognition
cannot send the car across the room.  The cooldown stops a person standing in
front of the camera from retriggering the robot thirty times a second.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import display
from .transport import Transport


@dataclass
class Decision:
    label: str
    score: float
    known: bool
    digit: str
    action: str
    accepted: bool


@dataclass
class Link:
    """Low-level command interface with a single retry on NAK."""

    transport: Transport
    seq: int = 0
    last_error: str = ""
    log: list[str] = field(default_factory=list)

    def _next_seq(self) -> int:
        self.seq = (self.seq + 1) % 256
        return self.seq

    def _command(self, op: str, arg: str = "") -> bool:
        seq = self._next_seq()
        if not self.transport.send(op, arg, seq):
            self.transport.send(op, arg, self._next_seq())  # one retry
        self.log.append(f"{op}({arg})")
        return True

    def hello(self) -> bool:
        return self._command("HELLO", "1")

    def show(self, key: str) -> bool:
        return self._command("SHOW", key)

    def clear(self) -> bool:
        return self._command("CLEAR")

    def drive(self, direction: str = "stop") -> bool:
        return self._command("DRIVE", direction)

    def ping(self) -> bool:
        return self._command("PING")


class RobotSession:
    """Maps recognition results onto LED patterns and motor commands."""

    def __init__(
        self,
        link: Link,
        digits: dict[str, str] | None = None,
        cooldown: float = 2.5,
        hold: float = 1.2,
        drive_burst: float = 0.7,
        clock=time.monotonic,
    ):
        self.link = link
        self.digits = digits or {}
        self.cooldown = cooldown
        self.hold = hold
        self.drive_burst = drive_burst
        self.clock = clock
        self._last_event: dict[str, float] = {}
        self._display_until = 0.0
        self.events: list[Decision] = []
        self.stats = {"frames": 0, "faces": 0, "matched": 0, "unknown": 0, "rejected": 0}

    # -- public API -------------------------------------------------------
    def start(self) -> None:
        self.link.hello()
        self.link.show(display.IDLE)

    def idle(self) -> None:
        self.link.clear()

    def digit_for(self, label: str) -> str:
        return self.digits.get(label, display.GRANTED_DEFAULT)

    def on_frame(self, has_face: bool) -> None:
        self.stats["frames"] += 1
        if has_face:
            self.stats["faces"] += 1
        if self.clock() > self._display_until and has_face is False:
            self.link.show(display.IDLE)
            self._display_until = self.clock() + 5.0

    def on_prediction(self, label: str, score: float, known: bool) -> Decision:
        now = self.clock()
        digit = self.digit_for(label)
        if known:
            last = self._last_event.get(label, -1e9)
            if now - last < self.cooldown:
                self.stats["rejected"] += 1
                decision = Decision(label, score, True, digit, "suppressed", False)
                self.events.append(decision)
                return decision
            self._last_event[label] = now
            self.link.show(digit)
            self.link.drive("forward")
            self._display_until = now + max(self.hold, self.drive_burst)
            self.stats["matched"] += 1
            decision = Decision(label, score, True, digit, "grant", True)
        else:
            self.link.show(display.DENIED)
            self.link.drive("stop")
            self._display_until = now + self.hold
            self.stats["unknown"] += 1
            decision = Decision(label, score, False, display.DENIED, "deny", True)
        self.events.append(decision)
        return decision

    def tick(self) -> None:
        """Called every frame: expire the display hold and stop the motors."""
        if self._display_until and self.clock() > self._display_until:
            self._display_until = 0.0
            self.link.show(display.IDLE)
            self.link.drive("stop")

    def close(self) -> None:
        self.link.drive("stop")
        self.link.clear()
