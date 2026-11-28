"""Wire protocol shared by the PC host and the micro:bit firmware.

A frame is a single printable line terminated by ``\n``::

    >SHOW,3,17,A1F3\n
     ^    ^  ^   ^
     |    |  |   +-- CRC-16/CCITT over "SHOW,3,17", four hex digits
     |    |  +------ sequence number, 0-255, wraps
     |    +--------- argument (empty allowed, no comma, <= 64 chars)
     +-------------- start-of-frame marker

The format is deliberately trivial: it survives copy/paste through a serial
terminal, keeps every frame inside a single 64-byte USB packet, and the CRC
turns "the cable wiggled" into a NAK instead of a wrong LED pattern.
"""

from __future__ import annotations

SOF = ">"
MAX_ARG = 64
MAX_FRAME = 96

OPS_HOST_TO_ROBOT = frozenset({"HELLO", "SHOW", "CLEAR", "DRIVE", "PING"})
OPS_ROBOT_TO_HOST = frozenset({"ACK", "NAK", "PONG", "BUTTON", "READY"})
KNOWN_OPS = OPS_HOST_TO_ROBOT | OPS_ROBOT_TO_HOST


class FrameError(ValueError):
    """Raised when a line cannot be decoded into a valid frame."""


def crc16_ccitt(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection)."""
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def _payload(op: str, arg: str, seq: int) -> bytes:
    return f"{op},{arg},{seq}".encode("ascii")


def encode(op: str, arg: str = "", seq: int = 0) -> bytes:
    """Build one frame, newline included."""
    if op not in KNOWN_OPS:
        raise FrameError(f"unknown op {op!r}")
    arg = str(arg)
    if "," in arg or "\n" in arg or "\r" in arg:
        raise FrameError("argument may not contain separators")
    if len(arg) > MAX_ARG:
        raise FrameError("argument too long")
    if not 0 <= seq <= 255:
        raise FrameError("sequence number out of range")
    body = _payload(op, arg, seq)
    return f"{SOF}{body.decode('ascii')},{crc16_ccitt(body):04X}\n".encode("ascii")


def decode(line: str | bytes) -> tuple[str, str, int]:
    """Parse one frame; returns ``(op, arg, seq)`` or raises FrameError."""
    if isinstance(line, bytes):
        try:
            line = line.decode("ascii")
        except UnicodeDecodeError as exc:
            raise FrameError("non-ascii frame") from exc
    line = line.strip("\r\n \t")
    if not line or not line.startswith(SOF):
        raise FrameError("missing start-of-frame")
    body, _, crc_text = line[1:].rpartition(",")
    if not body or len(crc_text) != 4:
        raise FrameError("malformed frame")
    try:
        expected = int(crc_text, 16)
    except ValueError as exc:
        raise FrameError("crc is not hexadecimal") from exc
    if crc16_ccitt(body.encode("ascii")) != expected:
        raise FrameError("crc mismatch")
    op, _, rest = body.partition(",")
    arg, _, seq_text = rest.rpartition(",")
    if op not in KNOWN_OPS:
        raise FrameError(f"unknown op {op!r}")
    try:
        seq = int(seq_text)
    except ValueError as exc:
        raise FrameError("bad sequence number") from exc
    return op, arg, seq


def sanitise(raw: bytes) -> list[str]:
    """Split a byte chunk from the serial port into candidate lines."""
    return [part for part in raw.decode("ascii", "ignore").split("\n") if part.strip()]
