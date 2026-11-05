"""Frame decoder for the micro:bit firmware (MicroPython, no dependencies).

Mirror of the host-side encoder in facegate/protocol.py: same CRC, same
layout, so a frame built on the PC decodes byte-for-byte on the board.
"""

SOF = ">"


def crc16_ccitt(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def parse(line):
    """Return (op, arg, seq) or None when the frame is damaged."""
    line = line.strip()
    if not line or not line.startswith(SOF):
        return None
    try:
        body, crc_text = line[1:].rsplit(",", 1)
        if int(crc_text, 16) != crc16_ccitt(body.encode()):
            return None
        op, rest = body.split(",", 1)
        arg, seq_text = rest.rsplit(",", 1)
        return op, arg, int(seq_text)
    except Exception:
        return None


def encode(op, arg="", seq=0):
    body = "{},{},{}".format(op, arg, seq)
    return ">{},{:04X}\n".format(body, crc16_ccitt(body.encode()))
