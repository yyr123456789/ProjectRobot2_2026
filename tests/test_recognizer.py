"""Recognition tests: known faces match, unknown faces do not."""

import unittest

import numpy as np

from facegate.vision.detector import CentreDetector
from facegate.vision.features import describe
from facegate.vision.recognizer import Prediction, TemplateRecogniser
from facegate.vision.simulator import SimulatedCamera

NAMES = ["Alice Chen", "Ben Okafor", "Chloe Martin"]


def frames(camera, detector, subject, count):
    camera.set_subject(subject)
    out = []
    for _ in range(count):
        frame, _ = camera.read()
        box = detector.detect(frame)[0]
        out.append(describe(box.crop(frame)))
    return out


class TestDescriptor(unittest.TestCase):
    def test_descriptor_is_unit_norm(self):
        camera = SimulatedCamera(NAMES, seed=1)
        frame, _ = camera.read()
        vector = describe(CentreDetector().detect(frame)[0].crop(frame))
        self.assertEqual(vector.shape, (1024,))
        self.assertAlmostEqual(float(np.linalg.norm(vector)), 1.0, places=5)

    def test_descriptor_is_illumination_robust(self):
        camera = SimulatedCamera(NAMES, seed=1)
        camera.set_subject("Alice Chen")
        a, _ = camera.read()
        b, _ = camera.read()
        detector = CentreDetector()
        va = describe(detector.detect(a)[0].crop(a))
        vb = describe(detector.detect(b)[0].crop(b))
        self.assertGreater(float(np.dot(va, vb)), 0.95)


class TestTemplateRecogniser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        detector = CentreDetector()
        train_cam = SimulatedCamera(NAMES, seed=101)
        gallery = {name: frames(train_cam, detector, name, 8) for name in NAMES}
        cls.recogniser = TemplateRecogniser(threshold=0.65).fit(gallery)
        cls.test_cam = SimulatedCamera(NAMES, seed=202)
        cls.detector = detector

    def test_identifies_enrolled_people(self):
        correct = 0
        total = 0
        for name in NAMES:
            for vector in frames(self.test_cam, self.detector, name, 6):
                prediction = self.recogniser.predict(vector)
                total += 1
                correct += int(prediction.label == name)
        self.assertGreaterEqual(correct / total, 0.8)

    def test_rejects_stranger(self):
        rejected = 0
        total = 0
        for index in range(5):
            for vector in frames(self.test_cam, self.detector, f"stranger-{index}", 3):
                prediction = self.recogniser.predict(vector)
                total += 1
                rejected += int(not prediction.known)
        # A frame-level rejection rate, not a promise of zero errors: the
        # decision path adds a three-frame vote precisely because single
        # frames are allowed to be wrong (see test_stranger_sequence).
        self.assertGreaterEqual(rejected / total, 0.85, f"{rejected}/{total} stranger frames rejected")

    def test_stranger_sequence_never_grants(self):
        """Five frames of one stranger must not produce an access decision."""
        from facegate.robot import Link, RobotSession
        from facegate.transport import MockTransport
        from facegate.voting import VoteBuffer

        robot = RobotSession(Link(MockTransport()), digits={}, cooldown=2.5)
        vote = VoteBuffer(window=5, min_votes=3)
        actions = []
        for vector in frames(self.test_cam, self.detector, "stranger-0", 5):
            prediction = self.recogniser.predict(vector)
            ballot = vote.push(prediction)
            actions.append(robot.on_prediction(ballot.label, ballot.score, ballot.known).action)
        self.assertNotIn("grant", actions)

    def test_prediction_object(self):
        camera = SimulatedCamera(NAMES, seed=5)
        camera.set_subject("Ben Okafor")
        frame, _ = camera.read()
        prediction = self.recogniser.predict(describe(self.detector.detect(frame)[0].crop(frame)))
        self.assertIsInstance(prediction, Prediction)
        self.assertTrue(0.0 <= prediction.score <= 1.0)

    def test_save_and_load(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            self.recogniser.save(path)
            restored = TemplateRecogniser.load(path)
            camera = SimulatedCamera(NAMES, seed=9)
            camera.set_subject("Chloe Martin")
            frame, _ = camera.read()
            vector = describe(self.detector.detect(frame)[0].crop(frame))
            self.assertEqual(
                self.recogniser.predict(vector).label,
                restored.predict(vector).label,
            )


if __name__ == "__main__":
    unittest.main()
