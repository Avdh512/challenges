<div align="center">

<h1>🎮 Challenge 2 — Generalist Gaming Agent</h1>

<p><em>One agent. Unfamiliar browser games. Pixels only.</em><br>
A single <code>agent.py</code> for the Kaggle <strong>Generalist Gaming Agent</strong> benchmark: a JPEG frame,
a written brief and a universal mouse-keyboard tool list — then the clock starts.<br>
We keep the organisers' sample as the floor and build up one change at a time.<br>
<strong>The ladder is the only judge.</strong></p>

<a href="https://avdh-challenges.surge.sh/gga.html">
  <img src="https://img.shields.io/badge/%E2%96%B6%20LIVE%20SHOWCASE-Surge-1e4b73?style=for-the-badge&logo=lightning&logoColor=white" height="40" alt="Live showcase">
</a>
<a href="https://github.com/Avdh512/challenges/tree/main/challenge_2">
  <img src="https://img.shields.io/badge/SOURCE-GitHub-141414?style=for-the-badge&logo=github&logoColor=white" height="40" alt="Source">
</a>
<a href="https://www.kaggle.com/competitions/generalist-gaming-agent">
  <img src="https://img.shields.io/badge/KAGGLE-Competition-20beff?style=for-the-badge&logo=kaggle&logoColor=white" height="40" alt="Kaggle">
</a>

<br>

<img src="https://readme-typing-svg.demolab.com?font=Archivo&weight=800&size=19&pause=1100&color=C8371C&center=true&vCenter=true&width=640&lines=one+file+plays+every+game;pixels+are+the+only+input;frame+change+is+a+reward;diagnose+%C2%B7+validate+%C2%B7+ship" alt="typing animation">

<br><br>

<a href="https://avdh-challenges.surge.sh/gga.html"><b>Live</b></a> &nbsp;·&nbsp;
<a href="THESIS.md"><b>Thesis</b></a> &nbsp;·&nbsp;
<a href="paper/main.pdf"><b>Paper (PDF)</b></a> &nbsp;·&nbsp;
<a href="PLAN.md"><b>Plan</b></a> &nbsp;·&nbsp;
<a href="docs/experiment-log.md"><b>Experiment log</b></a> &nbsp;·&nbsp;
<a href="https://github.com/Avdh512/challenges/tree/main/challenge_2"><b>Source</b></a>

<br><br>

