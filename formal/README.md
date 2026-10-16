# Formal verification (ProVerif)

Symbolic (Dolev–Yao) models of the SAPP authentication protocol, checked with
ProVerif 2.05. The attacker controls the bus: it can read, drop, inject,
replay and modify any frame. These models complement Theorem 1 (concrete
forgery bound) and the attack experiments in `scripts/adversarial_eval.py`.

| File | Queries |
|---|---|
| `sapp_core.pv` | Q1 key secrecy; Q2 source authentication and integrity (non-injective agreement); Q3 replay resistance (injective agreement) |
| `sapp_keyisolation.pv` | Q1 `K_B` stays secret when the attacker holds `K_A`; Q2 frames accepted for B were sent by B's key holder, even when the attacker holds `K_A` |

## Results (Table II of the paper)

| Model | Property | Result |
|---|---|---|
| Core | `K_cid` never derivable by the attacker | proved |
| Core | Accepted ⇒ sent unmodified by the key holder | proved |
| Core | Injective agreement (replay) | not proved |
| Isolation | `K_B` secret while the attacker holds `K_A` | proved |
| Isolation | B's frames authentic while the attacker holds `K_A` | proved |

The full ProVerif output of each run is in `output/`.

Why Q3 is not proved: the receiver's "accept each counter value once" check
is modelled as a table lookup followed by an insert. In the model, two copies
of the receiver can both look up the same value before either inserts it, so
one transmission can be accepted twice. A real ECU processes its frames one
at a time. Replay resistance is therefore argued from the strictly increasing
counter (Theorem 2) and tested empirically (40,000 replays rejected).

## Modelling choices

* HMAC-SHA-256 is a perfect MAC: without the key the attacker cannot produce
  `hmac(k, m)` for any `m`. Tag truncation is not modelled; its effect is the
  forgery probability bounded by Theorem 1.
* The freshness counter is modelled as a fresh value per transmission, and the
  receiver accepts each value at most once.
* Key distribution and rotation are out of scope. Each per-CAN-ID key is shared
  only by the legitimate transmitter and the receivers of that CAN ID.

## Running the models

Install ProVerif 2.05 (for example with `opam install proverif`; see the
ProVerif home page for other options), then:

```bash
cd formal
proverif sapp_core.pv         | tee output/sapp_core.txt
proverif sapp_keyisolation.pv | tee output/sapp_keyisolation.txt
grep RESULT output/*.txt
```

Each query prints one `RESULT` line: `... is true.` means the property is
proved; `... is false.` means an attack was found (a trace is printed);
`... cannot be proved.` means neither.
