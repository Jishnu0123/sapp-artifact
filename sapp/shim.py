"""
shim.py — The SAPP security shim (transmit + receive), transport-agnostic.

Transmitter.build(can_id, signal) -> list[(can_id, payload)]  (1 or 2 frames)
Receiver.verify(can_id, payload)  -> VerdictResult

The Receiver buffers Frame 1 of a multi-frame message and completes verification
when Frame 2 arrives. It returns PENDING for a stored Frame 1.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from sapp.crypto import build_auth_input
from sapp.frame import (pack_single, unpack_single, pack_multi, unpack_multi,
                        CONT_FIRST, CONT_SECOND)
from sapp.keys import KeyManager
from sapp.layout import LayoutEntry


class Verdict(Enum):
    ACCEPT = "accept"
    REJECT_MAC = "mac_mismatch"
    REJECT_CTR = "counter_stale"
    REJECT_ORPHAN = "orphan_frame"     # Frame 2 with no Frame 1
    PENDING = "pending"                # Frame 1 stored, awaiting Frame 2
    UNKNOWN_ID = "unknown_id"


@dataclass
class VerdictResult:
    verdict: Verdict
    can_id: int
    signal: Optional[bytes] = None

    @property
    def accepted(self) -> bool:
        return self.verdict is Verdict.ACCEPT


class Transmitter:
    def __init__(self, km: KeyManager, layouts: Dict[int, LayoutEntry]):
        self._km = km
        self._layouts = layouts

    def build(self, can_id: int, signal: bytes) -> List[Tuple[int, bytes]]:
        e = self._layouts[can_id]
        assert len(signal) == e.signal_bytes, (
            f"signal for {hex(can_id)} must be {e.signal_bytes}B, got {len(signal)}")
        counter = self._km.increment_counter(can_id, e.counter_bytes)
        ai = build_auth_input(counter, can_id, signal, e.counter_bytes, multi=e.multi)
        mac = self._km.engine(can_id).compute(ai, e.mac_bytes)
        if e.multi:
            f1, f2 = pack_multi(counter, signal, mac, e)
            return [(can_id, f1), (can_id, f2)]
        return [(can_id, pack_single(counter, signal, mac, e))]


class Receiver:
    def __init__(self, km: KeyManager, layouts: Dict[int, LayoutEntry]):
        self._km = km
        self._layouts = layouts
        self._reasm: Dict[int, bytes] = {}   # can_id -> stored Frame 1

    def _check(self, e: LayoutEntry, counter: int, signal: bytes, mac: bytes) -> Verdict:
        # 1) read-only freshness check (do not mutate state yet)
        if not self._km.counter_ok(e.can_id, counter):
            return Verdict.REJECT_CTR
        # 2) MAC check
        ai = build_auth_input(counter, e.can_id, signal, e.counter_bytes, multi=e.multi)
        if not self._km.engine(e.can_id).verify(ai, mac, e.mac_bytes):
            return Verdict.REJECT_MAC
        # 3) only now advance the counter — a bad-MAC frame cannot desync the receiver
        self._km.commit_counter(e.can_id, counter)
        return Verdict.ACCEPT

    def verify(self, can_id: int, payload: bytes) -> VerdictResult:
        e = self._layouts.get(can_id)
        if e is None:
            return VerdictResult(Verdict.UNKNOWN_ID, can_id)
        if not e.multi:
            pf = unpack_single(payload, e)
            v = self._check(e, pf.counter, pf.signal, pf.mac)
            return VerdictResult(v, can_id, pf.signal if v is Verdict.ACCEPT else None)
        # multi-frame reassembly
        if payload[0] == CONT_FIRST:
            self._reasm[can_id] = payload
            return VerdictResult(Verdict.PENDING, can_id)
        if payload[0] == CONT_SECOND:
            f1 = self._reasm.pop(can_id, None)
            if f1 is None:
                return VerdictResult(Verdict.REJECT_ORPHAN, can_id)
            pf = unpack_multi(f1, payload, e)
            v = self._check(e, pf.counter, pf.signal, pf.mac)
            return VerdictResult(v, can_id, pf.signal if v is Verdict.ACCEPT else None)
        return VerdictResult(Verdict.REJECT_ORPHAN, can_id)
