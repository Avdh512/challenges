# ultra900-alakazam — same policy, Alakazam deck (Psychic counter to Fighting)

Submitted 2026-12-09 · ref **59604676** · slot 5 of 5

Same bundle as [`ultra900_optimized_2026-12-09`](../ultra900_optimized_2026-12-09/README.md)
(weights, `ptcg/`, `data/`, agent code). **Only `deck.csv` differs**: a real ladder
Alakazam / Dusknoir list from our replay archive (`opp_decks/01_Abra.csv`).

## Why this deck

The field's most common strong deck is **Mega Lucario ex (Fighting)**. Psychic attackers hit Fighting
for weakness, and Alakazam's damage-counter engine avoids the straight race that a mirror Lucario
deck gets dragged into.

It is the highest-**information** probe left: tested only after the slot was spent, against the three
official benchmarks (40 games each):

| opponent | result |
|---|---:|
| official **Mega Lucario** | **1.000 (40–0)** |
| official Abomasnow | 0.500 (20–20) |
| official Iono | 0.325 (13–27) |

A perfect Psychic counter to Fighting, and a better water matchup than the Dragapult list (0.450).
Its weakness is Iono-style boards, which is what the other four entries cover — the five submissions
are a spread across matchups, not five copies of one bet.

## Caveat, stated up front

The model's own policy already beats the official Lucario agent **~0.90 with every deck we tried**,
so "counters Fighting" may add nothing on the ladder. This slot is an experiment, not a prediction.

Nothing else changed: same `main.py` hash as the base bundle, same model SHA.
