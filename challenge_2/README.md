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
<a href="PLAN.md"><b>Plan</b></a> &nbsp;·&nbsp;
<a href="docs/experiment-log.md"><b>Experiment log</b></a> &nbsp;·&nbsp;
<a href="https://github.com/Avdh512/challenges/tree/main/challenge_2"><b>Source</b></a>

<br><br>

![License](https://img.shields.io/badge/license-MIT-1e4b73?style=for-the-badge)
![Agents](https://img.shields.io/badge/agents-3-c8371c?style=for-the-badge)
![Games](https://img.shields.io/badge/public_games-4-141414?style=for-the-badge)
![Submission](https://img.shields.io/badge/submissions-2%20of%205-1e4b73?style=for-the-badge)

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

## 🎯 The three agents

| Agent | What it does | Status |
|---|---|---|
| [`sample_baseline`](agents/sample_baseline/agent.py) | Organisers' sample: Space → Enter → click, then hold `ArrowRight` | submitted `59585614` |
| [`v1_generalist`](agents/v1_generalist/agent.py) | Control profile, direction rotation, fire + swept aim, freeze recovery | held |
| [`v2_greedy`](agents/v2_greedy/agent.py) | ε-greedy bandit over seven macros; reward = frame delta | submitted `59585986` |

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
  docs/experiment-log.md    # every submission and its settled score
  agents/sample_baseline/   # the organisers' sample, verbatim
  agents/v1_generalist/     # control inference + rotation
  agents/v2_greedy/         # epsilon-greedy over frame change
  tools/make_kernel.py      # agent -> submittable Kaggle kernel folder
  tools/smoke_test.py       # harness-stubbed correctness gate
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
verbatim with attribution. `v1_generalist` and `v2_greedy` are our derivations.
Competition data, game builds and the harness are not redistributed here.
