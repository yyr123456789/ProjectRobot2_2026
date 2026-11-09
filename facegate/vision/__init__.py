"""Vision subpackage: camera, detection, descriptors, recognition, simulation."""

from .features import describe, cosine
from .detector import Box, build_detector

__all__ = ["Box", "build_detector", "cosine", "describe"]
