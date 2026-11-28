"""Enrolment: turn a handful of frames into a protected identity record."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .security import Vault
from .vision.features import describe
from .vision.recognizer import TemplateRecogniser


@dataclass
class EnrolmentResult:
    name: str
    samples: int
    face_hash: str
    descriptor: np.ndarray


def capture_samples(camera, count: int = 12, min_gap: float = 0.0) -> list[np.ndarray]:
    """Collect descriptors from ``count`` frames that contain a face."""
    samples: list[np.ndarray] = []
    attempts = 0
    while len(samples) < count and attempts < count * 4:
        attempts += 1
        frame, _ = camera.read()
        if frame is None:
            break
        from .vision.detector import CentreDetector

        boxes = CentreDetector().detect(frame)
        if not boxes:
            continue
        samples.append(describe(boxes[0].crop(frame)))
    if not samples:
        raise RuntimeError("no face found during enrolment")
    return samples


def mean_descriptor(samples: list[np.ndarray]) -> np.ndarray:
    stack = np.stack(samples)
    mean = stack.mean(axis=0)
    return (mean / max(float(np.linalg.norm(mean)), 1e-9)).astype(np.float32)


def enrol(vault: Vault, name: str, samples: list[np.ndarray], digit: int | None = None) -> EnrolmentResult:
    """Add one identity.  The raw samples never reach the vault."""
    descriptor = mean_descriptor(samples)
    digit = digit if digit is not None else (len(vault.records) % 9) + 1
    record = vault.add(name=name, descriptor=descriptor, samples=len(samples), digit=digit)
    return EnrolmentResult(name=record.name, samples=record.samples, face_hash=record.face_hash, descriptor=descriptor)


def build_gallery(vault: Vault) -> dict[str, list[np.ndarray]]:
    """Decrypt every template into the samples dict the recogniser expects."""
    return {record.name: [vault.template(record)] for record in vault.records}


def train_from_vault(vault: Vault, threshold: float = 0.70) -> TemplateRecogniser:
    return TemplateRecogniser(threshold=threshold).fit(build_gallery(vault))
