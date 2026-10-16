"""
frame.py — Wire (de)serialisation for SAPP.

Single-frame layout (8 bytes):   [Counter c][Signal s][MAC m],  c+s+m = 8
Multi-frame layout (two 8-byte frames):
    block = [Counter c][Signal s][MAC m]        (c+s+m <= 14)
    Frame 1 = [0x01][block[0:7]]
    Frame 2 = [0x02][block[7:14]]               (zero-padded)
The 1-byte continuation flag (0x01/0x02) marks frame order; the framing MODE is
also bound into the MAC input (crypto.build_auth_input) so the pair cannot be
downgraded to a single frame or spliced.
"""
from __future__ import annotations
from dataclasses import dataclass
from sapp.layout import LayoutEntry

CONT_FIRST  = 0x01
CONT_SECOND = 0x02


@dataclass
class ParsedFrame:
    counter: int
    signal: bytes
    mac: bytes


def pack_single(counter: int, signal: bytes, mac: bytes, e: LayoutEntry) -> bytes:
    assert len(signal) == e.signal_bytes and len(mac) == e.mac_bytes
    raw = counter.to_bytes(e.counter_bytes, "big") + signal + mac
    assert len(raw) == 8, f"single frame must be 8B, got {len(raw)}"
    return raw


def unpack_single(raw: bytes, e: LayoutEntry) -> ParsedFrame:
    c, s, m = e.counter_bytes, e.signal_bytes, e.mac_bytes
    return ParsedFrame(int.from_bytes(raw[:c], "big"), raw[c:c + s], raw[c + s:c + s + m])


def pack_multi(counter: int, signal: bytes, mac: bytes, e: LayoutEntry):
    block = (counter.to_bytes(e.counter_bytes, "big") + signal + mac).ljust(14, b"\x00")[:14]
    f1 = bytes([CONT_FIRST]) + block[:7]
    f2 = bytes([CONT_SECOND]) + block[7:14]
    return f1, f2


def unpack_multi(f1: bytes, f2: bytes, e: LayoutEntry) -> ParsedFrame:
    if f1[0] != CONT_FIRST or f2[0] != CONT_SECOND:
        raise ValueError("continuation flags out of order")
    block = f1[1:8] + f2[1:8]
    c, s, m = e.counter_bytes, e.signal_bytes, e.mac_bytes
    return ParsedFrame(int.from_bytes(block[:c], "big"), block[c:c + s], block[c + s:c + s + m])
