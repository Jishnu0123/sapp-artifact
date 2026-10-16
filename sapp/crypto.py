"""
crypto.py — Cryptographic primitives for SAPP (per-CAN-ID keys).

  - HMAC-SHA-256 with a cached template (fast per-frame)
  - HKDF-SHA-256 session keys bound to the CAN-ID
  - Constant-time truncated-tag comparison
  - Canonical MAC input:  CAN_ID || MODE || Counter || Signal
      MODE = 0x01 single-frame, 0x02 multi-frame  (binds the framing mode,
      preventing a single/multi downgrade or confusion attack)
"""
from __future__ import annotations
import hmac, hashlib, os
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

MODE_SINGLE = 0x01
MODE_MULTI  = 0x02


class HMACEngine:
    """Fast HMAC-SHA-256 keyed once; compute()/verify() only copy+update+digest."""
    __slots__ = ("_template",)

    def __init__(self, key: bytes):
        self._template = hmac.new(key, digestmod=hashlib.sha256)

    def compute(self, message: bytes, truncate_bytes: int) -> bytes:
        h = self._template.copy()
        h.update(message)
        return h.digest()[:truncate_bytes]

    def verify(self, message: bytes, tag: bytes, truncate_bytes: int) -> bool:
        return hmac.compare_digest(self.compute(message, truncate_bytes), tag)


def derive_session_key(master_key: bytes, can_id: int, epoch: int,
                       key_length: int = 16, salt: bytes | None = None) -> bytes:
    """Per-CAN-ID, per-epoch key. Only the legitimate transmitter of can_id holds it."""
    info = f"sapp|cid={can_id:#05x}|epoch={epoch}".encode()
    hkdf = HKDF(algorithm=hashes.SHA256(), length=key_length,
                salt=salt or b"sapp-default-salt", info=info)
    return hkdf.derive(master_key)


def generate_master_key(length: int = 32) -> bytes:
    return os.urandom(length)


def build_auth_input(counter: int, can_id: int, signal: bytes,
                     counter_bytes: int, multi: bool = False) -> bytes:
    """Canonical MAC input: CAN_ID || MODE || Counter || Signal.

    CAN_ID is encoded in 2 bytes, i.e. 11-bit standard identifiers (CAN 2.0A).
    """
    mode = MODE_MULTI if multi else MODE_SINGLE
    return (can_id.to_bytes(2, "big")
            + bytes([mode])
            + counter.to_bytes(counter_bytes, "big")
            + signal)
