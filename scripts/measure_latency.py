#!/usr/bin/env python3
"""
measure_latency.py — per-frame shim latency + HMAC-SHA-256 microbenchmark.

Measures the SAPP shim's compute latency (build+verify) per message (Fig. 5)
and the raw HMAC-SHA-256 microbenchmark (Table VI). These are shim-compute
times; bus transport is excluded.

Usage:  PYTHONPATH=. python scripts/measure_latency.py [--iters N]
"""
import argparse, os, time, statistics, sys, hmac, hashlib
sys.path.insert(0, os.getcwd())
from sapp.crypto import generate_master_key
from sapp.keys import KeyManager
from sapp.shim import Transmitter, Receiver
from sapp.catalogue import CATALOGUE

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--iters", type=int, default=100000)
    N = ap.parse_args().iters
    master = generate_master_key()
    layouts = {cid: m.layout for cid, m in CATALOGUE.items()}

    print(f"SAPP shim latency, {N} iters/message (shim compute; transport excluded)\n" + "=" * 74)
    print(f"{'CAN ID':8s} {'name':15s} {'mode':6s} {'MAC':>4s} {'build':>9s} {'verify':>9s} {'round-trip':>11s}")
    allrt = []
    for cid, m in CATALOGUE.items():
        e = m.layout
        limit = (1 << (8 * e.counter_bytes)) - 2   # reset pair before the counter wraps
        def new_pair():
            return Transmitter(KeyManager(master), layouts), Receiver(KeyManager(master), layouts)
        tx, rx = new_pair(); used = 0
        for _ in range(min(2000, limit)):
            for f in tx.build(cid, os.urandom(e.signal_bytes)): rx.verify(*f)
            used += 1
        tx, rx = new_pair(); used = 0
        bt, vt, rt = [], [], []
        for _ in range(N):
            if used >= limit:                          # rotate outside the timed region
                tx, rx = new_pair(); used = 0
            sig = os.urandom(e.signal_bytes)
            t0 = time.perf_counter_ns(); frames = tx.build(cid, sig); t1 = time.perf_counter_ns()
            for f in frames: res = rx.verify(*f)
            t2 = time.perf_counter_ns()
            bt.append(t1 - t0); vt.append(t2 - t1); rt.append(t2 - t0); used += 1
        allrt += rt
        mode = "multi" if e.multi else "single"
        print(f"{hex(cid):8s} {m.name:15s} {mode:6s} {e.mac_bytes:>3d}B "
              f"{statistics.median(bt)/1000:>7.2f}us {statistics.median(vt)/1000:>7.2f}us "
              f"{statistics.median(rt)/1000:>9.2f}us")
    print("-" * 74)
    print(f"Overall round-trip: median {statistics.median(allrt)/1000:.2f}us  mean {statistics.mean(allrt)/1000:.2f}us")

    print("\nHMAC-SHA-256 microbenchmark (this host):")
    key = os.urandom(32)
    for size in (4, 8, 16, 32):
        msg = os.urandom(size); tt = []
        for _ in range(N):
            t0 = time.perf_counter_ns(); hmac.new(key, msg, hashlib.sha256).digest(); t1 = time.perf_counter_ns()
            tt.append(t1 - t0)
        print(f"  payload {size:2d}B: median {statistics.median(tt)/1000:.3f}us")

if __name__ == "__main__":
    main()
