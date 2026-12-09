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
- **Status:** PENDING (gateway rerun)
- **Public score:** pending
- **Slots:** 1 of 5 used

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
- **Status:** PENDING (gateway rerun)
- **Public score:** pending
- **Slots:** 2 of 5 used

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
- **Status:** queued behind the 2-pending cap; auto-submits when a slot frees
- **Public score:** pending
- **Slots:** 3 of 5 (when accepted)

### Submission 4 — v4 Cradle-lite (descriptor + RL)

- **Kernel:** `demonislive/gga-v4-vlm-rl` v1 (COMPLETE)
- **Agent:** `agents/v4_vlm_rl/agent.py`
- **Change:** a 12-bit luma scene descriptor replaces the VLM caption; tabular
  Q-learning over descriptor states with optimistic init; stall detector does a
  deliberate `Space`/click intervention. [Cradle](https://github.com/BAAI-Agents/Cradle)
  loop + [DreamerV3](https://github.com/danijar/dreamerv3) RL, shrunk.
- **Notebook:** `notebooks/gga-v4-vlm-rl/`
- **Status:** queued behind the 2-pending cap
- **Public score:** pending
- **Slots:** 4 of 5 (when accepted)

### Submission 5 — v5 Gamer-lite (memory + streaming RL)

- **Kernel:** `demonislive/gga-v5-gamer` v1 (COMPLETE)
- **Agent:** `agents/v5_gamer/agent.py`
- **Change:** short-term history + loop detection, bounded long-term Q/visit
  memory, reasoning planner, Watkins' Q(λ) with eligibility traces, one
  descriptor per step. [Gamer](https://github.com/RainBowLuoCS/Gamer) recipe on a
  tabular backbone.
- **Notebook:** `notebooks/gga-v5-gamer/`
- **Status:** queued behind the 2-pending cap
- **Public score:** pending
- **Slots:** 5 of 5 (when accepted)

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
