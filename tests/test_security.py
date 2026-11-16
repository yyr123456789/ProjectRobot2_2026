"""Security tests: hashes are deterministic, salted, and tamper-evident."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from facegate import security


def descriptor(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vector = rng.normal(size=1024).astype(np.float32)
    return vector / np.linalg.norm(vector)


class TestHashing(unittest.TestCase):
    def setUp(self):
        self.key = security.derive_key("correct horse battery staple", b"test-salt-000001")

    def test_same_input_same_hash(self):
        salt = security.new_salt()
        self.assertEqual(
            security.face_hash(descriptor(1), salt, self.key),
            security.face_hash(descriptor(1), salt, self.key),
        )

    def test_different_face_different_hash(self):
        salt = security.new_salt()
        self.assertNotEqual(
            security.face_hash(descriptor(1), salt, self.key),
            security.face_hash(descriptor(2), salt, self.key),
        )

    def test_salt_changes_hash(self):
        self.assertNotEqual(
            security.face_hash(descriptor(1), security.new_salt(), self.key),
            security.face_hash(descriptor(1), security.new_salt(), self.key),
        )

    def test_small_change_changes_hash(self):
        salt = security.new_salt()
        base = descriptor(1)
        tweaked = base.copy()
        tweaked[0] += 1e-4
        self.assertNotEqual(
            security.face_hash(base, salt, self.key),
            security.face_hash(tweaked, salt, self.key),
        )

    def test_hash_is_hex_sha256(self):
        digest = security.face_hash(descriptor(1), security.new_salt(), self.key)
        self.assertEqual(len(digest), 64)
        int(digest, 16)

    def test_constant_time_compare(self):
        self.assertTrue(security.constant_time_equal("abc", "abc"))
        self.assertFalse(security.constant_time_equal("abc", "abd"))


class TestSealing(unittest.TestCase):
    def setUp(self):
        self.key = security.derive_key("passphrase", b"vault-salt-01")

    def test_roundtrip(self):
        payload = b"the quick brown fox" * 10
        sealed, envelope = security.seal(payload, self.key)
        self.assertNotEqual(sealed, payload)
        self.assertEqual(security.unseal(sealed, envelope, self.key), payload)

    def test_tampered_ciphertext_detected(self):
        sealed, envelope = security.seal(b"payload", self.key)
        broken = bytearray(sealed)
        broken[0] ^= 0xFF
        with self.assertRaises(ValueError):
            security.unseal(bytes(broken), envelope, self.key)

    def test_wrong_key_detected(self):
        other = security.derive_key("other", b"vault-salt-01")
        sealed, envelope = security.seal(b"payload", self.key)
        with self.assertRaises(ValueError):
            security.unseal(sealed, envelope, other)

    def test_nonce_is_random(self):
        sealed_a, envelope_a = security.seal(b"same", self.key)
        sealed_b, envelope_b = security.seal(b"same", self.key)
        self.assertNotEqual(envelope_a, envelope_b)
        self.assertNotEqual(sealed_a, sealed_b)


class TestVault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vault.json"
        self.vault = security.Vault(self.path, "test-passphrase").load()

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_persist(self):
        self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        reloaded = security.Vault(self.path, "test-passphrase").load()
        self.assertEqual(len(reloaded.records), 1)
        self.assertEqual(reloaded.records[0].name, "Alice")

    def test_no_descriptor_in_plaintext(self):
        record = self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        raw = self.path.read_text(encoding="utf-8")
        self.assertNotIn("Alice", json.dumps(record.sealed))
        self.assertNotIn(record.sealed[:16], raw.replace(record.sealed, ""))

    def test_template_roundtrip(self):
        record = self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        restored = self.vault.template(record)
        np.testing.assert_allclose(restored, descriptor(1), rtol=1e-6)

    def test_verify(self):
        record = self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        self.assertTrue(self.vault.verify(record, descriptor(1)))
        self.assertFalse(self.vault.verify(record, descriptor(2)))

    def test_unique_salts(self):
        a = self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        b = self.vault.add("Bob", descriptor(2), samples=8, digit=2)
        self.assertNotEqual(a.salt, b.salt)

    def test_remove(self):
        self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        self.assertEqual(self.vault.remove("alice"), 1)
        self.assertEqual(len(self.vault.records), 0)

    def test_wrong_passphrase_fails_closed(self):
        record = self.vault.add("Alice", descriptor(1), samples=8, digit=1)
        other = security.Vault(self.path, "wrong-passphrase").load()
        with self.assertRaises(ValueError):
            other.template(other.records[0])


if __name__ == "__main__":
    unittest.main()
