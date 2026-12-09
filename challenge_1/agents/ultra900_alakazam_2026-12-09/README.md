# ultra900-alakazam — same policy, Alakazam deck (Psychic counter to Fighting)

Submitted 2026-12-09 · ref **59604676** · slot 5 of 5

Same bundle as [`ultra900_optimized_2026-12-09`](../ultra900_optimized_2026-12-09/README.md)
(weights, `ptcg/`, `data/`, agent code). **Only `deck.csv` differs**: a real ladder
Alakazam / Dusknoir list from our replay archive (`opp_decks/01_Abra.csv`).

## Why this deck

The field's most common strong deck is **Mega Lucario ex (Fighting)**. Psychic attackers hit Fighting
for weakness, and Alakazam's damage-counter engine avoids the straight race that a mirror Lucario
deck gets dragged into.

It is the highest-**information** probe left: untested locally with this policy, so whatever it
scores tells us something we do not already know — either the field is Fighting-heavy and a Psychic
counter pays, or the model simply cannot pilot this combo deck (the Crustle 0.07 and Abomasnow 0.16
results show it does have decks it cannot sequence).

## Caveat, stated up front

The model's own policy already beats the official Lucario agent **~0.90 with every deck we tried**,
so "counters Fighting" may add nothing on the ladder. This slot is an experiment, not a prediction.

Nothing else changed: same `main.py` hash as the base bundle, same model SHA.
