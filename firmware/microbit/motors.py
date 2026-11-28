"""Motor driver for a two-wheel chassis on an L298N board.

Pin map (change to match your chassis):

    left  PWM pin13, direction pin15
    right PWM pin14, direction pin16

If you use a Maqueen chassis the motors are on I2C instead; replace this
file with the Maqueen driver, the rest of the firmware does not change.
"""

from microbit import pin13, pin14, pin15, pin16, sleep

SPEED = 600


def _write(left, right):
    pin15.write_digital(1 if left >= 0 else 0)
    pin16.write_digital(1 if right >= 0 else 0)
    pin13.write_analog(min(abs(left), 1023))
    pin14.write_analog(min(abs(right), 1023))


def forward():
    _write(SPEED, SPEED)


def back():
    _write(-SPEED, -SPEED)


def left():
    _write(SPEED // 3, SPEED)


def right():
    _write(SPEED, SPEED // 3)


def stop():
    _write(0, 0)


def spin(direction="stop"):
    if direction == "forward":
        forward()
    elif direction == "back":
        back()
    elif direction == "left":
        left()
    elif direction == "right":
        right()
    else:
        stop()
