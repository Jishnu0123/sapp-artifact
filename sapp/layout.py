"""
layout.py — Signal-aware layout derivation (paper Algorithm 1).

For a message with signal width s (bytes) and criticality tier, derive the
per-frame authentication layout under the 8-byte classical-CAN budget:

  single-frame  if  MIN_CTR + s + MIN_MAC <= 8
                    -> counter = MIN_CTR, MAC = 8 - MIN_CTR - s  (>= floor)
  multi-frame   otherwise
                    -> counter = MIN_CTR, MAC = MIN_MAC (floor, delivered
                       across two frames; see frame.py)

The floor guarantees a per-tier forgery bound of 2^-8*MIN_MAC regardless of s.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum

FRAME = 8


class Tier(IntEnum):
    CRITICAL = 2
    NORMAL   = 1
    LOW      = 0


# Per-tier floors (bytes)
MIN_MAC = {Tier.CRITICAL: 3, Tier.NORMAL: 2, Tier.LOW: 2}
MIN_CTR = {Tier.CRITICAL: 2, Tier.NORMAL: 2, Tier.LOW: 1}


@dataclass(frozen=True)
class LayoutEntry:
    can_id: int
    signal_bytes: int
    counter_bytes: int
    mac_bytes: int
    tier: Tier
    multi: bool

    @property
    def pforge_exp(self) -> int:
        return 8 * self.mac_bytes  # Pf = 2^-pforge_exp


def derive_layout(can_id: int, signal_bytes: int, tier: Tier) -> LayoutEntry:
    c = MIN_CTR[tier]
    floor = MIN_MAC[tier]
    if c + signal_bytes + floor <= FRAME:
        m = FRAME - c - signal_bytes          # MAC absorbs all leftover
        return LayoutEntry(can_id, signal_bytes, c, m, tier, multi=False)
    # multi-frame: two frames carry counter+signal+MAC (+1 flag byte each)
    m = floor
    block = c + signal_bytes + m
    if block > 14:                            # 2 frames * 7 usable bytes
        raise ValueError(
            f"signal {signal_bytes}B for cid {hex(can_id)} exceeds two-frame capacity"
        )
    return LayoutEntry(can_id, signal_bytes, c, m, tier, multi=True)
