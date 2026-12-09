# ultra900-dragapult — same policy, Dragapult deck (Psychic spread)

Submitted 2026-12-09 · ref **59604670** · slot 4 of 5

Same bundle as [`ultra900_optimized_2026-12-09`](../ultra900_optimized_2026-12-09/README.md)
(weights, `ptcg/`, `data/`, agent code). **Only `deck.csv` differs**: a real ladder Dragapult list
pulled from our replay archive (`opp_decks/03_Dreepy.csv`).

## Why this deck

* **Psychic attacker** with Phantom Dive: damage counters go onto the bench, which is how Dragapult
  decks break single-tank boards instead of racing them.
* Second-best measured deck for this policy: **0.430 vs official Iono over 100 paired games**
  (Lucario control 0.610, everything else 0.34 or lower).
* It is one of the two most common archetypes on the ladder, so it is a fair probe of whether the
  model's advantage transfers to a Psychic build under real matchmaking.

## Evidence

| model deck | vs Iono (100) | vs Lucario (40) | vs Abomasnow (40) |
|---|---:|---:|---:|
| Dragapult | 0.430 | 0.900 | 0.325 |
| Lucario (control) | 0.610 | 0.875 | 0.550 |
| Ogerpon (shipped) | 0.420 | 0.900 | 0.550 |

Against the Fighting decks the model already wins ~0.9 with every list; the open question is the
water/wall side, where Dragapult is weaker locally. The ladder decides.

Nothing else changed: same `main.py` hash as the base bundle, same model SHA.
