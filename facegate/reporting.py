"""Figure generation: annotated frames and console-style transcripts.

Kept in the package (not in a one-off script) because the same code produces
the screenshots used in the demonstration video, the slides and the report,
so all three always show the current build.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import display
from .vision.detector import Box

FONT_DIR = Path("C:/Windows/Fonts")


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    for name in ("consola.ttf", "consolab.ttf") if not bold else ("consolab.ttf", "consola.ttf"):
        candidate = FONT_DIR / name
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def _ui_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    for name in ("segoeui.ttf", "arial.ttf"):
        candidate = FONT_DIR / name
        if candidate.exists():
            try:
                return ImageFont.truetype(str(candidate), size)
            except Exception:
                continue
    return ImageFont.load_default()


def annotate_frame(
    frame: np.ndarray,
    box: Box | None,
    title: str,
    subtitle: str,
    accent: tuple[int, int, int] = (0, 200, 255),
) -> Image.Image:
    """Draw the HUD the operator sees: box, identity, score, LED preview."""
    image = Image.fromarray(frame).convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, image.width - 1, image.height - 1], outline=(40, 44, 52), width=3)

    if box is not None:
        draw.rectangle([box.x, box.y, box.x + box.w, box.y + box.h], outline=accent, width=3)
        label = f"{title}  {subtitle}"
        tw = draw.textlength(label, font=_ui_font(15))
        draw.rectangle([box.x, max(0, box.y - 24), box.x + tw + 12, box.y], fill=accent)
        draw.text((box.x + 6, max(1, box.y - 21)), label, fill=(10, 12, 16), font=_ui_font(15))

    draw.text((12, 8), "FaceGate / live view", fill=(200, 205, 215), font=_ui_font(14))
    return image


def compose_evidence(frame_img: Image.Image, key: str, caption: str, size: int = 190) -> Image.Image:
    """Frame on the left, micro:bit LED panel on the right, caption underneath."""
    panel = display.render(key, scale=26, gap=5).resize((size, size), Image.NEAREST)
    width = frame_img.width + size + 36
    height = max(frame_img.height, size) + 64
    canvas = Image.new("RGB", (width, height), (18, 19, 23))
    canvas.paste(frame_img, (0, 28))
    canvas.paste(panel, (frame_img.width + 24, 28 + (frame_img.height - size) // 2))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 6), caption, fill=(190, 196, 208), font=_ui_font(15))
    draw.text(
        (frame_img.width + 24, 28 + (frame_img.height - size) // 2 + size + 6),
        "micro:bit LED matrix",
        fill=(140, 146, 158),
        font=_ui_font(12),
    )
    return canvas


def console_panel(lines: list[str], width: int = 980, title: str = "facegate demo") -> Image.Image:
    """A dark terminal panel, for slides where a real screenshot is not possible."""
    line_h = 20
    height = 46 + line_h * len(lines) + 16
    canvas = Image.new("RGB", (width, height), (16, 17, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, width, 30], fill=(30, 32, 40))
    for index, colour in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        draw.ellipse([12 + index * 20, 9, 24 + index * 20, 21], fill=colour)
    draw.text((84, 7), title, fill=(150, 155, 165), font=_font(14))
    y = 42
    for line in lines:
        colour = (215, 220, 230)
        if line.startswith("$ "):
            colour = (120, 220, 160)
        elif "DENY" in line or "unknown" in line.lower():
            colour = (255, 150, 120)
        elif "GRANT" in line:
            colour = (120, 210, 255)
        draw.text((16, y), line, fill=colour, font=_font(14))
        y += line_h
    return canvas


def save(image: Image.Image, path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    return out
