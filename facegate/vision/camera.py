"""Camera access: a thin OpenCV wrapper with a clear failure mode."""

from __future__ import annotations

import numpy as np

from .simulator import SimulatedCamera

try:  # pragma: no cover
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


class CameraError(RuntimeError):
    pass


class CVCamera:
    """Webcam reader.  Frames are BGR, converted to RGB on read."""

    def __init__(self, index: int = 0, width: int = 640, height: int = 480, warmup: int = 8):
        if cv2 is None:
            raise CameraError("OpenCV is not installed; run 'pip install -r requirements.txt'")
        self.capture = cv2.VideoCapture(index, cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else 0)
        if not self.capture.isOpened():
            raise CameraError(f"camera index {index} could not be opened")
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        for _ in range(warmup):  # let exposure settle before the first frame counts
            self.capture.read()

    def read(self) -> tuple[np.ndarray | None, None]:
        ok, frame = self.capture.read()
        if not ok:
            return None, None
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), None

    def release(self) -> None:
        self.capture.release()


def open_camera(mode: str = "auto", index: int = 0, identities: list[str] | None = None):
    """``mode`` is 'auto', 'live' or 'sim'; auto falls back to simulation."""
    if mode == "sim":
        return SimulatedCamera(identities)
    if mode == "live":
        return CVCamera(index)
    try:
        return CVCamera(index)
    except Exception:
        return SimulatedCamera(identities)
