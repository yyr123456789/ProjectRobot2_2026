# Wire protocol

One command per line, ASCII, CRC-16/CCITT-FALSE. The same format is
implemented twice: `facegate/protocol.py` (PC) and
`firmware/microbit/protocol.py` (board).

## Frame

```
>SHOW,3,17,A1F3\n
 │    │  │   │
 │    │  │   └── CRC-16/CCITT-FALSE over "SHOW,3,17", four hex digits
 │    │  └────── sequence number 0-255, wraps
 │    └───────── argument, 0-64 characters, no comma
 └────────────── start of frame
```

| Field | Size | Notes |
|-------|------|-------|
| SOF | 1 | always `>` |
| op | 2-6 | see table below |
| arg | 0-64 | digits, pattern name, or direction |
| seq | 1-3 | echo of the host sequence, used to match the ACK |
| CRC | 4 | hex, upper case |
| terminator | 1 | `\n`; `\r` is ignored |

## Commands (host -> board)

| Op | Arg | Effect | Reply |
|----|-----|--------|-------|
| `HELLO` | `1` | reset to the friendly face | `ACK` |
| `SHOW` | `1`..`9`, `x`, `?`, `smile`, `ok` | draw that pattern | `ACK` |
| `CLEAR` | - | blank the matrix | `ACK` |
| `DRIVE` | `forward` `back` `left` `right` `stop` | motor burst | `ACK` |
| `PING` | - | liveness check | `PONG` |

## Replies (board -> host)

| Op | Arg | Meaning |
|----|-----|---------|
| `ACK` | the op that was executed | executed |
| `NAK` | `crc` or `op` | rejected, nothing changed |
| `PONG` | `fg` | alive |
| `BUTTON` | `A` or `B` | A = re-enrol request, B = emergency stop |

## Timing

| Action | Bytes | At 115200 baud |
|--------|-------|----------------|
| `SHOW,3,17,A1F3` | 17 | 1.5 ms |
| round trip including ACK | 34 | 3.0 ms |
| grant decision (3 frames @ 25 fps) | - | 120 ms |

## Error handling

- CRC mismatch: the board answers `NAK,crc,0` and **does not** change state.
- Unknown op: `NAK,op,<seq>`.
- Missing reply: the host retries the same command once with a new sequence
  number, then logs the failure and continues. Commands are idempotent, so a
  duplicate `SHOW 3` is harmless.

## Why not JSON

JSON would be 3-4x larger, needs a parser on the board (MicroPython's `json`
costs about 8 kB of RAM), and cannot be typed by hand into a serial monitor.
The cost of ASCII is 1.5 ms per command, which is invisible next to a 40 ms
frame time.

## REPL transport

When no USB-serial adapter is available, the host types MicroPython instead
of sending frames:

```
> display.show(Image("00900:09900:00900:00900:09990"))
```

There is no ACK on this path, so the host does not claim one. It is slower
(about 40 ms per command) and is documented as a fallback, not the primary
transport.
