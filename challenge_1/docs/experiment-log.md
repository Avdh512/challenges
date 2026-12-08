# Experiment log

All dates UTC. Scores are Kaggle ladder ratings; early readings are noisy, so "settled" is the value used for decisions.

## 2026-12-06 — first day

| # | Submission | Agent | Deck | Settled | Notes |
|---|---|---|---:|---:|---|
| 1 | 59422378 | v1 | Iono's Bellibolt | 276.5 | first heuristic agent |
| 2 | 59422990 | v2 | Mega Lucario ex | 244.9 | too aggressive |
| 3 | 59423191 | v3 | Mega Lucario ex | 290.1 | first-turn + draw tuning |
| 4 | 59423603 | v4 | Mega Lucario ex | **405.9** | best settled; top-pilot action mix |
| 5 | 59424005 | v4m | Mega Lucario ex | 396.8 | promote-ready variant |

- 5/5 submissions used.
- Local self-play: v4m > v4 >> v8 >> downloaded BC agent (Jun-Morita build, ~5%).
- v4 deck is exactly the rank-2 player's 60-card list.

## 2026-12-07 — replay-driven diagnosis

### Ladder replays analysed

Downloaded 45 replays of submission 59423603 (v4) with the Kaggle CLI.

- Result: 22W–23L (49%).
- Worst matchup: **Crustle + Mega Kangaskhan, 1–5**.
- Causes found: Crustle ex-immunity not modelled; Solrock's conditional attack overestimated;
  Boss evaluated with benched attackers; almost no retreats; unconditional Dudunsparce ability;
  Mega Brave overused when Aura Jab already KOs.

### Official sample agents discovered

Pulled the official Kaggle sample agents and the public "Phantom Dive" notebook:

- `kiyotah/a-sample-rule-based-agent-dragapult-ex-deck`
- `kiyotah/a-sample-rule-based-agent-mega-lucario-ex-deck`
- `kiyotah/a-sample-rule-based-agent-mega-abomasnow-ex-deck`
- `kiyotah/a-sample-rule-based-agent-iono-s-deck`
- `skarin/phantom-dive-or-go-home-a-dragapult-ex-deck` (public score 789.9)

### Local results (ctypes harness; regression signal only)

- Dragapult official vs v4: **134–66 (67%)**, 0 fails, ~0.28 ms/decision.
- Official Lucario vs v4: **82–38 (68%)**, but 17/120 deck-outs (~14%).
- Meta gauntlet (opponents piloted by v4 policy):

| Agent | Crustle | Abomasnow | Ogerpon | Alakazam | Lucario |
|---|---:|---:|---:|---:|---:|
| Dragapult official | 0.62 | 0.94 | 0.91 | 0.95 | 0.60 |
| v4 | 0.35 | 0.82 | 0.70 | 0.97 | 0.61 |

### Kaggle validation infrastructure (no submissions used)

- Private dataset: `demonislive/ptcg-agent-eval-set` (agent code + deck lists only).
- All-in-one validation kernel: `demonislive/ptcg-agent-eval`.
- Four per-agent notebooks (private):
  - `demonislive/ptcg-eval-dragapult`
  - `demonislive/ptcg-eval-lucario`
  - `demonislive/ptcg-eval-abomasnow`
  - `demonislive/ptcg-eval-iono`
- Combined notebook (private): `demonislive/ptcg-eval-all-four`
  (meta matrix + round-robin + composite ranking).

Each notebook evaluates its agent against v4 and the meta opponents
(Crustle, Abomasnow, Ogerpon, Alakazam, Lucario) using the official engine.

### Decision

Dragapult is the leading candidate. Do not submit until the user approves and the Kaggle
validation confirms the local result. Keep v4 as the settled anchor in the second slot.

### Correction (2026-12-07)

The five submissions included **four official sample agents** (Dragapult, Iono, Lucario, Abomasnow).
The **659.3** leaderboard score is the official Iono sample, **not our code**. The assistant
(DeepSeek V4.1 Flash in OpenCode) made the call to spend the daily submissions on the samples
without asking first. The samples are now kept under `benchmarks/official/` as the **target to beat**;
our own code is v4/v4m (~405).

## 2026-12-08 — five submissions of our own variants

| Ref | Agent | Change | Status |
|---|---|---|---|
| **59548759** | `testrun_1` | Official Dragapult + Batch 1+2 (Fez/Dreepy priority, Dragapult energy, deck guard, item lock) | **521.9** |
| **59555491** | `testrun_6` | Engineered v2 (9 fixes) | PENDING |
| **59555502** | `testrun_3` | Defensive consistency | PENDING |
| **59555510** | `testrun_5` | Prize race | PENDING |
| **59555523** | `testrun_7` | Balanced + 9 fixes (best validation: 0.542 vs official, Crustle +15%) | PENDING |

- **Five submissions used; 0 slots left today.**
- `testrun_1` is the best ladder score so far (**521.9**); `testrun_7` is the best validation candidate.
- Weight tuning (60 / 300 / 500 games) was noise-limited; no tuned winner. Structural fixes beat weight nudges.

## Template for future entries

| Date | Submission | Change | Local gate | Settled | Decision |
|---|---|---|---:|---:|---|
| | | | | | |