![License](https://img.shields.io/badge/license-MIT-1e4b73?style=for-the-badge)
![Agents](https://img.shields.io/badge/agents-7-c8371c?style=for-the-badge)
![Games](https://img.shields.io/badge/public_games-4-141414?style=for-the-badge)
![Scored](https://img.shields.io/badge/scored-6%20of%206-1e4b73?style=for-the-badge)
![Best](https://img.shields.io/badge/best_public-0.023-2f7d32?style=for-the-badge)

</div>

---

<div align="center">

> **"A held key is a bug, not a policy."**

</div>

---

## 🧭 What this is

The second entry in the challenges index. One agent must play browser games it has
never seen, with no game API and no internet at scoring time. The submission is a
Kaggle notebook version that runs the organisers' inference server; the server is
the only thing that talks to the hidden games.

## 🎯 The agents

| Agent | What it does | Score |
|---|---|---|
| [`sample_baseline`](agents/sample_baseline/agent.py) | Organisers' sample: Space → Enter → click, then hold `ArrowRight` | **0.001** |
| [`v1_generalist`](agents/v1_generalist/agent.py) | Control profile, direction rotation, fire + swept aim, freeze recovery | held |
| [`v2_greedy`](agents/v2_greedy/agent.py) | ε-greedy bandit over seven macros; reward = frame delta | **0.018** |
| [`v3_nitrogen`](agents/v3_nitrogen/agent.py) | **NitroGen-lite** — pixels → 247-byte feature → k-NN actions | **0.014** |
| [`v4_vlm_rl`](agents/v4_vlm_rl/agent.py) | **Cradle-lite** — 12-bit scene descriptor + tabular Q-learning | **0.019** |
| [`v5_gamer`](agents/v5_gamer/agent.py) | **Gamer-lite** — memory, loop-breaking, streaming Q(λ) | **0.023** |
| [`v6_perceiver`](agents/v6_perceiver/agent.py) | **Perceiver** — connected-component sprites, aimed fire, scroll-verified steering | **0.003** |
| [`v7_drex`](agents/v7_drex/agent.py) | **Drex** — organisers' 255-way decision model, edited: turn mode, start step, 0.2 s pacing, mouse fire | built, not submitted |

**Best public 0.023 — rank 2,332 of 2,481 teams** (leader 0.588, median 0.314).
v2–v5 land inside a 0.009 band: they beat the sample by 14–23× but all fail the
same way, because none of them perceives the screen. v6 was the first perception
pass and it **regressed to 0.003** — a measured warning that naive blob
heuristics can cost more than they add. v7 takes the other route: the
organisers' own 255-way decision model, with the inference policy edited for the
200 ms grid (see [the change table](agents/v7_drex/NOTICE.md)). That is the
first weights-backed rung and the one the next submission should test.

The last three take open research recipes and shrink the backbone until it fits
the 200 ms action grid on CPU. They are re-implementations of published
*training and inference recipes*, not the released checkpoints:

- **v3** follows [NitroGen](https://github.com/MineDojo/NitroGen) — a vision-action
  foundation model (ViT + diffusion transformer, ~493M params, 40k hours of
  gameplay) — down to raw pixels and a non-parametric action head.
- **v4** follows [Cradle](https://github.com/BAAI-Agents/Cradle) (VLM in a
  computer-control loop) and [DreamerV3](https://github.com/danijar/dreamerv3)
  (RL from pixels), with a quantised scene descriptor standing in for the caption.
- **v5** follows [Gamer](https://github.com/RainBowLuoCS/Gamer) (miHoYo) —
  short/long-term memory, reasoning, online RL and streaming inference — on a
  tabular Q(λ) backbone.

## 🧠 v7 — the decision model, edited

v7 is the organisers' **Drex Max** starter (`readout.safetensors`, a fixed
255-way readout over 1 wait + 59 key holds + 195 click cells), with seven
inference-side changes. The option table and the model call are untouched — any
reordering would invalidate the weights — so every edit is about *how* the
choice is issued:

| Change | Effect |
|---|---|
| 0.2 s reply pacing (was 1.25 s) | One action-grid slot per decision instead of six. |
| Turn mode | In grid/turn-based briefs a hold becomes one tap, so keys do not stay pinned. |
| Start step | Space → Enter → centre click before the model is asked. |
| Static-screen recovery | Ten unchanged turns release inputs and probe Space, Enter, then the brightest blob. |
| No-idle bias | A second `wait` on a moving screen is overruled. |
| Mouse-fire mapping | In aim/fire games a click cell becomes pointer + held left button. |
| Graceful fallback | Missing weights or a failed prediction falls back to a legal v5-style policy. |

The weights are not shipped; the notebook attaches the public
`nace-ai/drex-max` model (`transformers/v1`) and reads its `readout.safetensors`
at scoring time. Local checks: `tools/smoke_test.py`,
`tools/drex_test.py`, `tools/bench_latency.py`.

## 🧪 How it is scored

Per game, the raw score is normalised to `[0, 1]`:

```
maximize:  clamp((raw - floor) / (reference - floor), 0, 1)
```

The idle agent sets the floor, so doing nothing earns zero. The leaderboard is the
unweighted mean over games; an unrun game is zero. Public references:
Asteroid Capitalist 5,760 · Blarglike 902 · Cavebots 600 · Off Line 781.

## 🗂️ Layout

```
challenge_2/
  THESIS.md                 # the write-up: benchmark, method, limits
  PLAN.md                   # rules, constraints, phases, decision log
  paper/                    # arXiv preprint source + compiled PDF
  docs/experiment-log.md    # every submission and its settled score
  agents/sample_baseline/   # the organisers' sample, verbatim
  agents/v1_generalist/     # control inference + rotation
  agents/v2_greedy/         # epsilon-greedy over frame change
  agents/v3_nitrogen/       # pixels -> feature -> k-NN actions
  agents/v4_vlm_rl/         # scene descriptor + tabular Q-learning
  agents/v5_gamer/          # memory + reasoning + streaming Q(lambda)
  agents/v6_perceiver/      # classical-CV perception (measured, regressed)
  agents/v7_drex/           # organisers' decision model + edited inference
  tools/make_kernel.py      # agent -> submittable Kaggle kernel folder
  tools/smoke_test.py       # harness-stubbed correctness gate
  tools/drex_test.py        # 255-option / turn-mode / mouse-fire checks
  tools/perception_test.py  # synthetic perceptual checks
  tools/submit_queue.py     # respects the 2-pending cap
  tools/update_status.py    # Kaggle -> docs/data/gga.json (live scores)
  notebooks/                # the exact kernel versions pushed
```

## 🖥️ Live site

| Surface | URL |
|---|---|
| Production (Surge) | <https://avdh-challenges.surge.sh> |
| GGA showcase | <https://avdh-challenges.surge.sh/gga.html> |
| GitHub Pages mirror | <https://avdh512.github.io/challenges/> |

## 📄 License & attribution

MIT for our code — see [LICENSE](../LICENSE).

`agents/sample_baseline/agent.py` is the competition's reference sample, kept
verbatim with attribution. `v1_generalist` … `v6_perceiver` are our derivations.
`v3_nitrogen`, `v4_vlm_rl` and `v5_gamer` are independent re-implementations of
published recipes from [NitroGen](https://github.com/MineDojo/NitroGen),
[Cradle](https://github.com/BAAI-Agents/Cradle) /
[DreamerV3](https://github.com/danijar/dreamerv3) and
[Gamer](https://github.com/RainBowLuoCS/Gamer) respectively; no upstream code or
weights are included. `v7_drex` is an edited copy of the organisers' Drex Max
starter; the weights stay in the public `nace-ai/drex-max` model and the changes
are listed in [`agents/v7_drex/NOTICE.md`](agents/v7_drex/NOTICE.md). Competition
data, game builds and the harness are not redistributed here.
