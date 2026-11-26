# Sprint 4 - evidence that survives a marker

**Dates:** 23 November 2026 - 25 November 2026 (3 days)
**Goal:** the demonstration and the evidence can be reproduced without the
hardware, and every claim is backed by a test or a measurement.
**Committed:** 15 points (US-12, US-13, US-14, US-15).

## Plan

| Day | Task | Owner | Status |
|-----|------|-------|--------|
| 1 | `SimulatedCamera`, synthetic faces, `--simulate` flag | Developer | Done |
| 1 | Consecutive three-frame vote in the decision path | Developer | Done |
| 2 | CSV audit log, `--json` run summary | Developer | Done |
| 2 | 46 unit tests, requirement traceability table | Scrum Master | Done |
| 3 | Figure capture, README, architecture and protocol docs | Product Owner | Done |

## Burndown

| Day | Remaining (points) | Ideal |
|-----|--------------------|-------|
| Start (23 Nov) | 15 | 15.0 |
| End of day 1 (23 Nov) | 10 | 10.0 |
| End of day 2 (24 Nov) | 5 | 5.0 |
| End of day 3 (25 Nov) | 0 | 0.0 |

## Review

- `python -m facegate demo` runs on a machine with Pillow only and prints 22
  decisions: 5 grants, 13 denies, 0 wrong grants.
- `python -m unittest discover -s tests` -> 46 tests, OK.
- Accepted: US-12, US-13, US-14, US-15.

## Velocity

| Sprint | Committed | Delivered |
|--------|-----------|-----------|
| 1 | 13 | 13 |
| 2 | 23 | 23 |
| 3 | 19 | 19 |
| 4 | 15 | 15 |
| **Average** | | **17.5** |

## Retrospective (whole project)

**Keep:** the rule that every claim in the report must name a command or a
test that produces it. It made the writing faster, not slower.

**Drop:** leaving the hardware demo until the last day. The one false grant
found in sprint 2's rehearsal would have been cheaper to fix in sprint 2.

**Try:** a "no-hardware Friday" once a sprint. The simulation path built in
sprint 4 would have paid for itself three times over if it had existed in
sprint 2.
