# ultra900-lucario — same public PPO policy, Lucario deck

Submitted 2026-12-09 · ref **59602668** · slot 3 of 5

Same bundle as [`ultra900_optimized_2026-12-09`](../ultra900_optimized_2026-12-09/README.md)
(model, `ptcg/`, `data/`, agent code unchanged). **The only change is `deck.csv`**: the shipped
Ogerpon list is replaced by the official Mega Lucario ex list.

## Why

The public model is deck-agnostic at inference; its shipped deck is a Teal Mask Ogerpon build. We
compared decks under the fixed local harness (see [`reports/measurement.md`](../../reports/measurement.md)
for why the harness had to be fixed first).

| model deck | vs Iono | vs Lucario | vs Abomasnow |
|---|---:|---:|---:|
| shipped Ogerpon | 0.420 *(100 games)* | 0.900 *(40)* | 0.550 *(40)* |
| our Dragapult list | 0.400 *(40)* | 0.900 *(40)* | 0.325 *(40)* |
| **Lucario list** | **0.650 *(100 games)*** | 0.875 *(40)* | 0.550 *(40)* |

100-game paired confirmation vs official Iono: **0.650 (65–35)** against **0.420 (42–58)** for the
shipped deck — a **+0.23** delta, roughly twice our 0.10 noise floor. It is also equal-or-better on
the other two opponents.

## What did NOT change

* Model weights, encoder, tracker, search settings (`cfg=None`), time budgeting, guards.
* The `IS_FIRST` override (forced "go first"): tested against "let the model decide" (0.367) and
  "force go second" (0.350) — no signal.

## Build

```
python tools/package_ultra.py work_ultra_luc submission_ultra900_luc.tar.gz
```

Bundle: 23.8 MB, 29 files — `main.py`, `deck.csv`, `model.pt` (20.1 MB), `ptcg/`, `data/`, `cg/`,
`EN_Card_Data.csv`, notices. Same layout as the base bundle; only `deck.csv` differs.
