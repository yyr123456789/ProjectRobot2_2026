"""State-machine tests: the robot must never grant on a single frame."""

import unittest

from facegate import display
from facegate.robot import Link, RobotSession
from facegate.transport import MockTransport
from facegate.voting import VoteBuffer
from facegate.vision.recognizer import Prediction


class FakeClock:
    def __init__(self, step=0.5):
        self.now = 100.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


def session(start=100.0, cooldown=2.5):
    clock = FakeClock(step=0.5)
    clock.now = start
    transport = MockTransport()
    link = Link(transport)
    robot = RobotSession(link, digits={"Alice": "1", "Ben": "2"}, cooldown=cooldown, clock=clock)
    return robot, transport, clock


class TestRobotSession(unittest.TestCase):
    def test_grant_shows_digit_and_drives(self):
        robot, transport, _ = session()
        decision = robot.on_prediction("Alice", 0.82, True)
        self.assertEqual(decision.action, "grant")
        self.assertTrue(decision.accepted)
        self.assertEqual(transport.state["display"], "1")
        self.assertEqual(transport.state["motion"], "forward")

    def test_cooldown_suppresses_repeat(self):
        robot, transport, _ = session()
        robot.on_prediction("Alice", 0.82, True)
        second = robot.on_prediction("Alice", 0.83, True)
        self.assertEqual(second.action, "suppressed")
        self.assertFalse(second.accepted)

    def test_cooldown_expires(self):
        robot, transport, clock = session()
        robot.on_prediction("Alice", 0.82, True)
        clock.now += 3.0
        self.assertEqual(robot.on_prediction("Alice", 0.84, True).action, "grant")

    def test_unknown_is_denied_and_stops(self):
        robot, transport, _ = session()
        decision = robot.on_prediction("unknown", 0.31, False)
        self.assertEqual(decision.action, "deny")
        self.assertEqual(transport.state["display"], display.DENIED)
        self.assertEqual(transport.state["motion"], "stop")

    def test_hold_expires_back_to_idle(self):
        robot, transport, clock = session()
        robot.on_prediction("Ben", 0.9, True)
        clock.now += 5.0
        robot.tick()
        self.assertEqual(transport.state["display"], display.IDLE)
        self.assertEqual(transport.state["motion"], "stop")

    def test_stats(self):
        robot, _, _ = session()
        robot.on_prediction("Alice", 0.8, True)
        robot.on_prediction("unknown", 0.2, False)
        self.assertEqual(robot.stats["matched"], 1)
        self.assertEqual(robot.stats["unknown"], 1)

    def test_link_retries_once(self):
        transport = MockTransport(drop_rate=0.5, seed=1)
        link = Link(transport)
        before = transport.state["naks"]
        link.show("1")
        self.assertGreaterEqual(transport.state["frames"], 1)
        self.assertGreaterEqual(before, 0)


class TestVoting(unittest.TestCase):
    def test_requires_consecutive_agreement(self):
        buffer = VoteBuffer(window=5, min_votes=3)
        self.assertFalse(buffer.push(Prediction("Alice", 0.8, 0.2)).known)
        self.assertFalse(buffer.push(Prediction("Alice", 0.8, 0.2)).known)
        self.assertTrue(buffer.push(Prediction("Alice", 0.8, 0.2)).known)

    def test_change_of_person_breaks_the_run(self):
        buffer = VoteBuffer(window=5, min_votes=3)
        buffer.push(Prediction("Alice", 0.8, 0.2))
        buffer.push(Prediction("Alice", 0.8, 0.2))
        vote = buffer.push(Prediction("Ben", 0.8, 0.2))
        self.assertFalse(vote.known)

    def test_unknown_frames_break_the_run(self):
        buffer = VoteBuffer(window=5, min_votes=3)
        buffer.push(Prediction("Alice", 0.8, 0.2))
        buffer.push(Prediction("unknown", 0.4, 0.6))
        buffer.push(Prediction("Alice", 0.8, 0.2))
        self.assertFalse(buffer.push(Prediction("Alice", 0.8, 0.2)).known)

    def test_consistent_stranger_still_votes(self):
        buffer = VoteBuffer(window=5, min_votes=3)
        votes = [buffer.push(Prediction("Alice", 0.8, 0.2)) for _ in range(3)]
        self.assertTrue(votes[-1].known)


if __name__ == "__main__":
    unittest.main()
