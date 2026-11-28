"""Face detection.

Two backends are provided because the project has to run on two very
different machines: the student laptop with OpenCV installed, and any laptop
where only Python + Pillow exist (the marker's, for example).  The Haar
cascade is the same detector family OpenCV ships with, so nothing has to be
downloaded at run time.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .features import to_gray

try:  # pragma: no cover - exercised on machines with OpenCV installed
    import cv2

    HAVE_CV2 = True
except Exception:  # pragma: no cover
    cv2 = None
    HAVE_CV2 = False


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int

    def crop(self, frame: np.ndarray) -> np.ndarray:
        height, width = frame.shape[:2]
        x0, y0 = max(0, self.x), max(0, self.y)
        x1, y1 = min(width, self.x + self.w), min(height, self.y + self.h)
        return frame[y0:y1, x0:x1]

    @property
    def area(self) -> int:
        return self.w * self.h


class HaarDetector:
    """Viola-Jones frontal face detector shipped with opencv-python."""

    name = "haar-frontalface"

    def __init__(self, scale_factor: float = 1.1, min_neighbours: int = 5, min_size: int = 60):
        if not HAVE_CV2:
            raise RuntimeError("OpenCV is not installed in this interpreter")
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.cascade = cv2.CascadeClassifier(cascade_path)
        if self.cascade.empty():
            raise RuntimeError("could not load haarcascade_frontalface_default.xml")
        self.scale_factor = scale_factor
        self.min_neighbours = min_neighbours
        self.min_size = min_size

    def detect(self, frame: np.ndarray) -> list[Box]:
        gray = to_gray(frame).astype(np.uint8)
        found = self.cascade.detectMultiScale(
            gray,
            scaleFactor=self.scale_factor,
            minNeighbors=self.min_neighbours,
            minSize=(self.min_size, self.min_size),
        )
        boxes = [Box(int(x), int(y), int(w), int(h)) for (x, y, w, h) in found]
        return sorted(boxes, key=lambda b: b.area, reverse=True)


class CentreDetector:
    """Fallback for the offline demo: assume a centred, reasonably sized face.

    It exists so the pipeline, the protocol and the tests can all run without
    OpenCV.  It is never used when a real camera and OpenCV are present.
    """

    name = "centre-fallback"

    def __init__(self, fraction: float = 0.62):
        self.fraction = fraction

    def detect(self, frame: np.ndarray) -> list[Box]:
        height, width = frame.shape[:2]
        side = int(min(height, width) * self.fraction)
        x = (width - side) // 2
        y = (height - side) // 2
        return [Box(x, y, side, side)]


def build_detector(prefer: str = "auto"):
    """Return the best detector available on this machine."""
    if prefer == "centre":
        return CentreDetector()
    if prefer == "haar":
        return HaarDetector()
    if HAVE_CV2:
        try:
            return HaarDetector()
        except Exception:
            return CentreDetector()
    return CentreDetector()
