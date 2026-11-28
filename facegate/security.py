"""Face-template protection: salted hashes and an encrypted local vault.

The brief asks for recognised faces to be hashed.  This module implements the
privacy story in three layers:

1. **Nothing raw is stored.**  A face never leaves the camera as an image; the
   pipeline reduces it to a 1024-float descriptor and discards the frame.
2. **Identity records are hashes.**  ``hmac_sha256(scrypt_key, salt, descriptor)``
   gives a 64-character fingerprint.  The salt is per identity, so two people
   who look alike (or the same person enrolled twice) never share a hash.
3. **The matching template is encrypted at rest.**  The descriptor that the
   recogniser actually needs is sealed with a SHA-256 counter-mode keystream
   derived from the vault passphrase and a per-record nonce.

The keystream construction is a teaching model, not a substitute for AES-GCM;
:mod:`facegate.security` documents that honestly because the socio-technical
report discusses it.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path

import numpy as np

KEY_LEN = 32
SALT_LEN = 16
NONCE_LEN = 16


# --------------------------------------------------------------------------
# key derivation
# --------------------------------------------------------------------------
def derive_key(passphrase: str, salt: bytes) -> bytes:
    """scrypt key derivation; intentionally slow so a stolen vault is not cheap."""
    return hashlib.scrypt(
        passphrase.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=KEY_LEN
    )


def new_salt() -> bytes:
    return os.urandom(SALT_LEN)


# --------------------------------------------------------------------------
# hashing
# --------------------------------------------------------------------------
def descriptor_bytes(descriptor: np.ndarray) -> bytes:
    """Stable byte view of a descriptor (float32, little endian, C order)."""
    return np.asarray(descriptor, dtype="<f4").reshape(-1).tobytes()


def face_hash(descriptor: np.ndarray, salt: bytes, key: bytes) -> str:
    """Salted keyed hash of one face descriptor, hex encoded."""
    mac = hmac.new(key, digestmod=hashlib.sha256)
    mac.update(salt)
    mac.update(descriptor_bytes(descriptor))
    return mac.hexdigest()


def constant_time_equal(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("ascii"), right.encode("ascii"))


# --------------------------------------------------------------------------
# symmetric sealing of the matching template
# --------------------------------------------------------------------------
def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    while sum(len(b) for b in blocks) < length:
        blocks.append(
            hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        )
        counter += 1
    return b"".join(blocks)[:length]


def seal(data: bytes, key: bytes, nonce: bytes | None = None) -> tuple[bytes, bytes]:
    nonce = nonce or os.urandom(NONCE_LEN)
    stream = _keystream(key, nonce, len(data))
    sealed = bytes(a ^ b for a, b in zip(data, stream))
    tag = hmac.new(key, nonce + sealed, hashlib.sha256).digest()[:16]
    return sealed, nonce + tag


def unseal(sealed: bytes, envelope: bytes, key: bytes) -> bytes:
    nonce, tag = envelope[:NONCE_LEN], envelope[NONCE_LEN:]
    stream = _keystream(key, nonce, len(sealed))
    data = bytes(a ^ b for a, b in zip(sealed, stream))
    expected = hmac.new(key, nonce + sealed, hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(tag, expected):
        raise ValueError("vault record failed integrity check")
    return data


# --------------------------------------------------------------------------
# vault
# --------------------------------------------------------------------------
@dataclass
class IdentityRecord:
    """One enrolled identity.  Contains no image and no plaintext descriptor."""

    sid: int
    name: str
    salt: str
    face_hash: str
    sealed: str
    envelope: str
    samples: int
    created: str
    digit: int = field(default=0)

    def as_dict(self) -> dict:
        return asdict(self)


class Vault:
    """JSON vault with per-record salts and encrypted descriptors."""

    def __init__(self, path: str | Path, passphrase: str):
        self.path = Path(path)
        self.passphrase = passphrase
        self._master_salt = b"facegate-vault-v1"
        self.key = derive_key(passphrase, self._master_salt)
        self.records: list[IdentityRecord] = []

    # -- persistence -------------------------------------------------------
    def load(self) -> "Vault":
        if self.path.exists():
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            self.records = [IdentityRecord(**row) for row in payload.get("identities", [])]
        return self

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "kdf": "scrypt(n=16384,r=8,p=1)",
            "identities": [r.as_dict() for r in self.records],
        }
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    # -- operations --------------------------------------------------------
    def next_id(self) -> int:
        return 1 + max((r.sid for r in self.records), default=0)

    def add(self, name: str, descriptor: np.ndarray, samples: int, digit: int) -> IdentityRecord:
        if not name.strip():
            raise ValueError("name must not be empty")
        salt = new_salt()
        sealed, envelope = seal(descriptor_bytes(descriptor), self.key)
        record = IdentityRecord(
            sid=self.next_id(),
            name=name.strip(),
            salt=base64.b64encode(salt).decode("ascii"),
            face_hash=face_hash(descriptor, salt, self.key),
            sealed=base64.b64encode(sealed).decode("ascii"),
            envelope=base64.b64encode(envelope).decode("ascii"),
            samples=int(samples),
            created=time.strftime("%Y-%m-%dT%H:%M:%S"),
            digit=int(digit),
        )
        self.records.append(record)
        self.save()
        return record

    def template(self, record: IdentityRecord) -> np.ndarray:
        sealed = base64.b64decode(record.sealed)
        envelope = base64.b64decode(record.envelope)
        raw = unseal(sealed, envelope, self.key)
        return np.frombuffer(raw, dtype="<f4").astype(np.float32)

    def verify(self, record: IdentityRecord, descriptor: np.ndarray) -> bool:
        """Does this descriptor hash to the stored fingerprint?"""
        salt = base64.b64decode(record.salt)
        return constant_time_equal(record.face_hash, face_hash(descriptor, salt, self.key))

    def remove(self, name: str) -> int:
        before = len(self.records)
        self.records = [r for r in self.records if r.name.lower() != name.lower()]
        self.save()
        return before - len(self.records)
