# SAPP: Signal-Aware Payload Partitioning for classical CAN

Artifact for the paper *"A Provable Classical CAN Authentication Scheme Using
Signal-Aware Payload Partitioning"* (under double-blind review).

SAPP adds a truncated HMAC-SHA-256 tag and a freshness counter to classical
CAN frames. The tag length of each message is derived from its DBC signal
layout and its criticality tier. Every tier has a minimum tag length (the
*floor*); a message whose signals leave no room for the floor is sent as two
frames instead of with a shorter tag. This gives a forgery bound per tier,
whatever the signal width.

## Contents

```
sapp/        SAPP shim: crypto, layout (Algorithm 1), framing, keys, catalogue, transmitter/receiver
scripts/     experiments, SocketCAN demo, paper-number check
tests/       correctness and security tests
formal/      ProVerif models and their output (Table II)
data/        results reported in the paper (see data/README.md)
dbc/opendbc/ the five production DBC files used in RQ1 (OpenDBC, MIT licence)
appendix/    tier keyword list and the resulting Critical/Normal messages
figures/     figure script and the four data figures of the paper
```

## Where each result comes from

| Paper | Code | Output |
|---|---|---|
| Algorithm 1, Table I (floors) | `sapp/layout.py` | — |
| Eq. (2) key derivation, Eq. (3) tag input | `sapp/crypto.py` | — |
| Theorem 2, key rotation (`T_key` = 20 s) | `sapp/keys.py`, `check_rotation()` in `sapp/catalogue.py` | — |
| Table II (ProVerif) | `formal/*.pv` | `formal/output/` |
| Table III (testbed catalogue) | `sapp/catalogue.py` | — |
| RQ1: Table IV, Figs. 2–4, Table VII | `scripts/dbc_analysis.py`, `figures/genfigs.py` | `data/dbc_layouts.csv` |
| RQ1: tier keywords | `tier_of()` in `scripts/dbc_analysis.py` | `appendix/tier_keywords.md` |
| RQ1: analytic check of signal bytes (211 messages) | `scripts/crosscheck_occupancy.py` | printed |
| RQ2: Table V, attack rows and 1-byte bound test | `scripts/adversarial_eval.py` | `data/adversarial_x86.csv`, `data/adversarial_pi.csv` |
| RQ2: Table V, legitimate traffic (140,000 messages) | `scripts/benign_eval.py` | `data/benign_results.csv` |
| RQ3: Fig. 5, Table VI | `scripts/measure_latency.py` | `data/latency_pi.csv`, `data/hmac_pi.csv` |
| RQ4: bus load, Table VII percentages | `scripts/paper_numbers.py` | printed |

`scripts/paper_numbers.py` recomputes every number quoted in the evaluation
from `data/` and prints it next to the value in the paper.

## Setup

Python 3.10 or newer (tested with 3.10 and 3.13).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. python tests/test_sapp.py        # expect: All 11 tests passed.
```

## Reproducing the results

All commands run from the repository root.

```bash
# RQ1: layouts on five production DBC files (about 10 s)
PYTHONPATH=. python scripts/dbc_analysis.py --csv dbc_layouts.csv
cmp dbc_layouts.csv data/dbc_layouts.csv && echo identical
PYTHONPATH=. python scripts/crosscheck_occupancy.py

# RQ2: attacks (a few minutes) and genuine traffic (seconds)
PYTHONPATH=. python scripts/adversarial_eval.py --attempts 100000 --csv adversarial_results.csv
PYTHONPATH=. python scripts/benign_eval.py

# RQ3: shim latency and HMAC microbenchmark (run on the target CPU)
PYTHONPATH=. python scripts/measure_latency.py --iters 200000

# All quoted numbers, from data/
PYTHONPATH=. python scripts/paper_numbers.py

# Figures 2-5 (needs figures/requirements.txt)
python figures/genfigs.py
```

The attack inputs are random. Every attack row gives 0 accepted on every run;
the 1-byte bound-test count changes from run to run (expected about
1953 ± 44 of 500,000). Latency depends on the CPU; `data/latency_pi.csv` was
measured on a Raspberry Pi 3 Model B+ (Cortex-A53, 1.4 GHz).

## Live demo on a virtual CAN bus (Linux)

```bash
bash scripts/setup_vcan.sh                                        # needs sudo
PYTHONPATH=. python scripts/run_rx_socketcan.py --csv rx_log.csv  # terminal 1, Ctrl-C to stop
PYTHONPATH=. python scripts/run_tx_socketcan.py --seconds 30      # terminal 2
```

The receiver should report every genuine message as accepted. To inject
attacks while the periodic traffic runs:

```bash
PYTHONPATH=. python scripts/run_tx_socketcan.py --attack forgery      --target 0x100
PYTHONPATH=. python scripts/run_tx_socketcan.py --attack replay       --target 0x100
PYTHONPATH=. python scripts/run_tx_socketcan.py --attack modification --target 0x120   # two-frame message
```

Each attack run sends 2,000 attack messages (a replay run takes about two
minutes). The attack frames appear as `mac_mismatch`, `counter_stale` or
`orphan_frame`; the genuine traffic is still accepted. Each transmitter run
first waits for the next key epoch (up to 20 s), because its counters restart at 1.
Both processes derive the key epoch from the system clock, so use the same
`--rotation` value (default 20 s) for both. Without SocketCAN, any python-can
interface that connects two processes can be used, for example
`--interface udp_multicast --channel 239.74.163.2` (needs `pip install msgpack`).

## Notes and limitations

* `TESTBED_MASTER_KEY` in `sapp/catalogue.py` is a fixed key so that the
  testbed processes agree. A vehicle would provision keys per ECU over a
  secure channel.
* Key epochs come from the clock (`floor(time / T_key)`), so ECUs need
  synchronised clocks. A frame sent just before an epoch boundary and checked
  just after it can be rejected.
* The MAC input encodes the CAN ID in 2 bytes (11-bit identifiers). Twelve of
  the 280 RQ1 layouts (Volkswagen network-management messages) use 29-bit
  identifiers; the layout analysis covers them, and the MAC input would need a
  4-byte ID field for them.
* Tiers in RQ1 come from keywords in message names
  (`appendix/tier_keywords.md`); an OEM would assign them from its hazard
  analysis.
* Bus load is a nominal estimate (111 bits per frame at 500 kbit/s) without
  bit stuffing. Timings are for a Python implementation and are upper bounds.
* A one-frame message is packed as counter, signal bytes, tag (Fig. 1c); a
  two-frame message carries the same block behind a 1-byte frame flag.
  Signals are never compressed.

## Licence

MIT (`LICENSE`). The DBC files in `dbc/opendbc/` are from OpenDBC and keep
their own MIT licence (`dbc/opendbc/LICENSE`).
