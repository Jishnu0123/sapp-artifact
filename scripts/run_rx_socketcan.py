#!/usr/bin/env python3
"""
run_rx_socketcan.py — SAPP receiver over a real SocketCAN interface.

Listens on vcan0, verifies every frame through the SAPP shim, logs verdicts,
and on exit prints a summary and writes a per-frame CSV. Run this in one
terminal, then run run_tx_socketcan.py in another.

Usage:  PYTHONPATH=. python scripts/run_rx_socketcan.py [--channel vcan0] [--csv rx_log.csv]

Use the same --rotation value as the transmitter (default 20 s). A frame built
just before an epoch boundary and checked just after it can be rejected; this
affects at most a few frames per boundary.
"""
import argparse, os, sys, csv, signal, time
sys.path.insert(0, os.getcwd())
import can
from sapp.keys import KeyManager, DEFAULT_ROTATION_S
from sapp.shim import Receiver, Verdict
from sapp.catalogue import CATALOGUE, TESTBED, TESTBED_MASTER_KEY, check_rotation

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interface", default="socketcan", help="python-can interface")
    ap.add_argument("--channel", default="vcan0")
    ap.add_argument("--rotation", type=float, default=DEFAULT_ROTATION_S,
                    help="key-rotation period T_key in seconds")
    ap.add_argument("--csv", default="rx_log.csv")
    a = ap.parse_args()

    layouts = {cid: m.layout for cid, m in CATALOGUE.items()}
    check_rotation(TESTBED, a.rotation)              # Theorem 2: T_key <= min T_wrap
    rx = Receiver(KeyManager(TESTBED_MASTER_KEY, rotation_interval=a.rotation), layouts)
    bus = can.Bus(interface=a.interface, channel=a.channel)
    counts = {v: 0 for v in Verdict}
    log = []
    running = {"go": True}

    def stop(*_):
        running["go"] = False
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    print(f"[RX] listening on {a.channel} (Ctrl-C to stop)")
    while running["go"]:
        msg = bus.recv(timeout=0.5)
        if msg is None:
            continue
        res = rx.verify(msg.arbitration_id, bytes(msg.data))
        counts[res.verdict] += 1
        if res.verdict not in (Verdict.PENDING,):
            log.append(dict(t=round(time.time(), 4), can_id=hex(msg.arbitration_id),
                            verdict=res.verdict.value))
    bus.shutdown()

    print("\n[RX] summary:")
    for v, c in counts.items():
        if c:
            print(f"  {v.value:14s}: {c}")
    acc = counts[Verdict.ACCEPT]
    rej = sum(counts[v] for v in Verdict
              if v not in (Verdict.ACCEPT, Verdict.PENDING))
    print(f"  ACCEPTED={acc}  REJECTED={rej}")
    with open(a.csv, "w", newline="") as f:
        if log:
            w = csv.DictWriter(f, fieldnames=list(log[0].keys())); w.writeheader(); w.writerows(log)
    print(f"[RX] wrote {a.csv}")

if __name__ == "__main__":
    main()
