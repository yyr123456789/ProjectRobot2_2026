"""A deterministic face generator used for the offline demo and the tests.

Real hardware is not always available - in a lab session, on a marking
machine, or while writing this report at 1 a.m.  The simulator draws
parametric faces from a seed, so the same name always produces the same
person, and two names never produce the same face.  It replaces the camera
only; everything downstream (detector, descriptor, recogniser, hashing,
protocol, robot state machine) is the production code path.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FRAME_W, FRAME_H = 480, 360


@dataclass(frozen=True)
class FaceStyle:
    seed: int
    skin: tuple[int, int, int]
    hair: tuple[int, int, int]
    face_w: float
    face_h: float
    eye_dx: float
    eye_r: float
    eye_dy: float
    mouth_w: float
    mouth_curve: float
    hair_height: float
    glasses: bool
    beard: bool
    brow: float
    tilt: float


def _rng(name: str) -> np.random.Generator:
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


def style_for(name: str) -> FaceStyle:
    rng = _rng(name)
    # keep R > G > B with plausible ratios, so no one ends up green
    base = int(rng.integers(158, 232))
    skin = (
        base,
        int(base * rng.uniform(0.74, 0.86)),
        int(base * rng.uniform(0.58, 0.72)),
    )
    hair = tuple(int(c) for c in rng.integers(18, 95, size=3))
    return FaceStyle(
        seed=int(rng.integers(0, 2**31)),
        skin=skin,
        hair=hair,
        face_w=float(rng.uniform(0.60, 0.82)),
        face_h=float(rng.uniform(0.76, 0.96)),
        eye_dx=float(rng.uniform(0.15, 0.27)),
        eye_r=float(rng.uniform(0.030, 0.062)),
        eye_dy=float(rng.uniform(-0.20, -0.04)),
        mouth_w=float(rng.uniform(0.14, 0.30)),
        mouth_curve=float(rng.uniform(-0.06, 0.06)),
        hair_height=float(rng.uniform(0.16, 0.36)),
        glasses=bool(rng.random() < 0.30),
        beard=bool(rng.random() < 0.30),
        brow=float(rng.uniform(0.012, 0.026)),
        tilt=float(rng.uniform(-7.0, 7.0)),
    )


def render_face(style: FaceStyle, size: int = 256, jitter: tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    """Draw one face on a plain background at ``size`` x ``size``.

    Rendered at twice the requested size, tilted by the person's head angle,
    then downsampled - which hides the polygon edges that give cheap
    synthetic faces away.
    """
    target = max(size * 2, 256)
    hi = _draw_face(style, target, jitter)
    if abs(style.tilt) > 0.5:
        rotated = hi.rotate(style.tilt, resample=Image.BICUBIC, expand=True)
        left = (rotated.width - target) // 2
        top = (rotated.height - target) // 2
        hi = rotated.crop((left, top, left + target, top + target))
    return hi.resize((size, size), Image.LANCZOS).filter(
        ImageFilter.GaussianBlur(radius=max(1.0, size * 0.002))
    )


def _draw_face(style: FaceStyle, size: int, jitter: tuple[float, float]) -> Image.Image:
    """Vector pass at an arbitrary resolution."""
    canvas = Image.new("RGB", (size, size), (58, 64, 72))
    draw = ImageDraw.Draw(canvas)

    # soft studio background so the histogram equaliser sees real gradients
    for y in range(size):
        shade = int(40 + 60 * (y / max(size - 1, 1)))
        draw.line([(0, y), (size, y)], fill=(shade, shade + 6, shade + 12))

    cx = size / 2 + jitter[0] * size
    cy = size * 0.54 + jitter[1] * size
    fw = style.face_w * size / 2
    fh = style.face_h * size / 2

    # hair mass behind the face
    draw.ellipse(
        [cx - fw * 1.06, cy - fh * 1.22, cx + fw * 1.06, cy + fh * 0.30],
        fill=style.hair,
    )
    # ears
    draw.ellipse([cx - fw * 1.05, cy - fh * 0.10, cx - fw * 0.88, cy + fh * 0.22], fill=style.skin)
    draw.ellipse([cx + fw * 0.88, cy - fh * 0.10, cx + fw * 1.05, cy + fh * 0.22], fill=style.skin)
    # face
    draw.ellipse([cx - fw, cy - fh, cx + fw, cy + fh], fill=style.skin)
    # fringe: an arc of hair across the top of the forehead
    draw.chord(
        [cx - fw * 1.02, cy - fh * (1.0 + style.hair_height), cx + fw * 1.02, cy + fh * 0.34],
        180,
        360,
        fill=style.hair,
    )

    eye_y = cy + fh * style.eye_dy
    eye_dx = style.eye_dx * size
    eye_r = style.eye_r * size
    for sign in (-1, 1):
        ex = cx + sign * eye_dx
        draw.ellipse([ex - eye_r, eye_y - eye_r * 0.72, ex + eye_r, eye_y + eye_r * 0.72], fill=(248, 246, 242))
        draw.ellipse(
            [ex - eye_r * 0.44, eye_y - eye_r * 0.44, ex + eye_r * 0.44, eye_y + eye_r * 0.44],
            fill=(28, 30, 34),
        )
        # brows
        draw.line(
            [(ex - eye_r * 1.3, eye_y - eye_r * 2.2), (ex + eye_r * 1.3, eye_y - eye_r * 2.0)],
            fill=style.hair,
            width=max(2, int(style.brow * size)),
        )

    # nose
    draw.line(
        [(cx, eye_y + fh * 0.10), (cx + fw * 0.05, eye_y + fh * 0.30)],
        fill=tuple(max(0, c - 40) for c in style.skin),
        width=max(2, int(size * 0.014)),
    )

    # mouth
    mx = style.mouth_w * size
    my = cy + fh * 0.46
    draw.line(
        [(cx - mx, my), (cx, my + style.mouth_curve * size), (cx + mx, my)],
        fill=(120, 52, 56),
        width=max(2, int(size * 0.012)),
    )

    if style.beard:
        draw.chord(
            [cx - fw * 0.92, cy + fh * 0.10, cx + fw * 0.92, cy + fh * 1.02],
            15,
            165,
            fill=style.hair,
        )
        draw.chord(
            [cx - fw * 0.55, cy + fh * 0.34, cx + fw * 0.55, cy + fh * 0.80],
            15,
            165,
            fill=style.skin,
        )

    if style.glasses:
        lens = eye_r * 1.9
        draw.rectangle(
            [cx - eye_dx - lens, eye_y - lens * 0.75, cx - eye_dx + lens, eye_y + lens * 0.75],
            outline=(32, 34, 40),
            width=max(2, int(size * 0.012)),
        )
        draw.rectangle(
            [cx + eye_dx - lens, eye_y - lens * 0.75, cx + eye_dx + lens, eye_y + lens * 0.75],
            outline=(32, 34, 40),
            width=max(2, int(size * 0.012)),
        )
        draw.line(
            [(cx - eye_dx + lens, eye_y), (cx + eye_dx - lens, eye_y)],
            fill=(32, 34, 40),
            width=max(2, int(size * 0.010)),
        )

    return canvas


def compose_frame(face: Image.Image, rng: np.random.Generator, out_w: int = FRAME_W, out_h: int = FRAME_H) -> np.ndarray:
    """Place a face in a webcam-like frame with gain and sensor noise."""
    frame = Image.new("RGB", (out_w, out_h), (30, 34, 40))
    draw = ImageDraw.Draw(frame)
    for y in range(out_h):
        shade = int(24 + 34 * (1 - y / max(out_h - 1, 1)))
        draw.line([(0, y), (out_w, y)], fill=(shade, shade + 4, shade + 8))

    target = int(min(out_w, out_h) * 0.62)
    scaled = face.resize((target, target), Image.LANCZOS)
    jx = int(rng.integers(-3, 4))
    jy = int(rng.integers(-3, 4))
    frame.paste(scaled, ((out_w - target) // 2 + jx, (out_h - target) // 2 + jy))

    # A cheap 640x480 webcam look: throw the resolution away, then blow it back
    # up.  It also stops the parametric face from reading as a cartoon.
    small = frame.resize((out_w // 4, out_h // 4), Image.BILINEAR)
    frame = small.resize((out_w, out_h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.6))

    arr = np.asarray(frame, dtype=np.float32) * float(rng.uniform(0.92, 1.08))
    arr += rng.normal(0.0, 3.2, arr.shape)
    return np.clip(arr, 0, 255).astype(np.uint8)


class SimulatedCamera:
    """Camera-shaped object that streams synthetic faces."""

    name = "simulated-camera"
    _UNSET = object()

    def __init__(self, identities: list[str] | None = None, seed: int = 7):
        self.identities = identities or ["Alice Chen", "Ben Okafor", "Chloe Martin"]
        self.rng = np.random.default_rng(seed)
        self._index = 0
        self._faces = {name: render_face(style_for(name)) for name in self.identities}
        self._unknown_counter = 0
        self._subject = self._UNSET

    def set_subject(self, name: str | None) -> None:
        """Queue the next frame for ``name``; ``None`` means a stranger."""
        self._subject = name

    def clear_subject(self) -> None:
        """Go back to cycling through the enrolled identities."""
        self._subject = self._UNSET

    def read(self) -> tuple[np.ndarray | None, str | None]:
        """Return ``(frame, truth)``; truth is None for an intruder."""
        if self._subject is self._UNSET:
            subject = self.identities[self._index % len(self.identities)]
            self._index += 1
        else:
            subject = self._subject
        truth = subject if subject in self._faces else None
        if truth is None:
            self._unknown_counter += 1
            face = render_face(style_for(f"stranger-{self._unknown_counter}"))
        else:
            face = self._faces[truth]
        return compose_frame(face, self.rng), truth

    def release(self) -> None:
        return None
