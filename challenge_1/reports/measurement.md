# Local measurement notes (why our numbers move around)

Three things have burned us while comparing agents locally. All three are now handled, but any
number produced before 2026-12-09 13:00 is suspect.

## 1. The episode-start reset never happened

The PPO bundle resets its per-episode state (overage-clock estimate, info tracker, rejection guard)
only when the runner asks for the deck (`select is None`). The local engine starts directly at the
first real select, so `tools/local_match.py` never sent that request. Inside one process the clock
estimate decayed monotonically; after enough games the agent crossed its `rot < 30` panic valve and
started answering randomly.

Symptom: an 80-game batch reported **0.025 vs Iono**. With the fix, the same setup reports **0.55**.

Fix: `local_match.py` now sends a synthetic deck request to both agents before every game.

## 2. Same configuration, different answers

With the reset fixed, the shipped ultra900 agent vs the official Iono agent measured:

| run | games | win rate |
|---|---:|---:|
| standalone | 40 | 0.55 |
| deck matrix, first cell | 40 | 0.275 |
| choice test, base arm | 60 | 0.35 |

The engine RNG is unseeded by design, and the agent is deterministic (`temp=0.0`), so each process
samples a different slice of games. 40–60 game comparisons of the *same* build can differ by 0.2.

Rule we now follow: **≥100 games per arm for a deck/choice decision**, and prefer paired runs in one
sweep over runs from different days.

## 3. Small-sample decks lied

The first deck matrix (10 games per cell) said the shipped Ogerpon deck and our Dragapult deck were
identical across four opponents (10-0, 5-5, 7-3, 2-8 — the same four results). At 40 games the two
decks diverge, and at 100 games the difference either survives or it does not.

## What this means for submissions

The ladder is the only judge that matters, and it is also noisy: the same submission printed 1064.1,
1152.6, 923.7 and 853.9 within one afternoon. We now treat any local delta below ~0.10 as "no
signal", and we only spend a slot on a variant that wins a ≥100-game paired comparison by more than
that.
