"""
catalogue.py — Message catalogue: (CAN-ID -> signal width, tier).

Two ways to build a catalogue:
  1. TESTBED_CATALOGUE below — a hand-defined set spanning narrow single-frame
     messages through wide multi-frame messages, for the SocketCAN testbed.
  2. from_dbc(path, tier_map) — build from a real DBC via cantools (Experiment 1).

The layout (counter/mac/single-or-multi) is DERIVED from signal width + tier by
sapp.layout.derive_layout — the catalogue only stores the semantic inputs.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Iterable, List
from sapp.layout import Tier, derive_layout, LayoutEntry
from sapp.keys import DEFAULT_ROTATION_S


@dataclass(frozen=True)
class Message:
    can_id: int
    name: str
    signal_bytes: int
    tier: Tier
    period_ms: int

    @property
    def layout(self) -> LayoutEntry:
        return derive_layout(self.can_id, self.signal_bytes, self.tier)


# Testbed catalogue: spans single-frame and multi-frame cases on purpose.
TESTBED: List[Message] = [
    Message(0x100, "WheelSpeeds",   2, Tier.CRITICAL, 10),   # single: c2 s2 m4  2^-32
    Message(0x110, "SteeringAngle", 3, Tier.CRITICAL, 10),   # single: c2 s3 m3  2^-24
    Message(0x120, "BrakeCmdWide",  6, Tier.CRITICAL, 20),   # MULTI : s6 -> floor 3B
    Message(0x200, "EngineStatus",  4, Tier.NORMAL,   20),   # single: c2 s4 m2  2^-16
    Message(0x210, "TransmissionW", 7, Tier.NORMAL,   50),   # MULTI : s7 -> floor 2B
    Message(0x300, "BodyControl",   5, Tier.LOW,      100),  # single: c1 s5 m2  2^-16
    Message(0x310, "DiagBlobWide",  8, Tier.LOW,      200),  # MULTI : s8 -> floor 2B
]

CATALOGUE: Dict[int, Message] = {m.can_id: m for m in TESTBED}


def t_wrap_s(counter_bytes: int, period_ms: float) -> float:
    """Theorem 2: T_wrap = 2^(8c) / r seconds, with r = 1000 / period_ms frames/s."""
    return (1 << (8 * counter_bytes)) * period_ms / 1000.0


def check_rotation(messages: Iterable[Message], t_key: float) -> float:
    """Enforce T_key <= min_cid T_wrap(cid) (Theorem 2) when the layout table
    is built. Two frame periods of margin are kept, because counter value 0 is
    never sent and an epoch may both start and end with a frame. Entries
    without a period (DBC-derived, period_ms == 0) are skipped. Returns the
    smallest T_wrap; raises ValueError if T_key is too long."""
    worst = None
    for m in messages:
        if m.period_ms <= 0:
            continue
        tw = t_wrap_s(m.layout.counter_bytes, m.period_ms)
        if t_key > tw - 2 * m.period_ms / 1000.0:
            raise ValueError(
                f"T_key = {t_key:g} s is too long for {m.can_id:#x} ({m.name}): its "
                f"{m.layout.counter_bytes}-byte counter wraps after {tw:g} s")
        worst = tw if worst is None else min(worst, tw)
    return worst


# Checked when the catalogue is built: 20 s <= 25.6 s (0x300, 1-byte counter, 100 ms).
MIN_T_WRAP_S = check_rotation(TESTBED, DEFAULT_ROTATION_S)


def _occupied_nonmux(msg) -> int:
    """Verified occupancy: encode each signal all-ones against a zero background,
    union the non-zero bytes. Matches a hand analytic count on 100% of pure
    little-endian messages and handles big-endian by construction."""
    dlc = msg.length; occ = set(); zero = {s.name: 0 for s in msg.signals}
    for s in msg.signals:
        d = dict(zero); d[s.name] = -1 if s.is_signed else (1 << s.length) - 1
        try:
            enc = msg.encode(d, scaling=False, strict=False, padding=False)
        except Exception:
            continue
        for i, b in enumerate(enc[:dlc]):
            if b:
                occ.add(i)
    return len(occ)


def _occupied_muxed(msg):
    """Per-selector occupancy for multiplexed messages: list of (mux_value, bytes)."""
    mux = next((s for s in msg.signals if s.is_multiplexer), None)
    if mux is None:
        return []
    sel = set()
    for s in msg.signals:
        if s.multiplexer_ids:
            sel.update(s.multiplexer_ids)
    out = []
    for v in sorted(sel):
        active = [s for s in msg.signals if s.is_multiplexer
                  or (s.multiplexer_ids and v in s.multiplexer_ids)
                  or (not s.is_multiplexer and not s.multiplexer_ids)]
        occ = set(); base = {s.name: 0 for s in active}; base[mux.name] = v
        for s in active:
            if s.is_multiplexer:
                continue
            d = dict(base); d[s.name] = -1 if s.is_signed else (1 << s.length) - 1
            try:
                enc = msg.encode(d, scaling=False, strict=False, padding=False)
            except Exception:
                continue
            for i, b in enumerate(enc[:msg.length]):
                if b:
                    occ.add(i)
        out.append((v, len(occ)))
    return out


def from_dbc(dbc_path: str, tier_of, strict: bool = False) -> Dict:
    """
    Build a catalogue from a real DBC. `tier_of(name)` returns a Tier.
    Multiplexed messages are expanded into one entry per (cid, mux) pair
    (SAPP treats each as its own layout). Keyed by a string 'id' or 'id:mux'.
    """
    import cantools
    db = cantools.database.load_file(dbc_path, strict=strict)
    out: Dict = {}
    for msg in db.messages:
        if not (0 < msg.length <= 8) or not msg.signals:
            continue
        tier = tier_of(msg.name)
        if msg.is_multiplexed():
            for v, sb in _occupied_muxed(msg):
                if sb == 0 or sb > 8:
                    continue
                key = (msg.frame_id, v)
                out[key] = Message(msg.frame_id, f"{msg.name}:m{v}", sb, tier, 0)
        else:
            sb = _occupied_nonmux(msg)
            if sb == 0 or sb > 8:
                continue
            out[msg.frame_id] = Message(msg.frame_id, msg.name, sb, tier, 0)
    return out


# Fixed master key for the SocketCAN testbed ONLY, so the separate TX and RX
# processes derive identical per-CAN-ID keys. In a real vehicle this is
# provisioned to each ECU via a secure channel — never hard-coded.
TESTBED_MASTER_KEY = bytes.fromhex(
    "00112233445566778899aabbccddeeff102132435465768798a9bacbdcedfe0f"
)
