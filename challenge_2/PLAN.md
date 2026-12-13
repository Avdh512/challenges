# Generalist Gaming Agent — Plan, Constraints & Roadmap

Last updated: 2026-12-13
Owner: `demonislive` (Kaggle) / `Avdh512` (GitHub)
Entry: Challenge 2 — Kaggle *Generalist Gaming Agent* (GARC)

---

## 1. Objective

Build **one** agent that plays unfamiliar browser games from pixels and a written
brief, and submit it to the Kaggle **Generalist Gaming Agent** research
competition.

- **Input:** a JPEG frame, the last frames, the episode clock, the game brief and
  controls text, the universal tool list.
- **Output:** one `Action` per call (a click, a move, a key, or a timed
  `sequence` program).
- **No internet** during scoring, no game API, no training trajectories.
- **Submission:** kernel-only (`onlyAllowKernelSubmissions: true`). A submission
  is a Kaggle notebook version that runs `GGAInferenceServer().run()`.
- **Output file:** `submission.parquet` with `game_id`, `score`.

## 2. Constraints

| Constraint | Value | Consequence |
|---|---|---|
| Daily submissions | 5 | One approved submission at a time |
| Pending submissions | 2 | Do not queue a third without need |
| Scored submissions | 2 | Only two count on the private leaderboard |
| Runtime | 540 min CPU / 540 min GPU | The gateway rerun is the long pole |
| Action grid | 200 ms (4 frames at 20 fps) | Reply fast; make the reply a program |
| Decision deadline | 90 s | Never block `step()` on a network call |
| Held keys | at most 8 | Keep macro programs small |
| Internet | disabled | No hosted model calls; local model only |

## 3. Scoring

Per game:

```
maximize:  clamp((raw - floor) / (reference - floor), 0, 1)
minimize:  clamp(reference / raw, 0, 1)
```

`floor` is the greater of the organiser floor and the idle agent's best raw
score, so doing nothing is zero. The leaderboard is the **unweighted mean** over
games; an unrun game is zero.

Public sample games and references:

| Game | Genre | Metric | Reference |
|---|---|---|---:|
| `asteroid_capitalist` | Action | dollars | 5,760 |
| `blarglike` | Adventure | score | 902 |
| `cavebots` | Strategy | survival seconds | 600 |
| `off_line` | Racing | score | 781 |

**Public-only tuning is the trap.** A public notebook that played only the
sample games reported **0.196**; transfer-oriented agents reported
**0.35–0.47**. Treat the public split as a regression test, not the objective.

## 4. Agents

| Agent | File | Change | Status |
|---|---|---|---|
| `sample_baseline` | `agents/sample_baseline/agent.py` | Organisers' sample, verbatim | **submitted** 59585614 |
| `v1_generalist` | `agents/v1_generalist/agent.py` | Control profile, direction rotation, fire+aim, freeze recovery | held |
| `v2_greedy` | `agents/v2_greedy/agent.py` | ε-greedy bandit over macros, reward = frame delta | **submitted** 59585986 |
| `v3_nitrogen` | `agents/v3_nitrogen/agent.py` | Pixels → 247-byte feature → k-NN actions (NitroGen-lite) | **scored 0.014** (59601858) |
| `v4_vlm_rl` | `agents/v4_vlm_rl/agent.py` | 12-bit scene descriptor + tabular Q-learning (Cradle-lite) | **scored 0.019** (59602680) |
| `v5_gamer` | `agents/v5_gamer/agent.py` | Memory + reasoning + streaming Q(λ) (Gamer-lite) | **scored 0.023** (59622142) |
| `v6_perceiver` | `agents/v6_perceiver/agent.py` | Classical-CV sprites, aimed fire, scroll-verified steering | **scored 0.003** (59644296) |
| `v7_drex` | `agents/v7_drex/agent.py` | Organisers' 255-way Drex Max model + edited inference | built; not submitted |

Best public **0.023**, rank **2,332 / 2,481**. v2–v5 occupy a 0.009 band on a
board spanning 0.588: the scheduler is not the bottleneck. v6, the first
perception pass, regressed to **0.003**; naive blob heuristics cost more than
they added. v7 changes the substrate instead of the scheduler: the organisers'
decision model, with turn mode, a start step, 0.2 s pacing and mouse-fire
mapping. It is the first rung that uses public model weights.

