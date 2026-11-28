# FaceGate

A micro:bit mini-car that recognises the person standing in front of it and
shows that person's number on its 5x5 LED matrix - and refuses to move for
anyone it has not been introduced to. Built for **Project Robot 2: Using
Agile with micro:bit Robot - Face Recognition** (NUIST / SETU, Semester 5).

The camera and the recognition run on a laptop in Python. The micro:bit is
the actuator: it shows the number and drives the motors, and it does so only
when the laptop sends a decision that survived a CRC check, a similarity
threshold and a three-frame vote.

```
 webcam ──► detector ──► 32x32 descriptor ──► cosine vs gallery ──► 3-frame vote
                                                            │
                                        ┌───────────────────┘
                                        ▼
                        serial frame  >SHOW,3,17,A1F3\n  (CRC-16)
                                        │
                                        ▼
                        micro:bit: LED matrix + motors + ACK
```

## Why this is not just "hello world with a webcam"

| Concern | How the build answers it |
|---------|--------------------------|
| A wrong frame must not show a wrong number | CRC-16 on every frame, NAK on damage, one retry |
| One bad frame must not unlock the car | three consecutive agreeing frames, then a 2.5 s cooldown |
| A stolen laptop must not leak faces | salted HMAC of the descriptor, encrypted template, no images stored |
| The marker must be able to run it | `--simulate` path: no camera, no micro:bit, no OpenCV required |

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt          # optional: opencv for live mode

python -m facegate demo                   # offline end-to-end demonstration
python -m facegate demo --evidence        # ... and write the report figures
python -m unittest discover -s tests -v   # 47 tests
```

Live mode with a webcam and a micro:bit:

```bash
python -m facegate enroll "Alice Chen" --samples 12
python -m facegate run --port COM5
```

No USB-serial adapter? Use the REPL transport, which needs only the USB
cable:

```bash
python -m facegate run --transport repl --port COM5
```

## Repository layout

```
facegate/            Python package (protocol, vision, security, robot, CLI)
firmware/microbit/   MicroPython for the board (main, protocol, LED, motors)
tests/               47 unit tests, no hardware required
tools/               evaluation, environment check, figure capture
docs/                vision, backlog, sprint records, architecture, protocol
config/              settings.json
data/                vault and logs (git-ignored)
```

## Results

Measured on the synthetic validation set (`python tools/evaluate.py`):

| Metric | Value |
|--------|-------|
| genuine similarity (mean) | 0.858 |
| impostor similarity (max, 24 frames) | 0.670 |
| operating threshold | 0.70 |
| false accepts at 0.70 | 0 / 24 frames |
| false rejects at 0.70 | 1 / 36 frames, absorbed by the 3-frame vote |
| end-to-end grant latency | 3 frames (about 120 ms at 25 fps) |

## Documentation

- [Product vision](docs/vision.md)
- [Product backlog](docs/backlog.md)
- [Architecture](docs/architecture.md)
- [Wire protocol](docs/protocol.md)
- [Testing](docs/testing.md)
- Sprint records: [1](docs/sprints/sprint-1-plan.md), [2](docs/sprints/sprint-2-plan.md),
  [3](docs/sprints/sprint-3-plan.md), [4](docs/sprints/sprint-4-plan.md)

## Licence

MIT - see [LICENSE](LICENSE). Third-party components keep their own licences;
see `docs/architecture.md` for the list.
