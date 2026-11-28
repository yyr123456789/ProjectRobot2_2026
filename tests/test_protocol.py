"""Protocol tests: the CRC is the only thing between a wiggly cable and a wrong LED."""

import unittest

from facegate import protocol


class TestCrc(unittest.TestCase):
    def test_known_value(self):
        # CRC-16/CCITT-FALSE of "123456789" is 0x29B1
        self.assertEqual(protocol.crc16_ccitt(b"123456789"), 0x29B1)

    def test_empty(self):
        self.assertEqual(protocol.crc16_ccitt(b""), 0xFFFF)


class TestFrames(unittest.TestCase):
    def test_roundtrip(self):
        frame = protocol.encode("SHOW", "3", 17)
        self.assertTrue(frame.endswith(b"\n"))
        self.assertEqual(protocol.decode(frame), ("SHOW", "3", 17))

    def test_empty_argument(self):
        self.assertEqual(protocol.decode(protocol.encode("CLEAR", "", 0)), ("CLEAR", "", 0))

    def test_sequence_wraps_at_255(self):
        self.assertEqual(protocol.decode(protocol.encode("PING", "", 255)), ("PING", "", 255))

    def test_rejects_unknown_op(self):
        with self.assertRaises(protocol.FrameError):
            protocol.encode("DANCE", "", 1)

    def test_rejects_separator_in_argument(self):
        with self.assertRaises(protocol.FrameError):
            protocol.encode("SHOW", "1,2", 1)

    def test_rejects_out_of_range_sequence(self):
        with self.assertRaises(protocol.FrameError):
            protocol.encode("SHOW", "1", 256)

    def test_rejects_corrupted_payload(self):
        frame = protocol.encode("SHOW", "2", 9).decode()
        corrupted = frame.replace("SHOW,2,9", "SHOW,8,9")
        with self.assertRaises(protocol.FrameError):
            protocol.decode(corrupted)

    def test_rejects_missing_sof(self):
        with self.assertRaises(protocol.FrameError):
            protocol.decode("SHOW,2,9,A1F3\n")

    def test_rejects_truncated(self):
        with self.assertRaises(protocol.FrameError):
            protocol.decode(">SHOW,2,9\n")

    def test_sanitise_ignores_garbage(self):
        lines = protocol.sanitise(b"\xff\xfe\n>SHOW,1,2,AAAA\n\n")
        self.assertEqual(len(lines), 1)


if __name__ == "__main__":
    unittest.main()
