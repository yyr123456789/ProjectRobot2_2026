# Sprint 1 - the car exists

**Dates:** 4 November 2026 - 5 November 2026 (2 days)
**Goal:** a micro:bit that moves and can show a number on command.
**Committed:** 13 points (US-01, US-02, US-03).

## Why these stories first

Nothing about face recognition is worth building until there is something
that can move and show a result. The product owner also wanted the riskiest
*unknown* retired first: nobody on the team had wired an L298N to a
micro:bit before.

## Plan

| Day | Task | Owner | Status |
|-----|------|-------|--------|
| 1 morning | Chassis, motors, battery pack, wheel alignment | Developer | Done |
| 1 afternoon | LED patterns for 1-9, `led_patterns.py` on the board | Developer | Done |
| 2 morning | Frame format, CRC table, encode/decode on both sides | Scrum Master | Done |
| 2 afternoon | Integration: host `SHOW` -> car displays `1` | Developer | Done |

## Burndown

| Day | Remaining (points) | Ideal |
|-----|--------------------|-------|
| Start (4 Nov) | 13 | 13.0 |
| End of day 1 (4 Nov) | 8 | 6.5 |
| End of day 2 (5 Nov) | 0 | 0.0 |

Day 1 ran 1.5 points behind: the left motor spun backwards because the
direction pin was wired to 15 instead of 16. Fixed by swapping two jumper
leads, not by changing code.

## Review

- Demo: `python -m facegate run --port COM5` -> the car shows 1, 2, 3 as
  typed.
- Stakeholder (the "user" persona): asked to see 7 and 9 because they look
  similar on a 5x5 matrix. Both legible.
- Accepted: US-01, US-02, US-03.

## Retrospective

**Keep:** soldering the motor leads before mounting the battery holder; it
saved a rebuild.

**Drop:** estimating the CRC work at 3 points. It took 5 because the board's
`uart.readline()` returns `None` on a partial line, which needed a buffer.

**Try:** write the acceptance test before the story; US-03's corruption test
would have caught the partial-line bug on day 1.

**Carry-over:** none.
