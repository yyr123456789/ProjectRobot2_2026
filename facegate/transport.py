"""Physical and simulated links to the micro:bit.

``SerialTransport`` talks to the firmware in ``firmware/microbit/main.py``
over a USB-serial adapter wired to pins 0/1.  ``ReplTransport`` needs no
firmware at all: it opens the micro:bit's USB REPL and types MicroPython
one-liners, which is what the demo uses on a machine with only the USB cable.
``MockTransport`` is a faithful stand-in used by the tests and the offline
demo - it validates CRCs exactly like the firmware does.
"""

from __future__ import annotations

import time
from typing import Protocol

from . import protocol
from .display import image_literal

try:  # pragma: no cover
    import serial  # pyserial
    from serial.tools import list_ports
except Exception:  # pragma: no cover
    serial = None
    list_ports = None


class Transport(Protocol):
    name: str

    def send(self, op: str, arg: str = "", seq: int = 0) -> bool: ...
    def read(self, timeout: float = 0.15) -> list[tuple[str, str, int]]: ...
    def close(self) -> None: ...


class MockTransport:
    """Firmware emulator: CRC check, ACK, and a visible display state."""

    name = "mock"

    def __init__(self, drop_rate: float = 0.0, seed: int = 3):
        self.drop_rate = drop_rate
        self.state = {"display": "blank", "motion": "stop", "frames": 0, "naks": 0}
        self._rng = __import__("random").Random(seed)
        self.outbox: list[tuple[str, str, int]] = []

    def send(self, op: str, arg: str = "", seq: int = 0) -> bool:
        frame = protocol.encode(op, arg, seq)
        self.state["frames"] += 1
        try:
            decoded_op, decoded_arg, decoded_seq = protocol.decode(frame)
        except protocol.FrameError:
            self.state["naks"] += 1
            self.outbox.append(("NAK", "crc", seq))
            return False
        if self.drop_rate and self._rng.random() < self.drop_rate:
            self.state["naks"] += 1
            return False  # pretend the frame never arrived
        if decoded_op == "SHOW":
            self.state["display"] = decoded_arg
        elif decoded_op == "CLEAR":
            self.state["display"] = "blank"
        elif decoded_op == "DRIVE":
            self.state["motion"] = decoded_arg or "stop"
        self.outbox.append(("ACK", decoded_op, decoded_seq))
        return True

    def read(self, timeout: float = 0.15) -> list[tuple[str, str, int]]:
        pending, self.outbox = self.outbox, []
        return pending

    def close(self) -> None:
        return None


class SerialTransport:
    """USB-serial adapter on pins 0/1, 115200 8N1."""

    name = "serial"

    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 0.2):
        if serial is None:
            raise RuntimeError("pyserial is not installed; pip install pyserial")
        self.port = port
        self.link = serial.Serial(port, baudrate=baudrate, timeout=timeout)
        time.sleep(0.2)
        self._buffer = ""

    def send(self, op: str, arg: str = "", seq: int = 0) -> bool:
        frame = protocol.encode(op, arg, seq)
        try:
            self.link.write(frame)
            self.link.flush()
            return True
        except Exception:
            return False

    def read(self, timeout: float = 0.15) -> list[tuple[str, str, int]]:
        deadline = time.time() + timeout
        while time.time() < deadline:
            chunk = self.link.read(1)
            if not chunk:
                if self._buffer:
                    break
                continue
            self._buffer += chunk.decode("ascii", "ignore")
            if "\n" in self._buffer:
                break
        frames = []
        for line in self._buffer.split("\n")[:-1]:
            try:
                frames.append(protocol.decode(line))
            except protocol.FrameError:
                continue
        self._buffer = self._buffer.split("\n")[-1]
        return frames

    def close(self) -> None:
        self.link.close()


class ReplTransport:
    """Drive a stock micro:bit (no firmware) through its USB REPL.

    Every command is a self-contained MicroPython statement, so this works
    with the out-of-the-box MicroPython image.  It is slower than the UART
    firmware (~40 ms per command) and cannot report ACKs, which is why the
    firmware remains the primary path.
    """

    name = "repl"

    def __init__(self, port: str, baudrate: int = 115200):
        if serial is None:
            raise RuntimeError("pyserial is not installed; pip install pyserial")
        self.link = serial.Serial(port, baudrate=baudrate, timeout=0.4)
        time.sleep(0.5)
        self.link.write(b"\r\x03")  # interrupt any running program
        time.sleep(0.2)
        self.link.reset_input_buffer()

    def _exec(self, statement: str) -> bool:
        try:
            self.link.write(statement.encode("ascii") + b"\r\n")
            time.sleep(0.05)
            self.link.read(256)  # drain the echo and prompt
            return True
        except Exception:
            return False

    def send(self, op: str, arg: str = "", seq: int = 0) -> bool:
        if op == "SHOW":
            return self._exec(image_literal(arg))
        if op == "CLEAR":
            return self._exec("display.clear()")
        if op == "HELLO":
            return self._exec("display.scroll('FG1')")
        if op == "PING":
            return self._exec("display.set_pixel(2,2,9)")
        if op == "DRIVE":
            # pin map matches firmware/microbit/motors.py
            speed = {"forward": 600, "back": -600, "left": 450, "right": 450}.get(arg, 0)
            return self._exec(
                f"pin13.write_analog({max(speed,0)});pin14.write_analog({max(-speed,0)})"
            )
        return False

    def read(self, timeout: float = 0.15) -> list[tuple[str, str, int]]:
        return []

    def close(self) -> None:
        self.link.close()


def available_ports() -> list[str]:
    if list_ports is None:
        return []
    return [p.device for p in list_ports.comports()]


def open_transport(kind: str = "auto", port: str | None = None, drop_rate: float = 0.0):
    """``kind`` is 'auto', 'mock', 'serial' or 'repl'."""
    if kind == "mock":
        return MockTransport(drop_rate=drop_rate)
    if kind in {"serial", "repl"}:
        if not port:
            raise ValueError("a port is required for a hardware transport")
        if kind == "serial":
            return SerialTransport(port)
        return ReplTransport(port)
    ports = available_ports()
    if port:
        return SerialTransport(port)
    return MockTransport(drop_rate=drop_rate)
