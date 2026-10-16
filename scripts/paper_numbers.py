#!/usr/bin/env python3
"""
paper_numbers.py — recompute the numbers quoted in the paper from data/ and
the testbed catalogue, and compare each with the value printed in the paper.

Usage:  PYTHONPATH=. python scripts/paper_numbers.py [--data data]
"""
import argparse, csv, os, sys
sys.path.insert(0, os.getcwd())
from sapp.catalogue import TESTBED, MIN_T_WRAP_S, t_wrap_s

FRAME_BITS = 111        # nominal CAN 2.0A frame, 8-byte payload, incl. inter-frame space
BITRATE = 500_000       # 500 kbit/s (System Model)
SECOC_AUTH_BYTES = 4    # SecOC Profile 1/3 in-frame: 8-bit freshness + 24-bit MAC

checks = []


def check(label, value, paper, fmt="{}"):
    shown = fmt.format(value)
    checks.append(shown == paper)
    print(f"  [{'ok' if shown == paper else 'DIFF'}] {label}: {shown}  (paper: {paper})")


def pct(a, b):
    return 100.0 * a / b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    a = ap.parse_args()
    rd = lambda f: list(csv.DictReader(open(os.path.join(a.data, f))))

    # ---------------- RQ1: production DBC layouts ----------------
    rows = rd("dbc_layouts.csv"); n = len(rows)
    sig = lambda r: int(r["sig"])
    crit = [r for r in rows if r["tier"] == "CRITICAL"]
    print("RQ1 (data/dbc_layouts.csv)")
    check("layouts", n, "280")
    z = sum(1 for r in rows if sig(r) == 8)
    check("layouts with no free byte", f"{z} ({pct(z, n):.1f}%)", "79 (28.2%)")
    check("layouts with one free byte", sum(1 for r in rows if sig(r) == 7), "28")
    nt = [r for r in rows if int(r["secoc_mac"]) == 0]
    check("baseline: layouts without a tag", f"{len(nt)} ({pct(len(nt), n):.1f}%)", "139 (49.6%)")
    check("baseline: Critical layouts without a tag", sum(1 for r in nt if r["tier"] == "CRITICAL"), "27")
    per = {}
    for r in rows:
        per.setdefault(r["vehicle"], []).append(r)
    share = {v: pct(sum(1 for r in rs if int(r["secoc_mac"]) == 0), len(rs)) for v, rs in per.items()}
    check("baseline: lowest per-vehicle untagged share", f"{min(share.values()):.1f}%", "5.3%")
    check("baseline: highest per-vehicle untagged share", f"{max(share.values()):.1f}%", "65.7%")
    check("Critical layouts", len(crit), "51")
    below = [r for r in crit if int(r["secoc_mac"]) < 3]
    check("Critical below the 3-byte floor (baseline)", len(below), "39")
    check("... of which SAPP keeps >= 3 bytes", sum(1 for r in below if int(r["mac"]) >= 3), "39")
    check("smallest SAPP tag on a Critical layout (bytes)", min(int(r["mac"]) for r in crit), "3")
    mu = [r for r in rows if r["mode"] == "multi"]
    check("SAPP two-frame layouts", f"{len(mu)} ({pct(len(mu), n):.1f}%)", "154 (55.0%)")
    check("... Low-tier", sum(1 for r in mu if r["tier"] == "LOW"), "98")
    check("... Critical-tier", sum(1 for r in mu if r["tier"] == "CRITICAL"), "39")
    sec = sum(1 for r in rows if 8 - sig(r) < SECOC_AUTH_BYTES)
    check("SecOC P1/P3 in-frame: layouts without room (no tag / extra PDU)",
          f"{pct(sec, n):.1f}%", "62.5%")
    print("  per-vehicle table (Table IV):")
    for v, rs in per.items():
        c = [r for r in rs if r["tier"] == "CRITICAL"]; b = [r for r in c if int(r["secoc_mac"]) < 3]
        print(f"    {v:26s} layouts={len(rs):3d} critical={len(c):2d} "
              f"multi={sum(1 for r in rs if r['mode'] == 'multi'):3d} below={len(b):2d} "
              f"holds={sum(1 for r in b if int(r['mac']) >= 3):2d}")

    # ---------------- RQ2: attacks and benign traffic ----------------
    print("RQ2 (data/adversarial_*.csv, data/benign_results.csv)")
    for plat, fn, paper_hits, paper_rate in (("x86", "adversarial_x86.csv", "2025", "0.4050%"),
                                             ("ARM", "adversarial_pi.csv", "1909", "0.3818%")):
        adv = rd(fn)
        att = [r for r in adv if r["attack"] in ("Forgery", "Replay", "Modification")]
        check(f"{plat}: attack attempts", f"{sum(int(r['attempts']) for r in att):,}", "240,000")
        check(f"{plat}: attacks accepted (incl. impersonation)",
              sum(int(r["accepted"]) for r in adv if r["attack"] != "BoundTightness_1B"), "0")
        bt = next(r for r in adv if r["attack"] == "BoundTightness_1B")
        hits, tries = int(bt["accepted"]), int(bt["attempts"])
        check(f"{plat}: 1-byte-tag forgeries accepted of {tries:,}", hits, paper_hits)
        check(f"{plat}: measured rate", f"{pct(hits, tries):.4f}%", paper_rate)
        check(f"{plat}: within 4% of 2^-8", abs(hits / tries * 256 - 1) < 0.04, "True")
    if os.path.exists(os.path.join(a.data, "benign_results.csv")):
        be = rd("benign_results.csv")
        check("genuine messages accepted",
              f"{sum(int(r['accepted']) for r in be):,}/{sum(int(r['messages']) for r in be):,}",
              "140,000/140,000")

    # ---------------- RQ3: time (Raspberry Pi 3 B+) ----------------
    print("RQ3 (data/latency_pi.csv, data/hmac_pi.csv)")
    lat = rd("latency_pi.csv")
    s = [float(r["roundtrip_us"]) for r in lat if r["mode"] == "single"]
    m = [float(r["roundtrip_us"]) for r in lat if r["mode"] == "multi"]
    check("one-frame round trip (us)", f"{min(s):.1f}-{max(s):.1f}", "86.1-86.5")
    check("two-frame round trip (us)", f"{min(m):.1f}-{max(m):.1f}", "101.1-101.7")
    check("worst case as share of 10 ms", f"{max(m) / 10000 * 100:.1f}%", "1.0%")
    hm = rd("hmac_pi.csv")
    check("HMAC-SHA-256, 4-32 B (us)",
          sorted({f"{float(r['median_us']):.2f}" for r in hm}), "['23.07']")

    # ---------------- RQ4: bus load of the testbed ----------------
    print(f"RQ4 (testbed catalogue, {FRAME_BITS} bits/frame, {BITRATE // 1000} kbit/s, no bit stuffing)")
    load = lambda frames_per_s: pct(frames_per_s * FRAME_BITS, BITRATE)
    fps = {mm.can_id: 1000.0 / mm.period_ms for mm in TESTBED}
    base = sum(fps.values())
    sapp = sum(f * (2 if mm.layout.multi else 1) for mm, f in zip(TESTBED, fps.values()))
    secoc = sum(f * (2 if 8 - mm.signal_bytes < SECOC_AUTH_BYTES else 1)
                for mm, f in zip(TESTBED, fps.values()))
    check("unsecured", f"{load(base):.2f}%", "7.44%")
    check("SAPP", f"{load(sapp):.2f}%", "9.10%")
    check("SAPP increase (percentage points)", f"{load(sapp) - load(base):.2f}", "1.67")
    check("SecOC P1 with separate crypto PDU", f"{load(secoc):.2f}%", "9.32%")
    check("every tag in its own frame", f"{load(2 * base):.2f}%", "14.87%")

    # ---------------- Theorem 2 / key rotation ----------------
    print("Theorem 2 (testbed catalogue)")
    check("smallest T_wrap (s)", f"{MIN_T_WRAP_S:.1f}", "25.6")
    two = min(t_wrap_s(mm.layout.counter_bytes, mm.period_ms) for mm in TESTBED
              if mm.layout.counter_bytes == 2)
    check("smallest T_wrap with a 2-byte counter > 650 s", two > 650, "True")

    print(f"\n{sum(checks)}/{len(checks)} values match the paper.")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
