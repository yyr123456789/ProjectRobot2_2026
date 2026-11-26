# Sprint 3 - the data is useless if stolen

**Dates:** 16 November 2026 - 17 November 2026 (2 days)
**Goal:** nothing in the vault identifies a person, even if the file is read.
**Committed:** 19 points (US-08, US-09, US-10, US-11).

## Plan

| Day | Task | Owner | Status |
|-----|------|-------|--------|
| 1 | scrypt key derivation, per-record salt, HMAC-SHA256 hash | Developer | Done |
| 1 | Remove every image write from the pipeline; audit `data/` | Developer | Done |
| 2 | Sealed template (SHA-256 counter keystream + HMAC tag) | Developer | Done |
| 2 | Passphrase handling, fail-closed behaviour, vault tests | Developer | Done |

## Burndown

| Day | Remaining (points) | Ideal |
|-----|--------------------|-------|
| Start (16 Nov) | 19 | 19.0 |
| End of day 1 (16 Nov) | 8 | 9.5 |
| End of day 2 (17 Nov) | 0 | 0.0 |

Day 1 finished ahead of plan, which gave day 2 room for the tamper test that
was not in the original task list.

## Review

- Evidence: `python -m facegate inspect` prints 64-hex hashes and salts only;
  `data/vault.json` contains no image, no path, no plaintext descriptor.
- The team showed the marker persona the file and asked them to describe the
  person from it. They could not.
- Accepted: US-08, US-09, US-10, US-11.

## Retrospective

**Keep:** writing the failing test first for the tamper case; it caught a
missing HMAC tag on the first implementation.

**Drop:** "we will document the crypto later". The design note in
`security.py` was written in the same commit as the code and is what the
socio-technical report quotes.

**Try:** a threat-model paragraph per security story. Sprint 4's audit log
came out of that habit.

## Honest limitation

The keystream construction is a teaching model, not AES-GCM. It is
confidential and tamper-evident against casual inspection, not against a
determined cryptanalyst with the passphrase. This is stated in the report
rather than hidden behind the word "encrypted".
