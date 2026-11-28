"""Face recognition backends.

``TemplateRecogniser`` is a nearest-mean cosine classifier implemented on top
of numpy only; ``LbphRecogniser`` wraps OpenCV's LBPH implementation when the
contrib package is present.  Both expose the same two methods so the rest of
the system does not care which one is active:

    fit(samples: dict[str, list[np.ndarray]]) -> None
    predict(descriptor) -> Prediction(label, score, distance)

``score`` is always "higher is better" in 0..1 so thresholds are comparable
between backends.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .features import cosine

try:  # pragma: no cover
    import cv2

    HAVE_LBPH = hasattr(cv2, "face")
except Exception:  # pragma: no cover
    cv2 = None
    HAVE_LBPH = False


@dataclass(frozen=True)
class Prediction:
    label: str
    score: float
    distance: float

    @property
    def known(self) -> bool:
        return self.label != "unknown"


class TemplateRecogniser:
    """Nearest-mean cosine classifier on *mean-centred* descriptors.

    Every face photograph shares the same coarse layout (bright forehead,
    dark eye sockets, shadow under the chin), so raw descriptors of two
    different people already look 0.9 similar.  Subtracting the gallery mean
    - the "average face" - removes that common component and leaves the part
    that actually identifies a person: eyes 0.3 cm too close together, a
    wider jaw, glasses.  The measurements in ``docs/evidence`` show stranger
    similarity dropping from 0.95 to under 0.60 after centring.
    """

    name = "template-cosine"

    def __init__(self, threshold: float = 0.70):
        self.threshold = float(threshold)
        self._means: dict[str, np.ndarray] = {}
        self._mean_face: np.ndarray | None = None

    # -- training ---------------------------------------------------------
    def fit(self, samples: dict[str, list[np.ndarray]]) -> "TemplateRecogniser":
        self._means = {}
        stacked = [np.asarray(v, dtype=np.float32) for vecs in samples.values() for v in vecs]
        self._mean_face = np.mean(stacked, axis=0) if len(stacked) > 1 else None
        for label, vectors in samples.items():
            stack = np.stack([np.asarray(v, dtype=np.float32) for v in vectors])
            mean = self._centre(stack.mean(axis=0))
            norm = float(np.linalg.norm(mean))
            if norm > 1e-9:
                self._means[label] = (mean / norm).astype(np.float32)
        return self

    def _centre(self, vector: np.ndarray) -> np.ndarray:
        if self._mean_face is None:
            return vector
        return vector - self._mean_face

    # -- inference --------------------------------------------------------
    def predict(self, descriptor: np.ndarray) -> Prediction:
        probe = self._centre(np.asarray(descriptor, dtype=np.float32))
        norm = float(np.linalg.norm(probe))
        if norm > 1e-9:
            probe = probe / norm
        best_label, best_score = "unknown", -1.0
        for label, mean in self._means.items():
            score = cosine(probe, mean)
            if score > best_score:
                best_label, best_score = label, score
        if best_score < self.threshold:
            return Prediction("unknown", max(best_score, 0.0), 1.0 - best_score)
        return Prediction(best_label, best_score, 1.0 - best_score)

    # -- persistence ------------------------------------------------------
    def save(self, path: str | Path) -> None:
        payload = {
            "backend": self.name,
            "threshold": self.threshold,
            "mean_face": None if self._mean_face is None else self._mean_face.tolist(),
            "means": {k: v.tolist() for k, v in self._means.items()},
        }
        Path(path).write_text(json.dumps(payload), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "TemplateRecogniser":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        model = cls(threshold=payload.get("threshold", 0.70))
        model._means = {
            k: np.asarray(v, dtype=np.float32) for k, v in payload["means"].items()
        }
        if payload.get("mean_face") is not None:
            model._mean_face = np.asarray(payload["mean_face"], dtype=np.float32)
        return model

    @property
    def labels(self) -> list[str]:
        return sorted(self._means)


class LbphRecogniser:
    """OpenCV LBPH wrapper; useful with a real webcam and varied lighting."""

    name = "opencv-lbph"

    def __init__(self, threshold: float = 62.0):
        if not HAVE_LBPH:
            raise RuntimeError("opencv-contrib-python is required for the LBPH backend")
        self.threshold = float(threshold)
        self._labels: list[str] = []
        self._model = cv2.face.LBPHFaceRecognizer_create()

    def fit(self, samples: dict[str, list[np.ndarray]]) -> "LbphRecogniser":
        images, ids = [], []
        self._labels = sorted(samples)
        for index, label in enumerate(self._labels):
            for descriptor in samples[label]:
                images.append(self._to_image(descriptor))
                ids.append(index)
        self._model.train(images, np.asarray(ids, dtype=np.int32))
        return self

    @staticmethod
    def _to_image(descriptor: np.ndarray) -> np.ndarray:
        side = int(round(len(descriptor) ** 0.5))
        scaled = descriptor.reshape(side, side) * 64.0 + 128.0
        return np.clip(scaled, 0, 255).astype(np.uint8)

    def predict(self, descriptor: np.ndarray) -> Prediction:
        index, distance = self._model.predict(self._to_image(descriptor))
        label = self._labels[int(index)] if 0 <= int(index) < len(self._labels) else "unknown"
        score = max(0.0, 1.0 - distance / max(self.threshold, 1e-6))
        if distance > self.threshold:
            return Prediction("unknown", 0.0, float(distance))
        return Prediction(label, min(score, 1.0), float(distance))

    @property
    def labels(self) -> list[str]:
        return list(self._labels)


def build_recogniser(threshold: float = 0.70, prefer: str = "auto"):
    """Pick LBPH when available, otherwise the portable template backend."""
    if prefer == "lbph" or (prefer == "auto" and HAVE_LBPH):
        try:
            return LbphRecogniser(threshold=max(40.0, threshold * 70.0))
        except Exception:
            pass
    return TemplateRecogniser(threshold=threshold)
