"""
test_sapp.py — SAPP correctness + security tests.
Run:  PYTHONPATH=. python -m pytest tests/ -q     (or: python tests/test_sapp.py)
"""
import os, sys
sys.path.insert(0, os.getcwd())
from sapp.crypto import generate_master_key, build_auth_input
from sapp.keys import KeyManager
from sapp.shim import Transmitter, Receiver, Verdict
from sapp.frame import pack_single, CONT_FIRST, CONT_SECOND
from sapp.layout import derive_layout, Tier, MIN_MAC
from sapp.catalogue import CATALOGUE

MASTER = generate_master_key()
LAYOUTS = {cid: m.layout for cid, m in CATALOGUE.items()}

def _pair():
    return Transmitter(KeyManager(MASTER), LAYOUTS), Receiver(KeyManager(MASTER), LAYOUTS)

def test_layout_floors_hold():
    # every derived layout meets its tier's MAC floor
    for cid, m in CATALOGUE.items():
        e = m.layout
        assert e.mac_bytes >= MIN_MAC[e.tier]
        assert e.counter_bytes + e.signal_bytes + e.mac_bytes == 8 or e.multi

def test_roundtrip_single_and_multi():
    tx, rx = _pair()
    for cid, m in CATALOGUE.items():
        sig = os.urandom(m.layout.signal_bytes)
        res = None
        for f in tx.build(cid, sig):
            res = rx.verify(*f)
        assert res.accepted and res.signal == sig, f"{hex(cid)} roundtrip failed"

def test_forgery_rejected():
    _, rx = _pair(); e = LAYOUTS[0x100]
    for _ in range(20000):
        p = os.urandom(e.counter_bytes) + os.urandom(e.signal_bytes) + os.urandom(e.mac_bytes)
        assert not rx.verify(0x100, p).accepted

def test_replay_rejected():
    tx, rx = _pair()
    for _ in range(2000):
        f = tx.build(0x100, os.urandom(LAYOUTS[0x100].signal_bytes))
        rx.verify(*f[0])                       # legit
        assert not rx.verify(*f[0]).accepted   # replay

def test_modification_rejected():
    tx, rx = _pair(); e = LAYOUTS[0x100]
    for _ in range(2000):
        (cid, p) = tx.build(0x100, os.urandom(e.signal_bytes))[0]
        b = bytearray(p); b[-1] ^= 0x01
        assert not rx.verify(cid, bytes(b)).accepted

def test_multiframe_forgery_and_orphan():
    _, rx = _pair()
    for _ in range(10000):
        rx.verify(0x120, bytes([CONT_FIRST]) + os.urandom(7))
        assert not rx.verify(0x120, bytes([CONT_SECOND]) + os.urandom(7)).accepted
    assert rx.verify(0x120, bytes([CONT_SECOND]) + os.urandom(7)).verdict is Verdict.REJECT_ORPHAN

def test_source_authentication():
    # ECU holding a DIFFERENT CAN-ID key cannot forge 0x100
    rx = Receiver(KeyManager(MASTER), LAYOUTS); e = LAYOUTS[0x100]
    atk = KeyManager(MASTER).engine(0x300)
    sig = os.urandom(e.signal_bytes)
    ai = build_auth_input(5, 0x100, sig, e.counter_bytes, multi=False)
    forged = pack_single(5, sig, atk.compute(ai, e.mac_bytes), e)
    assert not rx.verify(0x100, forged).accepted

def test_counter_not_desynced_by_bad_mac():
    # a bad-MAC frame with a high counter must NOT advance the receiver state
    tx, rx = _pair(); e = LAYOUTS[0x100]
    good = tx.build(0x100, os.urandom(e.signal_bytes))[0]
    # attacker sends high-counter bad-MAC frame
    bad = (999).to_bytes(e.counter_bytes, "big") + os.urandom(e.signal_bytes) + os.urandom(e.mac_bytes)
    rx.verify(0x100, bad)                    # rejected, must not commit counter 999
    assert rx.verify(*good).accepted         # legit counter=1 still accepted

class _Clock:
    def __init__(self, t=0.0): self.t = t
    def __call__(self): return self.t

def test_rotation_check_enforces_theorem2():
    # T_key must not exceed the smallest T_wrap (0x300: 1-byte counter, 100 ms -> 25.6 s)
    from sapp.catalogue import check_rotation, TESTBED
    assert abs(check_rotation(TESTBED, 20.0) - 25.6) < 1e-9
    try:
        check_rotation(TESTBED, 60.0); assert False, "60 s must be rejected"
    except ValueError:
        pass

def test_epochs_agree_across_processes_and_counters_restart():
    # TX and RX start at different times (separate processes); the epoch comes
    # from the shared clock, so they still agree. 600 frames of 0x300 (1-byte
    # counter) span 3 epochs without the counter wrapping.
    clk = _Clock(5.0); rx = Receiver(KeyManager(MASTER, 20.0, clock=clk), LAYOUTS)
    clk.t = 70.0;      tx = Transmitter(KeyManager(MASTER, 20.0, clock=clk), LAYOUTS)
    e = LAYOUTS[0x300]
    for i in range(600):
        clk.t = 70.0 + i * 0.1
        (cid, p), = tx.build(0x300, os.urandom(e.signal_bytes))
        assert rx.verify(cid, p).accepted, f"frame {i} rejected"

def test_replay_across_epoch_rejected():
    # a frame recorded in one epoch fails under the next epoch's key (Theorem 2)
    clk = _Clock(0.0)
    tx = Transmitter(KeyManager(MASTER, 20.0, clock=clk), LAYOUTS)
    rx = Receiver(KeyManager(MASTER, 20.0, clock=clk), LAYOUTS)
    f = tx.build(0x100, os.urandom(LAYOUTS[0x100].signal_bytes))[0]
    assert rx.verify(*f).accepted
    clk.t = 20.0
    assert not rx.verify(*f).accepted

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print(f"PASS {fn.__name__}")
    print(f"\nAll {len(fns)} tests passed.")
