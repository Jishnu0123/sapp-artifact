#!/usr/bin/env python3
"""
run_tx_socketcan.py — SAPP transmitter over a real SocketCAN interface.

Sends periodic authenticated frames for every message in the testbed catalogue
(single- and multi-frame). With --attack it also injects attack traffic so you
can watch the receiver reject it live.

Usage:
  PYTHONPATH=. python scripts/run_tx_socketcan.py [--channel vcan0] [--seconds 30]
  PYTHONPATH=. python scripts/run_tx_socketcan.py --attack forgery --target 0x100

Transmitter and receiver derive the key epoch from the system clock, so both
processes must use the same --rotation value (default 20 s). A new transmitter
process starts its counters at 1, so by default it waits for the start of the
next key epoch; this way it never reuses counter values that an earlier run
already sent under the same key (--no-wait skips this).
"""
import argparse, os, sys, time, threading, random
sys.path.insert(0, os.getcwd())
import can
from sapp.keys import KeyManager, DEFAULT_ROTATION_S
from sapp.shim import Transmitter
from sapp.catalogue import CATALOGUE, TESTBED, TESTBED_MASTER_KEY, check_rotation
from sapp.frame import CONT_FIRST, CONT_SECOND

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interface", default="socketcan", help="python-can interface")
    ap.add_argument("--channel", default="vcan0")
    ap.add_argument("--rotation", type=float, default=DEFAULT_ROTATION_S,
                    help="key-rotation period T_key in seconds")
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--attack", choices=["none", "forgery", "replay", "modification"], default="none")
    ap.add_argument("--target", default="0x100")
    ap.add_argument("--no-wait", action="store_true",
                    help="start at once instead of at the next key epoch")
    a = ap.parse_args()

    layouts = {cid: m.layout for cid, m in CATALOGUE.items()}
    check_rotation(TESTBED, a.rotation)              # Theorem 2: T_key <= min T_wrap
    km = KeyManager(TESTBED_MASTER_KEY, rotation_interval=a.rotation)
    tx = Transmitter(km, layouts)
    bus = can.Bus(interface=a.interface, channel=a.channel)
    stop = threading.Event()
    if not a.no_wait:
        wait = a.rotation - (time.time() % a.rotation)
        print(f"[TX] waiting {wait:.1f}s for the next key epoch")
        time.sleep(wait)

    def send_periodic(m):
        while not stop.is_set():
            sig = os.urandom(m.layout.signal_bytes)
            for (cid, payload) in tx.build(m.can_id, sig):
                bus.send(can.Message(arbitration_id=cid, data=payload, is_extended_id=False))
            time.sleep(m.period_ms / 1000.0)

    threads = [threading.Thread(target=send_periodic, args=(m,), daemon=True)
               for m in CATALOGUE.values()]
    for t in threads:
        t.start()
    print(f"[TX] sending {len(threads)} periodic streams on {a.channel} for {a.seconds}s "
          f"(attack={a.attack})")

    if a.attack != "none":
        cid = int(a.target, 16); e = layouts[cid]
        time.sleep(1.0)
        for _ in range(2000):
            if stop.is_set():
                break
            if a.attack == "forgery":
                if e.multi:
                    bus.send(can.Message(arbitration_id=cid, data=bytes([CONT_FIRST]) + os.urandom(7), is_extended_id=False))
                    bus.send(can.Message(arbitration_id=cid, data=bytes([CONT_SECOND]) + os.urandom(7), is_extended_id=False))
                else:
                    p = os.urandom(e.counter_bytes) + os.urandom(e.signal_bytes) + os.urandom(e.mac_bytes)
                    bus.send(can.Message(arbitration_id=cid, data=p, is_extended_id=False))
            elif a.attack == "replay":
                frames = tx.build(cid, os.urandom(e.signal_bytes))
                for f in frames:
                    bus.send(can.Message(arbitration_id=f[0], data=f[1], is_extended_id=False))
                time.sleep(0.05)
                for f in frames:  # replay the same frames
                    bus.send(can.Message(arbitration_id=f[0], data=f[1], is_extended_id=False))
            elif a.attack == "modification":
                frames = tx.build(cid, os.urandom(e.signal_bytes))
                (fid, p) = frames[0]; b = bytearray(p); b[-1] ^= 0x01
                bus.send(can.Message(arbitration_id=fid, data=bytes(b), is_extended_id=False))
                for f in frames[1:]:
                    bus.send(can.Message(arbitration_id=f[0], data=f[1], is_extended_id=False))
            time.sleep(0.002)

    time.sleep(a.seconds)
    stop.set()
    time.sleep(0.3)
    bus.shutdown()
    print("[TX] done")

if __name__ == "__main__":
    main()
