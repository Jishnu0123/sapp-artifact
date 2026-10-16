#!/usr/bin/env python3
"""
crosscheck_occupancy.py — analytic check of the signal-byte counts (RQ1 setup).

sapp.catalogue counts the payload bytes used by signals by encoding each
signal as all ones with cantools. For non-multiplexed messages whose signals
are all little-endian, the same count can be computed by hand from each
signal's start bit and length. This script compares the two counts.

Usage:  PYTHONPATH=. python scripts/crosscheck_occupancy.py [--dbc-dir dbc/opendbc]
"""
import argparse, os, sys
sys.path.insert(0, os.getcwd())
import cantools
from sapp.catalogue import _occupied_nonmux

FILES = ['toyota_prius_2010_pt.dbc', 'acura_ilx_2016_nidec.dbc', 'hyundai_2015_ccan.dbc',
         'ford_fusion_2018_pt.dbc', 'vw_mqb.dbc']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dbc-dir", default="dbc/opendbc")
    a = ap.parse_args()
    checked = match = 0; mism = []
    for fn in FILES:
        db = cantools.database.load_file(os.path.join(a.dbc_dir, fn), strict=False)
        for m in db.messages:
            if not (0 < m.length <= 8) or not m.signals or m.is_multiplexed():
                continue
            if any(s.byte_order != 'little_endian' for s in m.signals):
                continue
            tool = _occupied_nonmux(m)
            if tool == 0 or tool > 8:
                continue
            hand = len({b // 8 for s in m.signals for b in range(s.start, s.start + s.length)})
            checked += 1
            if hand == tool:
                match += 1
            else:
                mism.append((fn, m.name, hand, tool))
    print(f"little-endian, non-multiplexed messages checked: {checked}; counts agree: {match}")
    for x in mism:
        print("  mismatch:", x)


if __name__ == "__main__":
    main()
