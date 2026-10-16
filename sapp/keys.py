"""
keys.py — Per-CAN-ID session keys and freshness counters.

Keyed by CAN-ID (a plain int). Each CAN-ID gets its own HMAC engine and
counter. Source authentication follows from the key: only the legitimate
transmitter of a CAN-ID holds its key.

Key rotation (epochs). The epoch number is derived from a shared clock,
epoch = floor(clock() / T_key), so separate transmitter and receiver
processes with synchronised clocks agree on the epoch (and on the key)
without exchanging any message. On an epoch change the per-CAN-ID keys are
re-derived and all counters restart. Theorem 2 requires
T_key <= min T_wrap; see sapp.catalogue.check_rotation.
"""
from __future__ import annotations
import time, threading
from typing import Callable, Dict, Optional
from sapp.crypto import HMACEngine, derive_session_key, generate_master_key

# Key-rotation period T_key in seconds. The paper (Replay Resistance) uses
# 20 s, below the smallest T_wrap of the testbed catalogue (25.6 s).
DEFAULT_ROTATION_S = 20.0


class CounterExhausted(RuntimeError):
    """Raised when a counter would wrap inside one epoch (T_key > T_wrap)."""


class KeyManager:
    def __init__(self, master_key: Optional[bytes] = None,
                 rotation_interval: float = DEFAULT_ROTATION_S, key_length: int = 16,
                 clock: Callable[[], float] = time.time):
        if rotation_interval <= 0:
            raise ValueError("rotation_interval must be positive")
        self._master = master_key or generate_master_key()
        self._rot = rotation_interval
        self._klen = key_length
        self._clock = clock
        self._lock = threading.Lock()
        self._engines: Dict[int, HMACEngine] = {}
        self._counters: Dict[int, int] = {}
        self._epoch = self._current_epoch()

    @property
    def epoch(self) -> int:
        return self._epoch

    def _current_epoch(self) -> int:
        return int(self._clock() // self._rot)

    def _derive(self, can_id: int) -> None:
        k = derive_session_key(self._master, can_id, self._epoch, self._klen)
        self._engines[can_id] = HMACEngine(k)

    def _maybe_rotate(self) -> None:
        e = self._current_epoch()
        if e != self._epoch:
            with self._lock:
                if e != self._epoch:
                    self._epoch = e
                    for cid in list(self._engines):
                        self._derive(cid)
                    self._counters.clear()

    def engine(self, can_id: int) -> HMACEngine:
        # No rotation check here: callers (Transmitter.build, Receiver._check)
        # run it once per frame, before the counter is touched.
        with self._lock:
            if can_id not in self._engines:
                self._derive(can_id)
            return self._engines[can_id]

    def increment_counter(self, can_id: int, counter_bytes: Optional[int] = None) -> int:
        """Next transmit counter. Rotates the epoch first if it has changed."""
        self._maybe_rotate()
        with self._lock:
            v = self._counters.get(can_id, 0) + 1
            if counter_bytes is not None and v >= (1 << (8 * counter_bytes)):
                raise CounterExhausted(
                    f"counter of {can_id:#x} ({counter_bytes} B) would wrap inside one "
                    f"epoch; choose T_key <= T_wrap (Theorem 2)")
            self._counters[can_id] = v
            return v

    def counter_ok(self, can_id: int, received: int) -> bool:
        """Read-only freshness check (does NOT advance state). Rotates first."""
        self._maybe_rotate()
        with self._lock:
            return received > self._counters.get(can_id, 0)

    def commit_counter(self, can_id: int, received: int) -> None:
        """Advance the last-accepted counter — call ONLY after the MAC verifies."""
        with self._lock:
            if received > self._counters.get(can_id, 0):
                self._counters[can_id] = received
