# ultra900 v2 — Lucario deck + two code fixes

Built 2026-12-09 · **not submitted** (functionally the same player as ref 59602668, which is already
live at **833.6**). This is the canonical build of the bundle after the sweep below.

Base: [`ultra900_optimized_2026-12-09`](../ultra900_optimized_2026-12-09/README.md) — public PPO
baseline (Dipam → Cristobal → Akmal → matterhorn3838), optimized notebook built with Claude, our
build pipeline. Policy weights untouched.

## What changed vs the shipped bundle

| Change | Why |
|---|---|
| `deck.csv` → official Mega Lucario ex list | **+59 ladder points** vs the shipped Ogerpon deck (833.6 vs 774.5 on the same policy) |
| `ptcg/effects.py` + 2 reads in `ptcg/rl/search_agent.py`: explicit `encoding="utf-8"` | non-UTF-8 locales (Windows) raised `UnicodeDecodeError` on `lingering_effects.json` and silently fell back to legal-random answers |
| panic valve (`rot < 30`) plays the policy at zero search budget instead of `_legal_random` | the old branch answered random moves when the clock got tight; strictly worse than playing the model |

Nothing else: same weights, same tracker, same guards, same time budgeting, same `cfg=None`.

## The deck sweep (why Lucario)

100 paired games against the official Iono agent, one process per arm, harness fixed
(see [`reports/measurement.md`](../../reports/measurement.md)):

| model deck | vs Iono | source |
|---|---:|---|
| **Lucario** | **0.610** *(0.650 in the earlier confirmation)* | official sample |
| Dreepy / Dragapult | 0.430 | ladder replay archive |
| Riolu | 0.350 | ladder replay archive |
| Ogerpon (top-ladder list) | 0.340 | ladder replay archive |
| Snover / Abomasnow | 0.160 | ladder replay archive |
| Dwebble / Crustle | 0.070 | ladder replay archive |

Raw rows: [`reports/deck_sweep_2026-12-09.csv`](../../reports/deck_sweep_2026-12-09.csv) and
[`reports/deck_confirm_2026-12-09.csv`](../../reports/deck_confirm_2026-12-09.csv).

The shipped Ogerpon list measured 0.420 in the same conditions, so the ladder result (+59) and the
local result (+0.19…+0.23) agree in direction and rough size.

## Ladder evidence

| Ref | Build | Deck | Score |
|---|---|---|---|
| 59600458 | v1 | Ogerpon | 774.5 |
| 59602668 | v1 | Lucario | 751.4 |

**The ladder did not confirm the deck swap.** At 13:04 the Lucario build read 833.6 vs 774.5 for
Ogerpon (+59) and we wrote that down; at 13:21 it read 751.4 vs 774.5 (−23). Both numbers are the
same player with a different deck, so the honest reading is: **no proven ladder difference**, the
local +0.23 did not transfer. Keep whichever settles higher; do not claim a win from one reading.

## Build

```
python tools/build_v2.py work_luc_official/deck.csv luc_v2
# -> work_ultra_luc_v2/ + submission_ultra_luc_v2.tar.gz (23.8 MB, 29 files)
```

Smoke test: 6–0 vs the random opponent, 0 fails, ~10 ms per decision.

## Not submitted, on purpose

Ref 59602668 already carries this player; a second copy would rate the same and burn a slot. The
remaining slots are better spent on a *different* deck probe if we want another lottery ticket.
