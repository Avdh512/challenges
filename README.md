<div align="center">

<h1>🧩 Challenges</h1>

<p><em>Competitive AI, hackathons and CTFs — code, plan, score.</em><br>
A working index of problems I have taken on. Every entry ships the agent, the experiment log, and the settled result.<br>
<strong>One change at a time.</strong></p>

<a href="https://avdh-challenges.surge.sh">
  <img src="https://img.shields.io/badge/%E2%96%B6%20LIVE%20SITE-Surge-1e4b73?style=for-the-badge&logo=lightning&logoColor=white" height="40" alt="Live site">
</a>
<a href="https://avdh512.github.io/challenges/">
  <img src="https://img.shields.io/badge/MIRROR-GitHub%20Pages-c8371c?style=for-the-badge&logo=github&logoColor=white" height="40" alt="GitHub Pages mirror">
</a>
<a href="https://github.com/Avdh512/challenges">
  <img src="https://img.shields.io/badge/SOURCE-GitHub-141414?style=for-the-badge&logo=github&logoColor=white" height="40" alt="Source">
</a>

<br>

<img src="https://readme-typing-svg.demolab.com?font=Archivo&weight=800&size=19&pause=1100&color=C8371C&center=true&vCenter=true&width=560&lines=diagnose+%C2%B7+validate+%C2%B7+ship;code+%C2%B7+plan+%C2%B7+score;one+change+at+a+time" alt="typing animation">

<br>

<img src="docs/assets/demo-index.jpeg" width="760" alt="Challenges index — vintage technical manual style">

<br><br>

<a href="https://avdh-challenges.surge.sh"><b>Live</b></a> &nbsp;·&nbsp;
<a href="https://avdh512.github.io/challenges/"><b>Mirror</b></a> &nbsp;·&nbsp;
<a href="https://github.com/Avdh512/challenges"><b>Source</b></a> &nbsp;·&nbsp;
<a href="challenge_1"><b>PTCG entry</b></a> &nbsp;·&nbsp;
<a href="challenge_2"><b>GGA entry</b></a>

<br><br>

