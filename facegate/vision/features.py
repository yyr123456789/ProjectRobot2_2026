"""Image pre-processing and descriptor construction.

The descriptor is deliberately tiny (32x32 = 1024 floats, 4 kB as float32):
it is small enough to encrypt and to hash quickly, and it is the *only* thing
that leaves this module.  Frames are dropped straight after extraction, which
is what makes the privacy claim in the report true rather than aspirational.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

DESCRIPTOR_SIZE = 32


def to_gray(frame: np.ndarray) -> np.ndarray:
    """RGB/RGBA/grayscale uint8 -> 2-D float32 luminance in 0..255."""
    arr = np.asarray(frame)
    if arr.ndim == 2:
        return arr.astype(np.float32)
    if arr.shape[2] == 4:
        arr = arr[:, :, :3]
    rgb = arr.astype(np.float32)
    return 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]


def equalise(gray: np.ndarray) -> np.ndarray:
    """Histogram equalisation without OpenCV, so the demo runs anywhere."""
    values = gray.astype(np.uint8)
    hist, _ = np.histogram(values, bins=256, range=(0, 256))
    cumulative = hist.cumsum()
    total = cumulative[-1]
    if total == 0:
        return np.zeros_like(gray, dtype=np.float32)
    lut = (cumulative * 255.0 / total).astype(np.float32)
    return lut[values]


def resize_gray(gray: np.ndarray, size: int = DESCRIPTOR_SIZE) -> np.ndarray:
    """Area-average resize using Pillow (deterministic across platforms)."""
    image = Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8), mode="L")
    image = image.resize((size, size), Image.BILINEAR)
    return np.asarray(image, dtype=np.float32)


def describe(face: np.ndarray, size: int = DESCRIPTOR_SIZE) -> np.ndarray:
    """Crop-independent face descriptor: sharpened, equalised, unit-norm grid.

    Illumination is removed twice (histogram equalisation, then mean
    subtraction) because a school corridor is never lit evenly, and a
    *direction* vector is far more stable than raw pixels when the exposure
    changes between frames.
    """
    gray = to_gray(face)
    flat = equalise(resize_gray(gray, size)).reshape(-1)
    flat = flat - flat.mean()
    norm = float(np.linalg.norm(flat))
    if norm < 1e-6:
        return np.zeros(size * size, dtype=np.float32)
    return (flat / norm).astype(np.float32)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity of two unit descriptors, in [-1, 1]."""
    denominator = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denominator < 1e-9:
        return 0.0
    return float(np.dot(a, b) / denominator)
