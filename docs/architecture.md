# Architecture

## Context

The brief asks for "a robot built from micro:bit components and a Python
script" that displays numbers, recognises faces, and hashes the recognised
faces. The micro:bit cannot run a face recogniser: 128 kB of RAM, no camera
interface, no filesystem worth the name. The design therefore splits the
system at the only boundary that makes sense - the recognition happens where
the camera and the CPU are, the acting happens where the motors are.

That split is also a privacy boundary, which is the reason the socio-technical
report treats the architecture as a social decision rather than a technical
one.

## Components

```
+----------------------------- laptop -----------------------------+
|  facegate.vision.camera    webcam or SimulatedCamera             |
|  facegate.vision.detector  Haar cascade (OpenCV) or centre prior |
|  facegate.vision.features  32x32 equalised descriptor, unit norm |
|  facegate.vision.recognizer nearest-mean cosine, or OpenCV LBPH  |
|  facegate.voting           3 consecutive agreeing frames         |
|  facegate.robot            state machine: grant / deny / hold    |
|  facegate.transport        serial | repl | mock                  |
|  facegate.security         salted HMAC + sealed templates        |
+------------------------------+-----------------------------------+
                               |  >SHOW,3,17,A1F3\n
                               v
+--------------------------- micro:bit ----------------------------+
|  protocol.py   CRC-16 decode, ACK/NAK                            |
|  led_patterns  five 5x5 images                                   |
|  motors        L298N PWM on pins 13-16                           |
+------------------------------------------------------------------+
```

## Data flow

1. `camera.read()` returns an RGB frame (or a synthetic one).
2. `detector.detect()` returns boxes; the largest is used.
3. `features.describe()` crops, greyscales, equalises, resizes to 32x32,
   mean-centres and L2-normalises. **The frame is dropped here.**
4. `recognizer.predict()` compares the descriptor with the gallery means,
   after subtracting the gallery "average face".
5. `voting.push()` requires three consecutive frames to agree.
6. `robot.on_prediction()` applies the cooldown, sends `SHOW` and `DRIVE`,
   and schedules the return to idle.
7. `transport.send()` writes one CRC-protected line; the board answers
   `ACK` or `NAK`.

## Key design decisions

**D1 - Recognise on the PC, not on the board.** The micro:bit has no camera
bus and 128 kB RAM. Moving recognition to the PC is not a shortcut; it is the
only option, and it moves the personal data to the device with a disk, which
is why encryption at rest matters.

**D2 - Descriptor, not image.** A 1024-float vector is enough to match and
small enough to encrypt. Storing crops would make the vault a photo album.

**D3 - Mean-centring.** Two different faces are already 0.92 similar because
they share the same layout. Subtracting the gallery mean drops impostor
similarity to 0.36 and keeps genuine similarity at 0.86 - measured, not
assumed: `tools/evaluate.py`.

**D4 - Consecutive voting, not majority.** A majority window keeps the
previous person's votes alive for five frames, which unlocked the car for the
next person during testing. A trailing run cannot.

**D5 - ASCII frames with CRC.** Binary framing would be smaller, but the
project is marked on a serial monitor: a human-readable line can be pasted
into a terminal and debugged. 40 bytes at 115200 baud is 3.5 ms.

**D6 - Simulation as a first-class path.** `SimulatedCamera` implements the
same `read()` contract, so the demo, the tests and the report figures all run
the production code path with a stand-in camera.

## Third-party components and licences

| Component | Licence | Used for |
|-----------|---------|----------|
| Python 3.10+ | PSF | runtime |
| Pillow | HPND | decoding, resizing, figures |
| NumPy | BSD-3 | descriptors, cosine |
| OpenCV (`opencv-python`) | Apache-2.0 | Haar cascade, LBPH, camera |
| pyserial | BSD-3 | serial transport |
| micro:bit MicroPython | MIT | firmware runtime |
| L298N / chassis | hardware | motors |

The Haar cascade ships inside OpenCV (BSD-3, Intel). No face recognition
model, dataset or pre-trained embedding is redistributed, which keeps the
intellectual-property position in the socio-technical report simple.

## Failure modes

| Failure | Behaviour | Test |
|---------|-----------|------|
| Corrupt frame | board NAKs, changes nothing, host retries once | `test_protocol`, `test_link_retries_once` |
| Cable unplugged | transport raises, session stops the motors | manual |
| Camera unplugged | `read()` returns `None`, loop idles | manual |
| Stranger | `X` on the matrix, motors stop | `test_rejects_stranger` |
| Same person loitering | one grant per 2.5 s | `test_cooldown_suppresses_repeat` |
| Wrong passphrase | vault refuses to decrypt, fails closed | `test_wrong_passphrase_fails_closed` |
