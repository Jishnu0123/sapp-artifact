"""Regenerate the paper figures (Figs. 2-5) from the CSVs in data/.
Grayscale-safe: series are distinguished by hatch pattern as well as colour.

Usage (from the repository root):  python figures/genfigs.py
Requires matplotlib (3.10.8 was used) and numpy.

In data/dbc_layouts.csv, `secoc_mac` is the unfloored-baseline tag length
(see data/README.md); the legends below keep the wording of the submitted
figures."""
import csv, os, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from collections import Counter

matplotlib.rcParams['pdf.fonttype'] = 42        # embed TrueType, not Type 3
matplotlib.rcParams['ps.fonttype'] = 42
matplotlib.rcParams['font.family'] = 'serif'
matplotlib.rcParams['font.serif'] = ['Times New Roman', 'Nimbus Roman',
                                     'Liberation Serif', 'DejaVu Serif']
matplotlib.rcParams['mathtext.fontset'] = 'stix' # Times-like math (µ, $8-s$)

plt.rcParams.update({'font.size': 8, 'font.family': 'serif', 'axes.linewidth': 0.6,
                     'hatch.linewidth': 0.6})
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data'); OUT = os.path.join(ROOT, 'figures')
out = lambda name: os.path.join(OUT, name)
rows = list(csv.DictReader(open(os.path.join(DATA, 'dbc_layouts.csv'))))

# Fig 2: free-byte distribution
d = Counter(8 - int(r['sig']) for r in rows)
xs = list(range(9)); ys = [d.get(b, 0) for b in xs]
fig, ax = plt.subplots(figsize=(4.4, 2.1))
ax.bar(xs, ys, color='#c9d9ea', edgecolor='black', linewidth=0.5)
ax.set_xlabel('Free payload bytes after signals ($8-s$)')
ax.set_ylabel('Message layouts')
ax.set_xticks(xs); ax.set_ylim(0, max(ys) * 1.20)
for x, y in zip(xs, ys):
    if y: ax.text(x, y + 1.6, str(y), ha='center', fontsize=6.5)
ax.axvspan(-0.5, 0.5, color='0.75', alpha=0.35)
ax.text(0.0, max(ys) * 0.70, 'no room\nfor a tag', ha='center', fontsize=6)
for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
plt.tight_layout(pad=0.3); plt.savefig(out('fig_budget.pdf')); plt.close()

# Fig 4: Critical-tier tag length, unfloored baseline vs SAPP (hatched for grayscale)
crit = [r for r in rows if r['tier'] == 'CRITICAL']
def bk(m):
    m = int(m)
    return '0' if m == 0 else ('1' if m == 1 else ('2' if m == 2 else ('3' if m == 3 else '4+')))
order = ['0', '1', '2', '3', '4+']
sc = Counter(bk(r['secoc_mac']) for r in crit); sp = Counter(bk(r['mac']) for r in crit)
x = np.arange(len(order)); w = 0.38
fig, ax = plt.subplots(figsize=(4.4, 2.2))
ax.bar(x - w/2, [sc.get(k, 0) for k in order], w, label='Unfloored baseline',
       color='#f2f2f2', edgecolor='black', linewidth=0.6, hatch='////')
ax.bar(x + w/2, [sp.get(k, 0) for k in order], w, label='SAPP (ours)',
       color='#6f93bd', edgecolor='black', linewidth=0.6)
ax.axvspan(-0.5, 2.5, color='0.80', alpha=0.30)
ax.text(1.464, 33, 'below the 3-byte\nCritical floor', ha='center', fontsize=6.5)
ax.set_xticks(x); ax.set_xticklabels(order)
ax.set_xlabel('Tag length (bytes) given to Critical-tier messages')
ax.set_ylabel('Message layouts')
ax.legend(frameon=False, fontsize=7, loc='upper left')
for s2 in ('top', 'right'): ax.spines[s2].set_visible(False)
plt.tight_layout(pad=0.3); plt.savefig(out('fig_critmac.pdf')); plt.close()

# Fig 5: Pi latency, stacked (hatched for grayscale); one-frame messages first
lat = list(csv.DictReader(open(os.path.join(DATA, 'latency_pi.csv'))))
lat = [r for r in lat if r['mode'] == 'single'] + [r for r in lat if r['mode'] == 'multi']
labels = [f"{r['can_id']}\n{r['mode']}" for r in lat]
build = [float(r['build_us']) for r in lat]
ver   = [float(r['verify_us']) for r in lat]
x = np.arange(len(labels))
fig, ax = plt.subplots(figsize=(4.6, 2.2))
ax.bar(x, build, 0.6, label='build (transmitter)', color='#6f93bd',
       edgecolor='black', linewidth=0.5)
ax.bar(x, ver, 0.6, bottom=build, label='verify (receiver)', color='#f2f2f2',
       edgecolor='black', linewidth=0.5, hatch='////')
ax.axhline(100, ls=':', lw=0.8, color='black')
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=6.5)
ax.set_ylabel('Shim latency ($\\mu$s)'); ax.set_ylim(0, 120)
ax.legend(frameon=False, fontsize=7, loc='upper left', ncol=2)
for s3 in ('top', 'right'): ax.spines[s3].set_visible(False)
plt.tight_layout(pad=0.3); plt.savefig(out('fig_latency.pdf')); plt.close()

# Fig 3: per-vehicle share of layouts with no tag under the unfloored baseline
per = {}
for r in rows:
    v = r['vehicle']; per.setdefault(v, []).append(r)
short = {'Toyota (Prius 2010, PT)':'Toyota','Honda/Acura (ILX 2016)':'Honda',
         'Hyundai (2015 C-CAN)':'Hyundai','Ford (Fusion 2018, PT)':'Ford',
         'VW (MQB platform)':'VW'}
names, unauth, auth = [], [], []
for v, rs in per.items():
    z = sum(1 for r in rs if int(r['secoc_mac']) == 0)
    names.append(f"{short.get(v,v)}\n(n={len(rs)})")
    unauth.append(100*z/len(rs)); auth.append(100*(len(rs)-z)/len(rs))
x = np.arange(len(names))
fig, ax = plt.subplots(figsize=(4.6, 2.1))
ax.bar(x, unauth, 0.55, label='no tag (unfloored baseline)', color='#f2f2f2',
       edgecolor='black', linewidth=0.6, hatch='////')
ax.bar(x, auth, 0.55, bottom=unauth, label='tag assigned', color='#6f93bd',
       edgecolor='black', linewidth=0.6)
for i, u in enumerate(unauth):
    ax.text(i, u/2, f'{u:.0f}%', ha='center', va='center', fontsize=6.5)
ax.set_xticks(x); ax.set_xticklabels(names, fontsize=6.5)
ax.set_ylabel('Share of message layouts (%)'); ax.set_ylim(0, 118)
ax.legend(frameon=False, fontsize=7, loc='upper center', ncol=2)
for s4 in ('top', 'right'): ax.spines[s4].set_visible(False)
plt.tight_layout(pad=0.3); plt.savefig(out('fig_pervehicle.pdf')); plt.close()

print("wrote fig_budget.pdf fig_critmac.pdf fig_latency.pdf fig_pervehicle.pdf")
print("per-vehicle unauthenticated %:", {short.get(v,v): round(100*sum(1 for r in rs if int(r['secoc_mac'])==0)/len(rs),1) for v,rs in per.items()})
