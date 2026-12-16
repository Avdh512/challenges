# Generalist Gaming Agent — Plan, Constraints & Roadmap

Last updated: 2026-12-09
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
| `v6_perceiver` | `agents/v6_perceiver/agent.py` | Blobs + scroll rotation + aimed fire | **0.003** (59644296) — regression |
| `v7_look` | `agents/v7_look/agent.py` | v5 policy + blob aim/click + brief priors | **0.010** (59841131) — regression |
| `v7_drex` | `agents/v7_drex/agent.py` | Organisers' 255-way model edited for 200 ms (parallel branch) | not submitted |

Both perception attempts scored below v5. v6 confounded policy and perception;
v7 confounded perception with brief priors and a loop fix. The best remains a
blind descriptor agent at 0.023.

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
   The scheduler is not the bottleneck; the blind agent is. Next: a small
   detector or quantised VLM, then the game's own state as reward.

## 6. Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-09 | Submit the sample baseline once | Establish the floor; the user asked for one submission of the provided sample |
| 2026-12-09 | Do not submit v1 yet | v2 supersedes it; the daily budget is five |
| 2026-12-09 | Submit v2 greedy | User approved one more run; greedy is the first algorithmic step |
| 2026-12-09 | No VLM in v1/v2 | Latency and failure modes; the prior must be measured first |
| 2026-12-09 | Ship v3/v4/v5 as small-backbone re-implementations | Weights and internet are unavailable at scoring time; the recipes and the per-game comparison still carry information |
| 2026-12-09 | Queue the last three instead of retrying | Kaggle hard-caps a team at 2 pending submissions; 400 "Submission not allowed" is the cap, not a daily limit |

## 7. Guardrails

- **No submission without explicit approval.** The daily budget is five.
- **Every spend gets a dated line** in `docs/experiment-log.md`.
- **Every claim is measured or marked unmeasured.** The thesis does not report a
  score it has not seen.
- **Competition data stays out of the repo.** Only our agent files and the
  packaging tooling are committed.

## 8. Next

**Current state (2026-12-16):**

1. **v7 settled at 0.010** (ref 59841131) — below v5's 0.023. Best remains v5.
   Both perception attempts regressed; see `docs/experiment-log.md`.
2. **Do not spend more slots on blind variants.** Every submission now takes
   ~2 days to settle. The next experiment must be evaluated locally against the
   real games before it is submitted, and must change exactly one variable
   (`git diff` on the agent file should be one behavioural change).
3. **Next technical step:** a learned visual encoder that ships inside the
   kernel (no internet at scoring time: weights must be baked in or trained in
   the 540-minute kernel run), not another hand-written blob prior.
4. **Paper** — `challenge_2/paper/README.md` checklist; v6/v7 numbers are in,
   only the author's rewrite and the affiliation remain.
5. **Rotate credentials** — GitHub PAT and Kaggle token.

**v7 Drex** (parallel branch by the author, `agents/v7_drex/`) is unsubmitted;
it edits the organisers' 255-way decision model for the 200 ms grid.

**Still unmeasured:** per-game scores are not exposed by the Kaggle API, so the
ladder is a mean only; benchmark variance across seeds is unmeasured; v6's
leaderboard effect is unknown until the rerun completes.

- Keep the experiment log current; the ladder is the judge.
