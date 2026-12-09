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
