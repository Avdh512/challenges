<div align="center">

<h1>🎴 Challenge 1 — PTCG AI Battle</h1>

<p><em>Five agents. One live Elo ladder. Every replay kept.</em><br>
A rule-based agent for the Kaggle Pokémon TCG AI Battle Challenge. It reads the engine's legal
moves, scores a line, and plays. We started with a hand-written heuristic, then rebuilt around the
official sample agents.<br>
<strong>The ladder is the only judge.</strong></p>

<a href="https://avdh-challenges.surge.sh/ptcg.html">
  <img src="https://img.shields.io/badge/%E2%96%B6%20LIVE%20SHOWCASE-Surge-1e4b73?style=for-the-badge&logo=lightning&logoColor=white" height="40" alt="Live showcase">
</a>
<a href="https://github.com/Avdh512/challenges/tree/main/challenge_1">
  <img src="https://img.shields.io/badge/SOURCE-GitHub-141414?style=for-the-badge&logo=github&logoColor=white" height="40" alt="Source">
</a>
<a href="https://www.kaggle.com/competitions/the-pokemon-company-ptcg-ai-battle-challenge-playground">
  <img src="https://img.shields.io/badge/KAGGLE-Competition-20beff?style=for-the-badge&logo=kaggle&logoColor=white" height="40" alt="Kaggle">
</a>

<br>

<img src="https://readme-typing-svg.demolab.com?font=Archivo&weight=800&size=19&pause=1100&color=C8371C&center=true&vCenter=true&width=640&lines=five+agents+in+flight;ratings+are+not+results;crustle+blocks+ex+damage;diagnose+%C2%B7+validate+%C2%B7+ship" alt="typing animation">

<br>

<img src="../docs/assets/demo-ptcg.jpeg" width="760" alt="PTCG AI Battle showcase">

<br><br>

<a href="https://avdh-challenges.surge.sh/ptcg.html"><b>Live</b></a> &nbsp;·&nbsp;
<a href="PLAN.md"><b>Plan</b></a> &nbsp;·&nbsp;
<a href="docs/experiment-log.md"><b>Experiment log</b></a> &nbsp;·&nbsp;
<a href="https://github.com/Avdh512/challenges/tree/main/challenge_1"><b>Source</b></a>

<br><br>

