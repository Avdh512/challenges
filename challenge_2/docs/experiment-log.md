# Experiment log — Challenge 2 / Generalist Gaming Agent

Dated record of every submission, the change it tested, and the settled score.
The daily budget is five. Scores are read after the gateway rerun, not from the
notebook's Save & Run All.

---

## 2026-12-09

### Submission 1 — `59585614` — sample baseline

- **Kernel:** `demonislive/gga-sample-baseline` v1
- **Agent:** organisers' `submission/agent.py`, verbatim
  (`agents/sample_baseline/agent.py`)
- **Policy:** press `Space` → `Enter` → click centre, then hold `ArrowRight`
  forever. Re-open on a dropped reload/relaunch (twice at most).
- **Why:** the user asked for one submission using the provided sample. It is
  the floor and the correctness proof for the packaging.
- **Notebook:** `notebooks/gga-sample-baseline/`
- **Status:** COMPLETE — **0.001**
- **Public score:** 0.001
- **Slots:** 1 of 5 used (2026-12-09)

### Submission 2 — `59585986` — v2 greedy

- **Kernel:** `demonislive/gga-v2-greedy` v1
- **Agent:** `agents/v2_greedy/agent.py` (derived from the sample)
- **Change:** ε-greedy bandit over seven macro actions (hold Right/Down/Left/Up,
  fire in mouse games, Space, centre click). Reward = mean absolute difference
  of a 32×24 grayscale thumbnail after the action. 20% exploration; the action
  with the best average delta is exploited. Frozen frames replay the opener.
- **Why:** the first algorithmic step above the sample. Frame change is the only
  immediate reward visible before the episode score.
- **Notebook:** `notebooks/gga-v2-greedy/`
- **Status:** COMPLETE — **0.018**
- **Public score:** 0.018
- **Slots:** 2 of 5 used (2026-12-09)

### Held — v1 generalist (not submitted)

- **Agent:** `agents/v1_generalist/agent.py`
- **Change:** control profile from the brief (mouse vs keyboard), direction
  rotation every 2.4 s, held fire + swept aim in mouse games, freeze recovery.
- **Why held:** v2 supersedes it and the budget is five. Keep it as a control
  when comparing greedy vs a fixed prior.
- **Local:** passes all seven `tools/smoke_test.py` scenarios.

### Submission 3 — v3 NitroGen-lite (vision → action)

