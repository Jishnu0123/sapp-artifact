#!/usr/bin/env python3
"""
benign_eval.py — genuine traffic is accepted (Table V, "Legitimate traffic" row).

Sends N genuine messages (default 20,000) for each of the 7 testbed messages
at its nominal period, through one transmitter and one receiver, in simulated
time. Keys rotate every T_key seconds (default 20 s), so the run covers many
epochs (4,000 s of bus time for the 200 ms message) and every 1-byte counter
restarts before it wraps (Theorem 2). 7 x 20,000 = 140,000 messages.

Usage:  PYTHONPATH=. python scripts/benign_eval.py [--messages N] [--rotation S] [--csv out.csv]
"""
import argparse, csv, os, sys
from collections import Counter
sys.path.insert(0, os.getcwd())
from sapp.keys import KeyManager, DEFAULT_ROTATION_S
from sapp.shim import Transmitter, Receiver, Verdict
from sapp.catalogue import TESTBED, TESTBED_MASTER_KEY, check_rotation


class SimClock:
    """Shared simulated clock (seconds) for the transmitter and receiver."""
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--messages", type=int, default=20000, help="messages per CAN ID")
    ap.add_argument("--rotation", type=float, default=DEFAULT_ROTATION_S, help="T_key in seconds")
    ap.add_argument("--csv", default="benign_results.csv")
    a = ap.parse_args()

    check_rotation(TESTBED, a.rotation)              # Theorem 2: T_key <= min T_wrap
    clk = SimClock()
    layouts = {m.can_id: m.layout for m in TESTBED}
    tx = Transmitter(KeyManager(TESTBED_MASTER_KEY, a.rotation, clock=clk), layouts)
    rxkm = KeyManager(TESTBED_MASTER_KEY, a.rotation, clock=clk)
    rx = Receiver(rxkm, layouts)

    # (time in ms, CAN ID) for every message, interleaved in time order
    events = sorted((k * m.period_ms, m.can_id) for m in TESTBED for k in range(a.messages))
    verdicts = {m.can_id: Counter() for m in TESTBED}
    epochs = {m.can_id: set() for m in TESTBED}
    for t_ms, cid in events:
        clk.t = t_ms / 1000.0
        sig = os.urandom(layouts[cid].signal_bytes)
        res = None
        for f in tx.build(cid, sig):
            res = rx.verify(*f)
        ok = res.accepted and res.signal == sig
        verdicts[cid]["accepted" if ok else res.verdict.value] += 1
        epochs[cid].add(rxkm.epoch)

    rows = []
    print(f"SAPP benign traffic: {a.messages} messages per CAN ID, T_key = {a.rotation:g} s (simulated time)")
    print(f"{'CAN ID':8s} {'mode':6s} {'period':>7s} {'epochs':>7s} {'messages':>9s} {'accepted':>9s} {'rejected':>9s}")
    for m in TESTBED:
        v = verdicts[m.can_id]; acc = v["accepted"]; rej = sum(v.values()) - acc
        mode = "multi" if m.layout.multi else "single"
        print(f"{hex(m.can_id):8s} {mode:6s} {m.period_ms:>5d}ms {len(epochs[m.can_id]):>7d} "
              f"{a.messages:>9d} {acc:>9d} {rej:>9d}")
        rows.append(dict(can_id=hex(m.can_id), mode=mode, period_ms=m.period_ms,
                         epochs=len(epochs[m.can_id]), messages=a.messages,
                         accepted=acc, rejected=rej))
    tot_acc = sum(r["accepted"] for r in rows); tot = sum(r["messages"] for r in rows)
    print(f"TOTAL: {tot_acc}/{tot} accepted, {tot - tot_acc} rejected")
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"Wrote {a.csv}")


if __name__ == "__main__":
    main()