![License](https://img.shields.io/badge/license-MIT-1e4b73?style=for-the-badge)
![Agents](https://img.shields.io/badge/agents-5-c8371c?style=for-the-badge)
![Validation](https://img.shields.io/badge/validation_games-1600-141414?style=for-the-badge)
![Crashes](https://img.shields.io/badge/crashes-0-1e4b73?style=for-the-badge)
![Best live](https://img.shields.io/badge/best_live-701.0-c8371c?style=for-the-badge)

</div>

---

<div align="center">

> **"The score is the only judge. The replay is the only evidence."**

</div>

---

## 🕹️ The game

A submission is a `.tar.gz` with `main.py`, `deck.csv` (60 card IDs) and `cg/`. Each decision, the
engine hands the agent a list of legal options; the agent returns option indices. Rating is a live
Elo-style ladder. Two active submissions; 5 submissions per day.

- **Engine:** official `cabt` / `cg` package from the competition
- **Deck:** 60 cards, fixed per submission
- **Time:** 600 s total per game, CPU-only
- **Judge:** settled ladder rating, not local self-play

## ⚠️ Correction (2026-12-07)

The **659.3** leaderboard score came from the **official Iono sample**, not our code.
The assistant (DeepSeek V4.1 Flash in OpenCode) spent four of the five daily submissions on
official sample agents without asking first. That was a mistake. The samples are now kept as the
**target to beat**; our own policy is v4/v4m (~405).

**Goal:** beat 659.3 with our own code, not by resubmitting the samples.

## 🎯 Target to beat — official samples

These are public starter agents from Kaggle (Apache-2.0, by `kiyotah` / The Pokémon Company).
They are **not our code**. We keep them as benchmarks.

| Agent | Deck | Ref | Notes |
|---|---|---|---|
| [Dragapult](benchmarks/official/dp/main.py) | Dragapult ex | 59497201 | best composite **0.735**; handles Crustle immunity |
| [Iono](benchmarks/official/iono/main.py) | Iono's Bellibolt | 59497196 | best meta-field win rate **0.880**; current 659.3 |
| [Lucario](benchmarks/official/luc/main.py) | Mega Lucario ex | 59497187 | best head-to-head; ~14% deck-outs locally |
| [Abomasnow](benchmarks/official/abo/main.py) | Mega Abomasnow ex | 59497173 | solid water engine |

## 🧑‍🚀 Our agents

| Agent | Deck | Ref | Notes |
|---|---|---|---|
| [v5](agents/v5_search_2026-12-09_1735/main.py) | Dragapult ex | 59600446 | **crash fix**; 22–18 vs testrun_3, 0 aborts; lookahead staged off |
| [testrun_7](agents/testrun_7_2026-12-08_1349/main.py) | Dragapult ex | 59555523 | balanced + 9 fixes; **0.542 vs official**, Crustle +15% |
| [testrun_9](agents/testrun_9_2026-12-08_1641/main.py) | Dragapult ex | — | defensive + 9 fixes; **meta +2.0%**, Crustle +5% |
| [team_1 (Dragapult v1)](agents/dp_v1/main.py) | Dragapult ex | — | **unsubmitted** variant: Batch 1+2; [diff](reports/dp_v1.diff) |
| [v4m](agents/v4m/main.py) | Mega Lucario ex | 59497179 | previous-day anchor variant |
| [v4](agents/v4/main.py) | Mega Lucario ex | 59423603 | best settled **405.1** |

## 🧪 Our next variant (unsubmitted)

[`agents/dp_v1/`](agents/dp_v1) is the official Dragapult sample with **Batch 1 + Batch 2** applied:
Fez/Dreepy priority, energy on Dragapult, deck-out guard, and Budew item-lock handling. It compiles
clean and is **not submitted**. See the [change log](reports/dp_v1.md) and the
[exact diff](reports/dp_v1.diff). Next step: Kaggle validation.

## 🌅 2026-12-09 — the crash we were shipping, and two submissions

**Overnight settle:** best of ours **513.2** (testrun_1, inactive), `testrun_3` **494.3**, rank ~**684 / 1001**,
field median **688**. The 629–660 readings were noise; the ladder re-rated everything down.

**The real bug.** At `ATTACH_FROM` the engine leaves `SelectData.contextCard = None` (it is only filled for
`ACTIVATE`). The old code scored the attach with card id `0` → `card_table[0]` → **KeyError** → the whole
decision was lost. Every manual energy attach could kill a turn, in `testrun_3`, `testrun_7` and `testrun_9`.

**Fix + A/B.** `v5` tracks the attached card from the `ATTACH` option that produced the prompt, guards every
card lookup, validates the returned action, and never raises. Local A/B vs testrun_3, seat-swapped:

| build | result | aborts | ms / decision |
|---|---:|---:|---:|
| v5 + lookahead | 3–17 | 0 | 18.6 |
| **v5 (shipped)** | **22–18** | **0** | **0.28** |

**Engine search, honestly.** The SDK ships `search_begin / search_step` — a perfect-information fork of the
live game. v5 can determinize hidden cards (archetype guess from the field), fork every candidate action and
roll each one to the end with its own policy. First A/B: **3–17**. The overrides are wrong, so the layer ships
**disabled** behind `PTCG_SEARCH=1`, not deleted.

**Second submission.** `ultra900` is the **optimized public notebook**, not our policy: a public PPO
token-transformer baseline (Dipam Chakraborty / Cristobal Tudela / Akmal Xodarev), `newcard_extended`,
21.9 MB bundle, preflight 2–0 in both seats, 0 fallback errors. Its author sits at **1015** (rank 119/1001).
We keep it as a labelled reference point: it shows the gap is the **policy class**, not the weights.

| Entry | What it is | Ref | Rating |
|---|---|---|---|
| `v5` | our rule core, crash-free | **59600446** | **537.2** peak · 505.7 now (our best rule agent) |
| `ultra900` | public PPO baseline, shipped Ogerpon deck | **59600458** | **774.5** (peaked 1152.6, rank 42) |
| `ultra900-lucario` | same policy, Lucario deck | **59602668** | **751.4** now — 833.6 at one point, not settled above Ogerpon |
| `ultra900 v2` | Lucario + UTF-8/panic fixes, **built not submitted** | — | same player as 59602668 |

**Provenance of `ultra900`** (nobody should have to guess): PPO checkpoint by **Dipam Chakraborty**
(MIT) → Playground port by **Cristobal Tudela** (MIT) → BO3 fix + R2 new-card embeddings by
**Akmal Xodarev** → public notebook by **matterhorn3838** (1015, rank 119) → **optimized notebook made
with Claude** (harness-only: parallel arena, lazy fallback reads, memoryview patching, vectorized
CIs, bounded discovery, fast packaging) → **we built and submitted it**. The policy is not ours and
is never presented as ours.

**Also tested and rejected today:** the engine's own search agent inside that bundle (29–31 vs the
shipped policy over 60 games, 4× slower), and the "search_tuned" value rerank (temperature scaling
leaves the argmax unchanged). Found and fixed a local-harness bug that had been forcing the PPO agent
into panic mode after ~10 games, which invalidated the first deck matrix (0.025 vs Iono was really
~0.55).

**3 slots left.** Next: pick a deck variant from the fixed-harness benchmark, or hold.

## 🌅 2026-12-08 — five submitted

**Submitted 5 today:** testrun_1, testrun_6, testrun_3, testrun_5, testrun_7. **0 slots left.**
Best ladder: **testrun_3 = 619.7**. Built **testrun_9** (defensive + 9 fixes) for tomorrow:
**meta +2.0%**, Crustle +5%.

Five submission slots, six candidates. **Projected score: 500–640 · projected rank: 460–620**  
*Estimate from validation. The ladder is the judge.*

| Run | Profile | vs official | vs v4 | Meta Δ | Kaggle |
|---|---|---:|---:|---:|---|
| `testrun_1_2026-12-07_1636` | Balanced | 0.525 | **0.750** | -0.010 | [notebook](https://www.kaggle.com/code/demonislive/testrun-1-2026-12-07-1636) |
| `testrun_2_2026-12-07_1636` | Aggressive tempo | 0.392 | 0.625 | **+0.017** | [notebook](https://www.kaggle.com/code/demonislive/testrun-2-2026-12-07-1636) |
| `testrun_3_2026-12-07_1636` | Defensive consistency | 0.517 | 0.575 | -0.003 | [notebook](https://www.kaggle.com/code/demonislive/testrun-3-2026-12-07-1636) |
| `testrun_4_2026-12-07_1636` | Wall-breaker | 0.450 | 0.550 | -0.050 | [notebook](https://www.kaggle.com/code/demonislive/testrun-4-2026-12-07-1636) |
| `testrun_5_2026-12-07_1636` | Prize race | 0.508 | 0.775 | -0.033 | [notebook](https://www.kaggle.com/code/demonislive/testrun-5-2026-12-07-1636) |
| `testrun_6_2026-12-07_1650` | Engineered v2 (9 fixes) | 0.450 | 0.625 | **+0.010** | [notebook](https://www.kaggle.com/code/demonislive/testrun-6-2026-12-07-1650) |
| `testrun_7_2026-12-08_1349` | Balanced + 9 fixes | **0.542** | 0.688 | **+0.003** | [notebook](https://www.kaggle.com/code/demonislive/testrun-7-2026-12-08-1349) |
| `testrun_9_2026-12-08_1641` | Defensive + 9 fixes | 0.450 | 0.675 | **+0.020** | [notebook](https://www.kaggle.com/code/demonislive/testrun-9-2026-12-08-1641) |

**2026-12-08:** submitted `testrun_1` (ref **59548759**, **489.2** early).  
**`testrun_7` is the best our-code candidate:** 0.542 vs official, 0.688 vs v4, meta +0.003, Crustle +15%.
Use a second slot on `testrun_7`; `testrun_5` and `testrun_3` remain backups. Skip `testrun_4`.

## ⚖️ Weight search (in progress)

A parameterized copy of testrun_6 (`agents/tuned_base`) exposes 10 weights. The first run used
coordinate descent: 60 games per candidate, 2 sweeps (~4,500 games). The 60-game winner scored
**0.813**, but on a 200-game validation it was **0.633 vs baseline 0.714** — overfit. The
`dragapult_attach_bonus=40000` is the likely regression.

**Focused 300-game:** `attach_only` 0.709 vs baseline 0.629.  
**500-game confirmation:** baseline **0.696** vs `attach_only` **0.685** — tied. The attach bonus
trades the mirror (−9.6%) for the meta (+6.4%), not a clear win.

**Decision:** no `testrun_7` from weight tuning. Keep the structural variants. Weight tuning at
60–300 games is noise-limited; reliable tuning needs 1,000+ games per candidate with paired seeds.

- Search notebook: <https://www.kaggle.com/code/demonislive/ptcg-weight-search>
- Focused validation: <https://www.kaggle.com/code/demonislive/ptcg-focused-validation>
- 500-game confirmation: <https://www.kaggle.com/code/demonislive/ptcg-confirm-attach-bonus>

## 📊 Validation

Kaggle engine, meta opponents piloted by our v4 policy. These are **win rates**, not ladder Elo.

| Agent | Crustle | Abomasnow | Ogerpon | Alakazam | Lucario | vs v4 | Composite |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Dragapult** | 0.62 | 0.93 | 0.85 | 1.00 | 0.83 | 0.66 | **0.735** |
| **Iono** | 0.88 | 0.97 | 0.90 | 1.00 | 0.65 | 0.76 | 0.710 |
| **Lucario (official)** | 0.67 | 0.92 | 0.92 | 0.68 | 0.60 | 0.72 | 0.696 |
| **Abomasnow** | 0.63 | 0.88 | 0.87 | 0.95 | 0.77 | 0.60 | 0.658 |

Composite = 50% meta field + 30% head-to-head + 20% vs v4.

## 🔎 What we found

- 🧱 **Crustle's "Mysterious Rock Inn"** prevents all damage from Pokémon `{ex}`. Mega Lucario is
  `megaEx`, so our old agent dealt literally **0** to it and lost the matchup **1–5**.
- 🌑 **Solrock's Cosmic Beam** does nothing without Lunatone on the bench; our damage model counted 70.
- 🎯 **Boss's Orders** was evaluated using benched attackers, but only the Active Pokémon can attack.
- 🏃 **Retreat** was almost never used; top pilots retreat regularly.
- 🌀 **Dudunsparce's Run Away Draw** shuffles itself into the deck; using it as the only Active is fatal.
- 🐉 The **official Dragapult sample** handles immunity IDs, bench damage counters, prize counts and
  item locks explicitly. It is the target to beat, not our code.

## 🧪 Reproduce

1. Join the competition and download the engine + sample submission from Kaggle.
2. Put the `cg/` package on `PYTHONPATH` (or next to the agents).
3. Run local matches:

```bash
python tools/local_match.py --agent benchmarks/official/dp --opponent agents/v4 --games 200
```

4. Replay analysis:

```bash
kaggle competitions episodes <submission_id> --format csv
kaggle competitions replay <episode_id> -p replays
python tools/analyze_ladder.py replays
```

5. Package a submission:

```bash
python tools/package.py benchmarks/official/dp submission_dp.tar.gz
kaggle competitions submit \
  -c the-pokemon-company-ptcg-ai-battle-challenge-playground \
  -f submission_dp.tar.gz -m "Official Dragapult sample"
```

## 📄 License & attribution

Official sample agents are Apache-2.0, authored by `kiyotah` / The Pokémon Company, with a local
deck-path patch for out-of-sandbox runs. `v4` / `v4m` are our own heuristics. The engine and card
data are competition-use-only and are not included.
