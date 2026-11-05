"""5x5 patterns for the micro:bit LED matrix.

Kept in sync with facegate/display.py on the PC.  If you edit one, edit the
other and run the host demo again so the figure in the report matches.
"""

PATTERNS = {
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


def image(key):
    """Return the MicroPython Image for a key, or the '?' image."""
    rows = PATTERNS.get(str(key).lower(), PATTERNS["?"])
    return Image(":".join(rows))