The design order is deliberate: correctness first, then a control prior, then a
cheap reward signal, then three published recipes shrunk to fit the grid. A model
comes only after we know where the prior is blind.

## 5. Phases

1. **Read the harness.** Contract, timing grid, tool schemas, `gga/scoring.py`,
   `games.json`. Done.
2. **Keep the sample.** Package it exactly and submit once. It is the floor and
   the correctness proof. Done (59585614).
3. **Add a prior.** v1: control inference, rotation, fire, freeze recovery.
   Unit-tested; held.
4. **Make it greedy.** v2: frame delta as immediate reward, ε-greedy over a
   seven-macro library. Submitted (59585986).
5. **Try three published recipes, shrunk.** v3 NitroGen-lite (pixels → actions)
   0.014, v4 Cradle-lite (descriptor + RL) 0.019, v5 Gamer-lite (memory +
   streaming Q(λ)) 0.023. All scored.
6. **Buy perception.** The five runs span 0.001–0.023 against a 0.314 median.
   The scheduler is not the bottleneck; the blind agent is. v6 bought classical
   CV and lost ground (0.003): blobs without a task model are not perception.
7. **Use the provided model.** v7 adapts the organisers' Drex Max decision model
   and edits only the inference policy: 0.2 s pacing, turn mode, start step,
   static recovery, no-idle bias, mouse fire. Built; the kernel is pushed with
   the model attached, and the first (no-model) run verified the fallback.

## 6. Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-09 | Submit the sample baseline once | Establish the floor; the user asked for one submission of the provided sample |
| 2026-12-09 | Do not submit v1 yet | v2 supersedes it; the daily budget is five |
| 2026-12-09 | Submit v2 greedy | User approved one more run; greedy is the first algorithmic step |
| 2026-12-09 | No VLM in v1/v2 | Latency and failure modes; the prior must be measured first |
| 2026-12-09 | Ship v3/v4/v5 as small-backbone re-implementations | Weights and internet are unavailable at scoring time; the recipes and the per-game comparison still carry information |
| 2026-12-09 | Queue the last three instead of retrying | Kaggle hard-caps a team at 2 pending submissions; 400 "Submission not allowed" is the cap, not a daily limit |
| 2026-12-10 | Ship v6 Perceiver | First screen-reading agent; measured at **0.003**, a regression that retired naive blob heuristics as the main lever |
| 2026-12-13 | Build v7 Drex from the organisers' starter | The strongest public recipe whose weights we can attach as a Kaggle model; no second dataset or network call. Seven inference edits in `agents/v7_drex/NOTICE.md`; not submitted without approval |

## 7. Guardrails

- **No submission without explicit approval.** The daily budget is five.
- **Every spend gets a dated line** in `docs/experiment-log.md`.
- **Every claim is measured or marked unmeasured.** The thesis does not report a
  score it has not seen.
- **Competition data stays out of the repo.** Only our agent files and the
  packaging tooling are committed.

## 8. Next

**Immediate (open work, in order):**

1. **v7 is built** — `agents/v7_drex/agent.py`, `notebooks/gga-v7-drex/`.
   Local checks pass (`smoke_test`, `drex_test`, `bench_latency`). Kernel
   versions are pushed: the first run (no model attached) proved the fallback
   and logged `readout.safetensors: MISSING`; the model-attached run with
   `machine_shape: NvidiaRtxPro6000` is queued. Submitting spends one daily slot
   and needs explicit approval.
2. **Read v7 before spending a slot.** The kernel log must show that
   `readout.safetensors` was found and that `DecisionModel` loaded. A run that
   fell back to the v5-style policy is not a test of the model.
3. **Paper before arXiv** — `challenge_2/paper/README.md` has the checklist:
   v6 score, v7 result, recompute leaderboard aggregates, rewrite the prose in
   your own voice, keep the AI disclosure, set the affiliation line. Upload
   `main.tex` + `figures/*.pdf` only.
4. **Rotate credentials** — the GitHub PAT and Kaggle token pasted during setup
   should be revoked and reissued; update `KAGGLE_JSON` and the local files.

**Still unmeasured:** per-game scores are not exposed by the Kaggle API, so the
ladder is a mean only; benchmark variance across seeds is unmeasured; v7's
leaderboard effect is unknown until a submitted rerun settles.

- Keep the experiment log current; the ladder is the judge.
