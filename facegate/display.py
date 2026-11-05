"""The 5x5 LED patterns shown on the micro:bit, and host-side previews.

One table, three uses: the firmware imports the same strings from
``firmware/microbit/led_patterns.py``, the host renders them so the demo can
show what the robot is displaying without a camera pointed at it, and the
report figures are generated from the same source.
"""

from __future__ import annotations

from PIL import Image, ImageDraw

PATTERNS: dict[str, tuple[str, ...]] = {
    "1": ("00900", "09900", "00900", "00900", "09990"),
    "2": ("09990", "00009", "09990", "90000", "99999"),
    "3": ("99990", "00009", "09990", "00009", "99990"),
    "4": ("90009", "90009", "99999", "00009", "00009"),
    "5": ("99999", "90000", "99990", "00009", "99990"),
    "6": ("09990", "90000", "99990", "90009", "09990"),
    "x": ("90009", "09090", "00900", "09090", "90009"),
    "?": ("09990", "00009", "00990", "00000", "00900"),
    "heart": ("09090", "99999", "99999", "09990", "00900"),
    "smile": ("00000", "90009", "90009", "09990", "00000"),
    "ok": ("00009", "00090", "00900", "09000", "90000"),
    "blank": ("00000", "00000", "00000", "00000", "00000"),
}

IDLE = "smile"
DENIED = "x"
UNKNOWN = "?"
GRANTED_DEFAULT = "1"


def pattern_for(key: str) -> tuple[str, ...]:
    return PATTERNS.get(str(key).lower(), PATTERNS["?"])


def matrix(key: str) -> list[list[int]]:
    return [[int(ch) for ch in row] for row in pattern_for(key)]


def image_literal(key: str) -> str:
    """MicroPython expression that displays this pattern over the REPL."""
    return 'display.show(Image("' + ":".join(pattern_for(key)) + '"))'


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def render(key: str, scale: int = 24, gap: int = 4, on: str = "#ff2a2a", off: str = "#1b1b20") -> Image.Image:
    """Draw the 5x5 matrix as an LED panel (used in figures and the PPT)."""
    cell = scale + gap
    pad = scale
    size = 5 * cell + gap + 2 * pad
    image = Image.new("RGB", (size, size), "#0d0d10")
    draw = ImageDraw.Draw(image)
    for row in range(5):
        for col in range(5):
            lit = matrix(key)[row][col]
            x = pad + col * cell
            y = pad + row * cell
            colour = _hex_to_rgb(on) if lit else _hex_to_rgb(off)
            draw.rounded_rectangle([x, y, x + scale, y + scale], radius=max(2, scale // 4), fill=colour)
    return image