- **Kernel:** `demonislive/gga-v3-nitrogen` v1 (COMPLETE)
- **Agent:** `agents/v3_nitrogen/agent.py`
- **Change:** raw pixels → 247-byte visual feature (20×12 thumbnail + quadrant
  means + motion scalars) → k-NN action head over stored transitions, with a UCB
  bonus. Mouse games hold LMB and sweep the aim. Black-box version of the
  [NitroGen](https://github.com/MineDojo/NitroGen) recipe on a CPU backbone.
- **Why:** test whether pixels-to-actions survives without pretraining weights.
- **Notebook:** `notebooks/gga-v3-nitrogen/`
- **Status:** COMPLETE — ref **59601858**, **0.014**
- **Public score:** 0.014
- **Slots:** 3 of 5 (2026-12-09, 12:46 UTC)

### Submission 4 — v4 Cradle-lite (descriptor + RL)

- **Kernel:** `demonislive/gga-v4-vlm-rl` v1 (COMPLETE)
- **Agent:** `agents/v4_vlm_rl/agent.py`
- **Change:** a 12-bit luma scene descriptor replaces the VLM caption; tabular
  Q-learning over descriptor states with optimistic init; stall detector does a
  deliberate `Space`/click intervention. [Cradle](https://github.com/BAAI-Agents/Cradle)
  loop + [DreamerV3](https://github.com/danijar/dreamerv3) RL, shrunk.
- **Notebook:** `notebooks/gga-v4-vlm-rl/`
- **Status:** COMPLETE — ref **59602680**, **0.019**
- **Public score:** 0.019
- **Slots:** 4 of 5 (2026-12-09, 13:04 UTC)

### Submission 5 — v5 Gamer-lite (memory + streaming RL)

- **Kernel:** `demonislive/gga-v5-gamer` v1 (COMPLETE)
- **Agent:** `agents/v5_gamer/agent.py`
- **Change:** short-term history + loop detection, bounded long-term Q/visit
  memory, reasoning planner, Watkins' Q(λ) with eligibility traces, one
  descriptor per step. [Gamer](https://github.com/RainBowLuoCS/Gamer) recipe on a
  tabular backbone.
- **Notebook:** `notebooks/gga-v5-gamer/`
- **Status:** COMPLETE — ref **59622142**, **0.023**
- **Public score:** 0.023
- **Slots:** 5 of 5 (2026-12-09, 22:28 UTC)

### Why the Kaggle page still shows two

Kaggle rejects a third submission while two are pending:

```
Submission not allowed: Your team already has 2 pending submissions;
please wait for one to finish scoring.
```

This is a **pending cap, not the daily limit** and not a kernel failure. All three
kernels finished their Save & Run All pass (`COMPLETE`) and wrote
`submission.parquet`. `.github/workflows/submit-queue.yml` runs
`challenge_2/tools/submit_queue.py --once` every 15 minutes **in the cloud**, so
the handoff continues with the laptop closed. It dedupes against the live
submissions list, submits v3 → v4 → v5 as slots free, and stops on a real
daily/limit error or when two are already pending.

---

## 2026-12-10 — all five settled

| Run | Ref | Policy | Score |
|---|---|---|---:|
| sample baseline | 59585614 | Space, Enter, click, hold Right | 0.001 |
| v3 NitroGen-lite | 59601858 | pixels → 247-byte feature → k-NN | 0.014 |
| v2 greedy | 59585986 | ε-greedy on frame delta | 0.018 |
| v4 Cradle-lite | 59602680 | 12-bit descriptor + Q-learning | 0.019 |
| v5 Gamer-lite | 59622142 | memory + reasoning + Q(λ) | 0.023 |

**Leaderboard:** rank **2,096 / 2,239** teams, best **0.023**. Leader 0.588,
median 0.314, 1,612 teams above 0.1. A public-only notebook reports 0.196.

**Reading.** The four non-sample agents sit inside a 0.009 band on a board that
spans 0.588 — that is one idea measured four times, not four ideas. Every variant
beats the sample (14–23×), which validates the packaging and the contract, and
none of them perceives the screen, which is the whole gap. Frame change is not a
reward and a 12-bit descriptor is not perception; both were tested and both
failed in the same direction. That is the useful result of day one.

**Per-game scores:** not exposed by the CLI or the leaderboard download, so the
table stops at the mean.

**Delivery note.** Kaggle caps a team at two pending submissions. A GitHub
Actions watcher (`submit-queue.yml`) fed v3 → v4 → v5 in as slots freed, and
because GitHub throttles cron in this repo (~every 10 h), the watcher holds a
runner for up to 6 h and polls every 3 min rather than relying on the schedule.
All three landed without manual intervention.

**Next.** Buy perception (a small detector or quantised VLM reporting player,
target and HUD), use the game's own state as reward, then re-run the three
recipes with a real visual encoder.

---

## 2026-12-10 — v6 Perceiver

- **Kernel:** `demonislive/gga-v6-perceiver` v1 (COMPLETE)
- **Agent:** `agents/v6_perceiver/agent.py`
- **Change:** the first screen-reading agent. 80×50 RGB, saturated/bright
  connected components, projection-SAD scroll with sign, aimed fire, blob-click
  menus, evidence-based direction changes.
- **Status:** COMPLETE — ref **59644296**, **0.003**
- **Reading:** the first perception pass **lost** 0.020 against v5. Sprites without
  a task model, and a click policy that fires in the wrong places, are worse than
  a safe prior. This retired "more CV" as the next lever and motivated using the
  organisers' own decision model instead.

---

## 2026-12-13 — v7 Drex (built, not submitted)

- **Kernel:** `demonislive/gga-v7-drex` v1 (pushed; no submission)
- **Agent:** `agents/v7_drex/agent.py`
- **Source:** the organisers' Drex Max starter, edited rather than copied:
  `martynaplomecka/gga-starter-drex-max-decision-model`. Weights are attached
  from the public `nace-ai/drex-max` model; changes are listed in
  `agents/v7_drex/NOTICE.md`.
- **Change:** the model's fixed 255-way option table is untouched. Inference is
  edited: 0.2 s pacing (was 1.25 s), turn-mode taps, deterministic start step,
  static-screen recovery, no-idle bias, click→held-fire in aim/fire briefs, and
  a legal v5-style fallback if the weights are missing.
- **Local:** `smoke_test` (seven contract scenarios), `drex_test` (255 options,
  turn tap, mouse fire, no-idle, quiet wait), `bench_latency` (0.58 ms mean on
  the fallback path).
- **Kernel:** v1 (no model attached) COMPLETE; the log printed
  `readout.safetensors: MISSING`, so that run exercised the fallback, not the
  model. The model-attached version (`nace-ai/drex-max/transformers/v1/1`,
  `machine_shape: NvidiaRtxPro6000`) is pushed and queued.
- **Status:** built; **not submitted** — a submission spends one daily slot and
  needs explicit approval. The score is unknown, and is written here as unknown,
  not as a guess.

---

## Notes

- The local smoke test stubs `gga.protocol` and checks tool names, JSON params,
  the one-duration rule for `sequence`, x/y pairing, and the 8-key cap. It is a
  correctness gate, not a score predictor: local runs use the original builds
  without the evaluation's fixes and seeds, and the dataset ships no score
  readers.
- The scored submission rows are written by the gateway during the rerun. The
  notebook's own run writes a placeholder `submission.parquet` only so the
  version can be submitted at all.
- **Live data.** `challenge_2/tools/update_status.py` reads the submissions CSV
  and the public leaderboard, then writes `docs/data/gga.json` and
  `docs/data/gga.js`. The `update-status` workflow runs it every 15 minutes,
  commits the data when a score changes, and redeploys `docs/` to Surge. The
  page polls `data/gga.json` once a minute, so a settled score appears without a
  manual edit. Pending stays `null`, never a guessed number.
- No further submissions without explicit approval.
