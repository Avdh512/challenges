# Engine lookahead — what we tried and what it measured

The SDK exposes `search_begin / search_step / search_end`: a perfect-information fork of the live
game. That is a real search API, not a toy. Four variants were built on top of it; none beat the
plain policy by a margin that survives a 200-game sample.

## Attempts

| Build | Idea | Horizon | Samples | Result vs v5 (200 games) |
|---|---|---|---:|---:|
| v5 | fork every candidate, play to the end of the game | game | 1 | **3–17** (40 games, 0.15) |
| v6 | play our remaining turn + the opponent's turn, stop at our next turn | 1 round | 3 | **97–103** (0.485) |

v6 details: 4 candidates, 3 determinizations, 250 ms per searched decision, 2.5 s per game,
override only when the best action beats the policy pick by 700 points and wins 2 of 3 samples.

## Why it does not help

1. **The opponent model is us.** Inside a rollout the opponent plays our own policy. It does not
   know their deck's threats (Crustle immunity, Abomasnow spread, Bellibolt energy engine), so lines
   that punish a generic opponent look better than they are.
2. **Determinization is a guess.** Hidden hands are sampled from a matched archetype; when the guess
   is wrong, a rollout can look winning for the wrong reason.
3. **The value is hand-made.** Prizes + HP + energy is a weak proxy for a game decided by card
   advantage and tempo.
4. **Noise per decision is larger than the edge.** Even with 3 samples the standard error of a
   one-round rollout is comparable to the difference between the top two heuristic actions.

## What would make it work

* A learned value function (the 1015-rated notebook uses exactly that: Blind-V value head over
  policy candidates — not a game-tree search).
* Move ordering from the policy so only genuinely close decisions are forked.
* Many more samples per decision (10+) inside a real time budget, which needs the value to be cheap.

## Current state

* `v5` ships with the lookahead **disabled** (`PTCG_SEARCH=0` by default); the code is kept as the
  harness for future work.
* `v6` keeps it enabled for experiments only; **not submitted**.
* Cost when enabled: ~10 ms per decision average, 260 ms worst case — well inside the clock.
