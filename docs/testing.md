# Testing

47 unit tests, no camera and no micro:bit required.

```bash
python -m unittest discover -s tests -v
```

## What is covered

| Test file | Tests | Covers |
|-----------|-------|--------|
| `test_protocol.py` | 11 | CRC vector, round trip, corruption, truncation, bad op, sanitising |
| `test_security.py` | 16 | hash determinism, salt, tamper, sealing, vault persistence, wrong passphrase |
| `test_recognizer.py` | 7 | descriptor shape, illumination invariance, accuracy, stranger rejection, sequence test, save/load |
| `test_robot.py` | 13 | grant, deny, cooldown, hold expiry, retry, voting rules |

## Requirement traceability

| Requirement | Test |
|-------------|------|
| Display numbers | `test_robot.test_grant_shows_digit_and_drives` |
| Recognise different faces | `test_recognizer.test_identifies_enrolled_people` |
| Reject strangers | `test_recognizer.test_rejects_stranger` |
| Hash recognised faces | `test_security.TestHashing` (6 tests) |
| Do not store images | `test_security.test_no_descriptor_in_plaintext` |
| No false grant on one frame | `test_robot.TestVoting` (4 tests) |
| Survive a damaged frame | `test_protocol.test_rejects_corrupted_payload` |

## Accuracy measurement

`python tools/evaluate.py` trains on 8 frames per identity and tests on 12
unseen frames per identity plus 24 frames of six unseen people:

```
genuine  : mean 0.858  min 0.699  max 0.965
impostor : mean 0.362  min 0.026  max 0.670
threshold 0.70: false-accept  0.0%   false-reject  2.8%
```

The single false reject is a frame, not a decision: the three-frame vote
absorbs it, which is why the end-to-end demo shows 5 grants and 0 wrong
grants.

## Manual checks

1. Unplug the USB cable mid-demo: the car stops and the console reports the
   transport error instead of pretending to work.
2. Cover the camera: the matrix returns to the idle smile within 5 s.
3. Let a stranger stand still for 10 s: at most one `X` per hold period, and
   no motion.
