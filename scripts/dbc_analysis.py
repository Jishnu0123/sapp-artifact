#!/usr/bin/env python3
"""
dbc_analysis.py — RQ1: SAPP layouts on production DBC files (Table IV, Figs. 2-4).

For every classical-CAN message in five OpenDBC vehicle files, derive the SAPP
layout (single vs two-frame, tag size, forgery bound) via sapp.layout, and
compare it with the unfloored baseline (signals and a 2-byte counter first, the
tag gets whatever is left, no minimum, no extra frame).

The five DBC files are included in dbc/opendbc/ (OpenDBC commit f95568e,
MIT licence). Usage:
  PYTHONPATH=. python scripts/dbc_analysis.py --dbc-dir dbc/opendbc --csv data/dbc_layouts.csv

Note: the CSV column `secoc_mac` holds the unfloored-baseline tag length. The
column name is kept so that figures/genfigs.py reproduces the paper figures.
"""
import argparse, os, sys, csv
from collections import defaultdict
sys.path.insert(0, os.getcwd())
from sapp.layout import Tier, derive_layout, MIN_MAC, MIN_CTR, FRAME
from sapp.catalogue import from_dbc

CRITICAL_KW = ['WHEEL_SPEED','WHEELSPEED','BRAKE','STEER','YAW','ACCEL','KINEMATIC','ABS',
               'ESP','ESC','VSA','AIRBAG','SRS','GAS_PEDAL','GAS','ACC_','LKAS','LANE','COLLISION']
NORMAL_KW   = ['ENGINE','RPM','GEAR','TRANSMISSION','PCM','CRUISE','SPEED','TORQUE','EPS',
               'THROTTLE','POWERTRAIN','MOTOR','BATTERY','CHARGE','REGEN','PEDAL']

def tier_of(name):
    u = name.upper()
    if any(k in u for k in CRITICAL_KW): return Tier.CRITICAL
    if any(k in u for k in NORMAL_KW):   return Tier.NORMAL
    return Tier.LOW

def baseline_mac(s):  # unfloored baseline: signals, 2-byte counter, tag = remainder, no floor
    return max(0, FRAME - s - 2)

DEFAULT_VEHICLES = {
    'Toyota (Prius 2010, PT)':'toyota_prius_2010_pt.dbc',
    'Honda/Acura (ILX 2016)':'acura_ilx_2016_nidec.dbc',
    'Hyundai (2015 C-CAN)':'hyundai_2015_ccan.dbc',
    'Ford (Fusion 2018, PT)':'ford_fusion_2018_pt.dbc',
    'VW (MQB platform)':'vw_mqb.dbc',
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dbc-dir", default="dbc/opendbc")
    ap.add_argument("--csv", default="data/dbc_layouts.csv")
    a = ap.parse_args()

    allrows = []; per = {}
    for vname, fname in DEFAULT_VEHICLES.items():
        path = os.path.join(a.dbc_dir, fname)
        if not os.path.exists(path):
            print(f"SKIP {fname}: not found in {a.dbc_dir}"); continue
        try:
            cat = from_dbc(path, tier_of)
        except Exception as e:
            print(f"SKIP {fname}: {type(e).__name__}"); continue
        rows = []
        for key, m in cat.items():
            try:
                e = derive_layout(m.can_id, m.signal_bytes, m.tier)
            except ValueError:
                continue  # signal too wide even for 2 frames (rare)
            label = m.name if isinstance(key, tuple) else hex(m.can_id)
            rows.append(dict(vehicle=vname, can_id=label, name=m.name, tier=m.tier.name,
                             sig=m.signal_bytes, counter=e.counter_bytes, mac=e.mac_bytes,
                             mode="multi" if e.multi else "single", pf_exp=e.pforge_exp,
                             secoc_mac=baseline_mac(m.signal_bytes)))
        per[vname] = rows; allrows += rows

    if not allrows:
        print("No DBCs analysed. Point --dbc-dir at the folder with the DBC files (default dbc/opendbc)."); return

    print("=" * 96)
    print(f"{'Vehicle':26s} {'msgs':>5s} {'Crit':>5s} {'SAPP-multi':>11s} {'Crit<floor(base)':>18s} {'SAPP-holds':>11s}")
    print("-" * 96)
    tot = defaultdict(int)
    for vname, rows in per.items():
        n = len(rows); crit = sum(1 for r in rows if r['tier'] == 'CRITICAL')
        multi = sum(1 for r in rows if r['mode'] == 'multi')
        below = sum(1 for r in rows if r['tier'] == 'CRITICAL' and r['secoc_mac'] < MIN_MAC[Tier.CRITICAL])
        holds = sum(1 for r in rows if r['tier'] == 'CRITICAL' and r['secoc_mac'] < MIN_MAC[Tier.CRITICAL]
                    and r['mac'] >= MIN_MAC[Tier.CRITICAL])
        print(f"{vname:26s} {n:>5d} {crit:>5d} {multi:>11d} {below:>18d} {holds:>11d}")
        for k, v in [('n', n), ('crit', crit), ('multi', multi), ('below', below), ('holds', holds)]:
            tot[k] += v
    print("-" * 96)
    print(f"{'TOTAL':26s} {tot['n']:>5d} {tot['crit']:>5d} {tot['multi']:>11d} {tot['below']:>18d} {tot['holds']:>11d}")
    print("=" * 96)

    print("\nWorst-case forgery bound per tier (min MAC across all layouts):")
    for tier in [Tier.CRITICAL, Tier.NORMAL, Tier.LOW]:
        tr = [r for r in allrows if r['tier'] == tier.name]
        if not tr: continue
        sapp_worst = min(r['mac'] for r in tr); base_worst = min(r['secoc_mac'] for r in tr)
        fmt = lambda mb: f"2^-{8*mb}" if mb > 0 else "2^0 (none)"
        print(f"  {tier.name:9s} ({len(tr):3d} msgs): SAPP {fmt(sapp_worst):>10s}   baseline {fmt(base_worst):>11s}")

    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys())); w.writeheader(); w.writerows(allrows)
    print(f"\n{len(allrows)} layouts written to {a.csv}")

if __name__ == "__main__":
    main()
