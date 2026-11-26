# Sprint 2 - the car knows your face

**Dates:** 9 November 2026 - 11 November 2026 (3 days)
**Goal:** enrol a person, recognise them, show their number, refuse strangers.
**Committed:** 23 points (US-04, US-05, US-06, US-07).

## Plan

| Day | Task | Owner | Status |
|-----|------|-------|--------|
| 1 | Camera capture, Haar detector wrapper, crop pipeline | Developer | Done |
| 1 | Enrolment: 12 frames -> mean descriptor -> vault record | Developer | Done |
| 2 | Recognition: nearest-mean cosine, threshold sweep | Developer | Done |
| 2 | Stranger handling: `X` pattern, motors stop | Developer | Done |
| 3 | Integration: face -> `SHOW` -> digit, end-to-end rehearsal | Scrum Master | Done |
| 3 | Usability pass: enrolment must take under a minute | Product Owner | Done |

## Burndown

| Day | Remaining (points) | Ideal |
|-----|--------------------|-------|
| Start (9 Nov) | 23 | 23.0 |
| End of day 1 (9 Nov) | 18 | 15.3 |
| End of day 2 (10 Nov) | 8 | 7.7 |
| End of day 3 (11 Nov) | 0 | 0.0 |

## The mid-sprint change

On day 2 the first threshold sweep showed every face matching at 0.92-0.95,
including strangers. The cause: all faces share the same coarse layout, so
the raw descriptor is mostly "this is a face". The team added a *mean-face
subtraction* step and re-ran the sweep:

| | genuine | impostor (max) |
|---|---|---|
| raw descriptor | 0.99 | 0.95 |
| mean-centred | 0.85 | 0.64 |

This was not in the original plan. The product owner accepted the change
because US-07 ("refuse strangers") is a Must, and without centring it could
not be met. US-04 was descoped to a fixed centre crop when OpenCV was
unavailable on the demo laptop - delivered as the `CentreDetector` fallback,
so the story still counts as done.

## Review

- Demo: Alice shows 1, Ben shows 2, a stranger shows X and the car does not
  move. Rehearsed twice; one rehearsal had a false grant, which became US-13
  in the backlog for sprint 4.
- Accepted: US-04, US-05, US-06, US-07.
- New story added: US-13 (three-frame voting).

## Retrospective

**Keep:** measuring before tuning. The threshold table turned an argument
into a decision in ten minutes.

**Drop:** demoing from the IDE. The console scroll hid the decision line that
the audience needed to see.

**Try:** keep a `--json` dump of every run so the report figures are generated
from data instead of screenshots.
