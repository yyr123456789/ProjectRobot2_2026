"""FaceGate firmware for the micro:bit (MicroPython).

Wiring: PC USB-serial adapter TX -> pin0, RX -> pin1, GND -> GND.
The board answers every valid frame with ACK and every corrupt frame with
NAK, so the host can tell "the car ignored me" from "the cable is loose".

Copy protocol.py, led_patterns.py, motors.py and this file to the board.
"""

from microbit import *

import led_patterns
import motors
import protocol

uart.init(baudrate=115200, tx=pin0, rx=pin1)

display.show(Image.HAPPY)
last_button = False


def send(op, arg="", seq=0):
    uart.write(protocol.encode(op, arg, seq))


while True:
    line = uart.readline()
    if line:
        frame = protocol.parse(line.decode("utf-8") if isinstance(line, bytes) else line)
        if frame is None:
            send("NAK", "crc", 0)
        else:
            op, arg, seq = frame
            if op == "HELLO":
                display.show(Image.HAPPY)
                send("ACK", op, seq)
            elif op == "SHOW":
                display.show(led_patterns.image(arg))
                send("ACK", op, seq)
            elif op == "CLEAR":
                display.clear()
                send("ACK", op, seq)
            elif op == "DRIVE":
                motors.spin(arg)
                send("ACK", op, seq)
            elif op == "PING":
                send("PONG", "fg", seq)
            else:
                send("NAK", "op", seq)

    # button A asks the host for a re-enrolment, button B stops the car
    if button_a.is_pressed() and not last_button:
        send("BUTTON", "A", 0)
        display.show(Image.ARROW_W)
    if button_b.is_pressed():
        motors.stop()
        send("BUTTON", "B", 0)
    last_button = button_a.is_pressed()