![License](https://img.shields.io/badge/license-MIT-1e4b73?style=for-the-badge)
![Challenges](https://img.shields.io/badge/challenges-2-c8371c?style=for-the-badge)
![Agents](https://img.shields.io/badge/agents-9-141414?style=for-the-badge)
![Validation](https://img.shields.io/badge/validation_games-1600-1e4b73?style=for-the-badge)
![Last commit](https://img.shields.io/github/last-commit/Avdh512/challenges?style=for-the-badge&color=c8371c)

</div>

---

<div align="center">

> **"Measure honestly. Ship the log. Let the ladder decide."**

</div>

---

## 🧭 What this is

A single place for the competitive problems I actually finish. Not a trophy case — a lab notebook.

Each entry keeps the same shape:

- **the code** that ran,
- **the plan** and the constraints,
- **the experiment log** with the settled score,
- **the tools** needed to reproduce it.

The first entry is the **Kaggle PTCG AI Battle Challenge**: five agents on a live Elo ladder.
The second is the **Kaggle Generalist Gaming Agent**: one agent, unfamiliar browser games,
a sample floor, four small agents and a perception pass. Best public **0.023**. Two v7
branches exist: **v7 Drex** (unsubmitted) edits the organisers' 255-way decision model for
the 200 ms grid, and **v7 Look** (submitted) keeps the best policy and moves only the pointer.

## ⚠️ Correction (2026-12-07)

The current **659.3** ladder score is from the **official Iono sample**, not our code.
The assistant (DeepSeek V4.1 Flash in OpenCode) spent four of five daily submissions on official
sample agents without asking first — that was the mistake. The official samples are now kept as the
**target to beat**; our own policy is v4/v4m (~405).

## 🎯 Benchmarks vs our code

- **Benchmarks:** [`challenge_1/benchmarks/official/`](challenge_1/benchmarks/official) — public Kaggle samples (Apache-2.0).
- **Our code:** [`challenge_1/agents/`](challenge_1/agents) — v4 / v4m, plus `dp_v1` (unsubmitted Dragapult variant).

## 🧩 Index

| # | Challenge | Type | Status | Entry |
|:---:|---|---|---|---|
| **Challenge 1** | **PTCG AI Battle** | Kaggle simulation | 🟢 Live — target 669.5 | [challenge_1](challenge_1) · [showcase](https://avdh-challenges.surge.sh/ptcg.html) |
| **Challenge 2** | **Generalist Gaming Agent** | Kaggle research | Live — 7 runs, best **0.023** | [challenge_2](challenge_2) · [showcase](https://avdh-challenges.surge.sh/gga.html) |
| 03 | Security notes | CTF | ⚪ Queued | — |

> **2026-12-08:** submitted **5 today** — testrun_1, testrun_6, testrun_3, testrun_5, testrun_7. **0 slots left.** Best ladder: **testrun_3 = 619.7**. **testrun_9** (defensive + fixes) ready for tomorrow: meta +2.0%.
>
> **2026-12-09:** Challenge 2 opens. **Sample baseline** submitted (ref 59585614), then **v2 greedy**
> (ref 59585986). One approved submission at a time; scores settling.

## ✨ Features

- 🧩 **One index** — challenges, hackathons and CTFs in the same format
- 📓 **Plan + log** — hypothesis, constraints, metric, settled score
- 📊 **Live board** — scores, sparklines, validation matrices, day-wise notes
- 🖨️ **Technical-manual design** — cream paper, navy header, red accents, `FIG.` / `E-` labels
- 🧪 **Reproducible tools** — local harness, replay analysis, meta gauntlet
- 🚫 **No engine binaries** — competition data stays out of the repo

## 🖥️ Live site

| Surface | URL |
|---|---|
| Production (Surge) | <https://avdh-challenges.surge.sh> |
| PTCG showcase | <https://avdh-challenges.surge.sh/ptcg.html> |
| GGA showcase | <https://avdh-challenges.surge.sh/gga.html> |
| GitHub Pages mirror | <https://avdh512.github.io/challenges/> |

Deploy the static site:

```bash
npx surge docs avdh-challenges.surge.sh
```

## 🗂️ Structure

```
challenges/
  ptcg-ai-battle/
    PLAN.md                 # full plan, findings, roadmap
    docs/experiment-log.md  # dated submission log
    agents/                 # our code: v4, v4m
    benchmarks/official/    # official Kaggle samples (target to beat)
    notebooks/              # Kaggle validation notebooks
    tools/                  # local harness, replay analysis, gauntlet
  docs/                     # static showcase site
    index.html              # challenge index
    ptcg.html               # PTCG live board
    gga.html                # GGA live board (challenge 2)
    assets/                 # styles, interactions, demo shots
  challenge_2/              # Generalist Gaming Agent (GGA)
    THESIS.md               # the write-up: benchmark, method, limits
    PLAN.md                 # rules, scoring, submission mechanics
    agents/sample_baseline/ # organisers' sample, verbatim (the floor)
    agents/v1_generalist/   # control inference + rotation (held)
    agents/v2_greedy/       # epsilon-greedy over frame change (submitted)
    tools/make_kernel.py    # agent -> submittable Kaggle kernel
    tools/smoke_test.py     # harness-stubbed correctness gate
    tools/update_status.py  # Kaggle -> docs/data/gga.json (live scores)
    notebooks/              # the exact kernel versions pushed
```

## 🚫 What is not in this repo

The Pokémon TCG engine (`cg/`, `cg.dll`, `libcg.*`), card data and competition datasets are
competition-use-only and are **not** redistributed here. Download them from the competition after
joining.

## 📄 License & attribution

MIT for our code — see [LICENSE](LICENSE).

The `dp`, `luc`, `abo` and `iono` agents are based on the official Kaggle sample notebooks by
`kiyotah` (Apache-2.0), with a local deck-path patch. `v4` / `v4m` are our own heuristic policies.
