"""Evaluation: unknown-face rejection and identity accuracy on unseen frames.

Run from the repository root:  python tools/evaluate.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from facegate.vision.detector import CentreDetector
from facegate.vision.features import describe, cosine
from facegate.vision.simulator import SimulatedCamera

NAMES = ["Alice Chen", "Ben Okafor", "Chloe Martin"]


def grab(cam, det, subject, n):
    cam.set_subject(subject)
    out = []
    for _ in range(n):
        frame, _ = cam.read()
        out.append(describe(det.detect(frame)[0].crop(frame)))
    return out


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def main():
    det = CentreDetector()
    train_cam = SimulatedCamera(NAMES, seed=101)
    test_cam = SimulatedCamera(NAMES, seed=202)

    gallery = {n: grab(train_cam, det, n, 8) for n in NAMES}
    allv = [v for vecs in gallery.values() for v in vecs]
    mu = np.mean(allv, axis=0)
    means = {n: unit(np.mean(vecs, axis=0) - mu) for n, vecs in gallery.items()}

    def best(d):
        c = unit(d - mu)
        scored = sorted(((cosine(c, m), n) for n, m in means.items()), reverse=True)
        return scored[0], scored[1]

    print(f"{'subject':<14} {'n':>3} {'own score':>10} {'runner-up':>10} {'margin':>8}")
    own_scores, margins = [], []
    for name in NAMES:
        for d in grab(test_cam, det, name, 12):
            (s1, l1), (s2, l2) = best(d)
            correct = l1 == name
            own_scores.append(s1 if correct else s2)
            margins.append(s1 - s2)
        rows = [best(d) for d in grab(test_cam, det, name, 12)]
        s = [a[0][0] for a in rows]
        print(f"{name:<14} {len(s):>3} {np.mean(s):>10.3f} {np.max([a[1][0] for a in rows]):>10.3f} "
              f"{np.mean([a[0][0]-a[1][0] for a in rows]):>8.3f}")

    stranger_scores = []
    for i in range(6):
        for d in grab(test_cam, det, f"stranger-{i}", 4):
            stranger_scores.append(best(d)[0][0])

    print()
    print(f"genuine  : mean {np.mean(own_scores):.3f}  min {np.min(own_scores):.3f}  max {np.max(own_scores):.3f}")
    print(f"impostor : mean {np.mean(stranger_scores):.3f}  min {np.min(stranger_scores):.3f}  max {np.max(stranger_scores):.3f}")
    for t in (0.60, 0.65, 0.70, 0.75, 0.80):
        far = np.mean(np.asarray(stranger_scores) >= t)
        frr = np.mean(np.asarray(own_scores) < t)
        print(f"threshold {t:.2f}: false-accept {far:5.1%}   false-reject {frr:5.1%}")


if __name__ == "__main__":
    main()
