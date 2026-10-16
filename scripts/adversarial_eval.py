#!/usr/bin/env python3
"""
adversarial_eval.py — SAPP adversarial evaluation (in-process, Table V).

Runs the attack families against the SAPP shim and reports rejection rates plus
the empirical forgery-bound tightness. Security lives in the crypto/counter
logic, which is transport-independent, so the attacks are run at the shim
level. Writes a CSV.

Inputs are random (os.urandom), so the 1-byte bound-tightness count differs
between runs: for 500,000 trials expect about 1953 +/- 44 (2^-8 per trial).
All other rows are 0 accepted on every run.

Usage:  PYTHONPATH=. python scripts/adversarial_eval.py [--attempts N] [--csv out.csv]
"""
import argparse, os, csv, sys
sys.path.insert(0, os.getcwd())
from sapp.crypto import generate_master_key, build_auth_input
from sapp.keys import KeyManager
from sapp.shim import Transmitter, Receiver, Verdict
from sapp.frame import pack_single, CONT_FIRST, CONT_SECOND
from sapp.catalogue import CATALOGUE
from sapp.layout import LayoutEntry, Tier

MASTER = generate_master_key()
LAYOUTS = {cid: m.layout for cid, m in CATALOGUE.items()}

def pair():  # separate TX/RX key managers sharing the master (as in a real deployment)
    return Transmitter(KeyManager(MASTER), LAYOUTS), Receiver(KeyManager(MASTER), LAYOUTS)

def forgery(cid, n):
    _, rx = pair(); e = LAYOUTS[cid]; acc = 0
    if not e.multi:
        for _ in range(n):
            p = os.urandom(e.counter_bytes) + os.urandom(e.signal_bytes) + os.urandom(e.mac_bytes)
            if rx.verify(cid, p).accepted: acc += 1
    else:
        for _ in range(n):
            rx.verify(cid, bytes([CONT_FIRST]) + os.urandom(7))
            if rx.verify(cid, bytes([CONT_SECOND]) + os.urandom(7)).accepted: acc += 1
    return acc

def replay(cid, n):
    tx, rx = pair(); e = LAYOUTS[cid]; acc = 0
    for _ in range(n):
        frames = tx.build(cid, os.urandom(e.signal_bytes))
        for f in frames: rx.verify(*f)                 # legit accepted
        for f in frames: last = rx.verify(*f)          # replay -> stale
        if last.accepted: acc += 1
    return acc

def modification(cid, n):
    tx, rx = pair(); e = LAYOUTS[cid]; acc = 0
    for _ in range(n):
        frames = tx.build(cid, os.urandom(e.signal_bytes))
        (fid, p) = frames[0]; b = bytearray(p)
        b[-1] ^= 0x01                                  # flip a bit in the payload
        frames = [(fid, bytes(b))] + frames[1:]
        last = None
        for f in frames: last = rx.verify(*f)
        if last.accepted: acc += 1
    return acc

def source_auth(cid):
    rx = Receiver(KeyManager(MASTER), LAYOUTS); e = LAYOUTS[cid]
    other = next(c for c in LAYOUTS if c != cid)
    atk = KeyManager(MASTER).engine(other)             # attacker holds a DIFFERENT CAN-ID key
    sig = os.urandom(e.signal_bytes)
    ai = build_auth_input(5, cid, sig, e.counter_bytes, multi=e.multi)
    if e.multi: return None  # demonstrated on single-frame
    forged = pack_single(5, sig, atk.compute(ai, e.mac_bytes), e)
    return rx.verify(cid, forged).accepted

def bound_tightness(mac_bytes, n):
    e = LayoutEntry(0x099, 2, 2, mac_bytes, Tier.LOW, multi=False)
    rx = Receiver(KeyManager(MASTER), {0x099: e}); acc = 0; last = 0
    for _ in range(n):
        ctr = last + 1
        p = ctr.to_bytes(2, "big") + b"\x00\x00" + os.urandom(mac_bytes)
        if rx.verify(0x099, p).accepted: acc += 1; last = ctr
    return acc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attempts", type=int, default=100000)
    ap.add_argument("--csv", default="adversarial_results.csv")
    a = ap.parse_args()
    N = a.attempts

    rows = []
    print(f"SAPP adversarial evaluation (attempts={N})\n" + "=" * 78)
    print(f"{'Attack':16s} {'Target':8s} {'tier':9s} {'mode':6s} {'MAC':>4s} {'attempts':>9s} {'accepted':>9s} {'reject%':>8s}")
    print("-" * 78)
    # pick a single-frame and a multi-frame critical message
    targets = [0x100, 0x120]  # single, multi (both Critical)
    for cid in targets:
        e = LAYOUTS[cid]; mode = "multi" if e.multi else "single"
        for name, fn, att in [("Forgery", forgery, N),
                              ("Replay", replay, max(1, N // 10)),
                              ("Modification", modification, max(1, N // 10))]:
            acc = fn(cid, att)
            rej = 100 * (att - acc) / att
            print(f"{name:16s} {hex(cid):8s} {e.tier.name:9s} {mode:6s} {e.mac_bytes:>3d}B {att:>9d} {acc:>9d} {rej:>7.3f}%")
            rows.append(dict(attack=name, target=hex(cid), tier=e.tier.name, mode=mode,
                             mac_bytes=e.mac_bytes, attempts=att, accepted=acc, reject_pct=round(rej, 4)))
    # source auth
    sa = source_auth(0x100)
    print(f"{'SourceAuth':16s} {'0x100':8s} {'CRITICAL':9s} {'single':6s} {'4B':>4s} {'1':>9s} {int(bool(sa)):>9d}   {'PASS' if not sa else 'FAIL'}")
    rows.append(dict(attack="SourceAuth", target="0x100", tier="CRITICAL", mode="single",
                     mac_bytes=4, attempts=1, accepted=int(bool(sa)), reject_pct=100.0 if not sa else 0.0))
    # bound tightness
    M = max(N, 500000)
    b = bound_tightness(1, M)
    print("-" * 78)
    print(f"Bound tightness (1-byte MAC): {b}/{M} = {b/M*100:.4f}%  "
          f"(theory 1/256 = {100/256:.4f}%, ratio {(b/M)/(1/256):.3f})")
    rows.append(dict(attack="BoundTightness_1B", target="0x099", tier="LOW", mode="single",
                     mac_bytes=1, attempts=M, accepted=b, reject_pct=round(100 * (M - b) / M, 4)))

    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nWrote {a.csv}")

if __name__ == "__main__":
    main()
