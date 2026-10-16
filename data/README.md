# Data

Outputs behind the numbers in the paper. `scripts/paper_numbers.py` recomputes
every quoted value from these files and compares it with the paper.

| File | Produced by | Paper |
|---|---|---|
| `dbc_layouts.csv` | `scripts/dbc_analysis.py` | RQ1: Table IV, Figs. 2–4, Table VII |
| `adversarial_x86.csv` | `scripts/adversarial_eval.py --attempts 100000` on an x86-64 workstation | RQ2: Table V and the 1-byte bound test |
| `adversarial_pi.csv` | same, on a Raspberry Pi 3 Model B+ (Cortex-A53, 1.4 GHz) | RQ2 |
| `benign_results.csv` | `scripts/benign_eval.py` | RQ2: "Legitimate traffic" row of Table V |
| `latency_pi.csv` | `scripts/measure_latency.py --iters 200000` on the Raspberry Pi | RQ3: Fig. 5 |
| `hmac_pi.csv` | same run (HMAC-SHA-256 microbenchmark) | RQ3: Table VI |

Software for the measured runs: Python 3.10, cantools 42.0.3,
cryptography 49.0.0, python-can 4.6.1.

## Columns

`dbc_layouts.csv` (one row per message layout; a multiplexed message gives
one row per selector value, named `MESSAGE:m<value>`):

| Column | Meaning |
|---|---|
| `vehicle` | vehicle / DBC file |
| `can_id` | CAN identifier (hex), or `MESSAGE:m<value>` for a multiplexed layout |
| `name` | message name in the DBC file |
| `tier` | `CRITICAL`, `NORMAL` or `LOW`, from the keyword rule in `appendix/tier_keywords.md` |
| `sig` | payload bytes occupied by signals (`s`) |
| `counter` | SAPP counter bytes (`c`) |
| `mac` | SAPP tag bytes (`m`) |
| `mode` | `single` (one frame) or `multi` (two-frame fallback) |
| `pf_exp` | forgery probability is `2^-pf_exp` |
| `secoc_mac` | tag bytes under the **unfloored baseline**: signals and a 2-byte counter first, the tag gets what is left, no minimum, no extra frame (`max(0, 8 - s - 2)`). The column name is kept so that `figures/genfigs.py` reproduces the paper figures. |

`adversarial_*.csv`: `attack, target, tier, mode, mac_bytes, attempts,
accepted, reject_pct`. Inputs are random, so a re-run gives a different
`BoundTightness_1B` count (expected about 1953 ± 44 for 500,000 trials); every
other row is 0 accepted.

`benign_results.csv`: per CAN ID, the number of genuine messages sent and
accepted, and the number of key epochs the run crossed.
