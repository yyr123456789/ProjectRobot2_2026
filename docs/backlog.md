# Product backlog

Owner: Product Owner branch (`product-owner`).
Estimates are story points on a modified Fibonacci scale; four sprints of
two to three days each, as required by the brief.

## Epics

| Epic | Goal | Sprint |
|------|------|--------|
| EP-1 Platform | A car that moves and can show a number | 1 |
| EP-2 Recognition | A car that knows who is in front of it | 2 |
| EP-3 Protection | Face data that is useless if stolen | 3 |
| EP-4 Delivery | Evidence that survives a marker without hardware | 4 |

## Stories

| ID | Epic | As a ... I want ... so that ... | Pts | Priority | Sprint | Status |
|----|------|--------------------------------|-----|----------|--------|--------|
| US-01 | EP-1 | **developer**, a micro:bit car with two motors and a battery pack, **so that** the platform can move | 5 | Must | 1 | Done |
| US-02 | EP-1 | **user**, numbers 1-9 drawn on the 5x5 matrix, **so that** the car can show who it recognised | 3 | Must | 1 | Done |
| US-03 | EP-1 | **developer**, a CRC-protected serial protocol, **so that** a bad cable cannot show a wrong number | 5 | Must | 1 | Done |
| US-04 | EP-2 | **user**, the camera to find my face in the frame, **so that** I do not have to line myself up | 5 | Must | 2 | Done |
| US-05 | EP-2 | **user**, to enrol from a dozen frames, **so that** adding a person takes under a minute | 5 | Must | 2 | Done |
| US-06 | EP-2 | **user**, the car to recognise me and show my number, **so that** the demo is personal | 8 | Must | 2 | Done |
| US-07 | EP-2 | **operator**, the car to refuse faces that are not enrolled, **so that** it is not a toy that opens for anyone | 5 | Must | 2 | Done |
| US-08 | EP-3 | **enrolled user**, only a salted hash of my face to be stored, **so that** reading the file tells nobody what I look like | 8 | Must | 3 | Done |
| US-09 | EP-3 | **security lead**, the matching template encrypted at rest, **so that** a stolen laptop leaks nothing usable | 5 | Must | 3 | Done |
| US-10 | EP-3 | **enrolled user**, no photograph to be kept after enrolment, **so that** there is nothing to leak | 3 | Must | 3 | Done |
| US-11 | EP-3 | **administrator**, the vault to be locked with a passphrase, **so that** the data cannot be read without it | 3 | Should | 3 | Done |
| US-12 | EP-4 | **demonstrator**, an offline simulation mode, **so that** the demo runs without a camera or a robot | 5 | Must | 4 | Done |
| US-13 | EP-4 | **operator**, three agreeing frames before a grant, **so that** one bad frame cannot open the door | 3 | Must | 4 | Done |
| US-14 | EP-4 | **maintainer**, an audit log of every decision, **so that** a wrong decision can be explained afterwards | 2 | Should | 4 | Done |
| US-15 | EP-4 | **marker**, an automated test suite, **so that** the claims in the report are checkable | 5 | Must | 4 | Done |

Total: 65 points. Delivered: 65.

## Acceptance criteria (examples)

**US-03 - protocol**

- Given a valid frame, when the board receives it, then it executes and answers `ACK`.
- Given a frame with one bit flipped, when the board receives it, then it answers `NAK` and changes nothing.
- Given 30% packet loss, when the host sends `SHOW 3` then `SHOW 1`, then the final
  LED state is `1` - never a stale digit.

**US-07 - rejection**

- Given a person who never enrolled, when they stand in front of the camera for
  two seconds, then the matrix shows `X` and the motors stay stopped.
- Given a valid frame, when it arrives between two decisions, then it does not
  produce an extra grant.

**US-08 - hashing**

- Given the vault file, when it is opened as text, then no JPEG, no image path
  and no plaintext descriptor appears in it.
- Given the same face and the same salt, when hashed twice, then the hash is
  identical; given a different salt, then the hash differs.

**US-12 - offline demo**

- Given a machine with Python 3.10+ and Pillow only, when
  `python -m facegate demo` runs, then it prints decisions for 22 frames and
  exits with status 0.

## Definition of Ready

- Story fits in one sprint and has a testable acceptance criterion.
- Hardware needed by the story exists in the lab (or a simulation path exists).
- The story does not depend on a story that is not yet done.

## Definition of Done

- Code merged to `main`, tests green, no secrets in the repository.
- README or docs updated if behaviour changed.
- Evidence captured (screenshot, console output or test name) for the report.
