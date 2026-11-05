# micro:bit firmware

Two ways to drive the board, both implemented on the host side:

| Transport | Firmware needed | Wiring | Speed | Feedback |
|-----------|-----------------|--------|-------|----------|
| `serial`  | yes (this folder) | USB-TTL adapter on pins 0/1 | ~5 ms per frame | ACK/NAK |
| `repl`    | no | USB cable only | ~40 ms per command | none |

## Flashing the firmware

1. Open <https://python.microbit.org>.
2. Create the four files `protocol.py`, `led_patterns.py`, `motors.py` and
   `main.py` from this folder and paste their contents.
3. Flash, unplug, wire the USB-TTL adapter (`TX -> pin0`, `RX -> pin1`,
   `GND -> GND`, adapter set to 3.3 V logic).
4. On the PC: `python -m facegate run --port COM5`.

## Serial transport (no adapter)

The REPL transport types MicroPython statements into the board's USB console:

    python -m facegate run --transport repl --port COM5

It is slower and gives no acknowledgement, but it needs nothing except the
USB cable that came in the box, which is what the demonstration video uses
for the LED part of the demo.

## Pin map

| Function | Pin |
|----------|-----|
| UART TX  | 0 |
| UART RX  | 1 |
| Left motor PWM | 13 |
| Right motor PWM | 14 |
| Left motor direction | 15 |
| Right motor direction | 16 |
| Button A | request re-enrolment |
| Button B | emergency stop |

Change `motors.py` if your chassis uses a different board (for example a
Maqueen, whose motors are on I2C).
