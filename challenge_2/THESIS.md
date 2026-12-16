# Playing Games It Has Never Seen

### A control-inference baseline for the Kaggle *Generalist Gaming Agent* benchmark

**Author:** Avdhesh Kumar Sharma (`demonislive` on Kaggle, `Avdh512` on GitHub)
**Entry:** Challenge 2 — Generalist Gaming Agent (GARC), Kaggle Research competition
**Date:** 2026-12-09
**Status:** five runs submitted and settled on 2026-12-09–10 — sample 0.001,
v3 0.014, v2 0.018, v4 0.019, v5 0.023; public rank 2,096 of 2,239
**Code:** [`agents/`](agents) · **Plan:** [`PLAN.md`](PLAN.md) · **Log:** [`docs/experiment-log.md`](docs/experiment-log.md)

---

## Abstract

The *Generalist Gaming Agent* (GGA) competition asks for one agent that can play
unfamiliar browser games from pixels alone. There is no training set of
trajectories, no game-specific API, and no internet at evaluation time: a single
`agent.py` receives a JPEG frame, a natural-language brief, and a universal tool
list, and must return one input action before the game moves on. This thesis
documents a deliberately small first entry. We take the organisers' reference
sample — a three-input opener followed by a permanently held `ArrowRight` — and
replace the fixed key with a *control-inference scheduler*: the agent reads the
brief once per game, classifies it as keyboard- or mouse-first, rotates held
directions on a fixed cadence, keeps the fire button down and sweeps the aim in
mouse games, and replays the opener when the frame has been frozen long enough
to imply a menu or a game-over screen. The result is still a heuristic, not a
learned policy, but it is a generalist heuristic: it never keys on a game name
and it uses only the observation contract. We then take three open research
recipes — NitroGen's pixels-to-actions recipe, the Cradle/DreamerV3 screenshot →
reasoning → RL loop, and Gamer's memory + streaming-RL recipe — and shrink each
backbone until it fits the 200 ms action grid on a CPU, so the published ideas
can be tested inside the harness rather than described outside it. We report the
baseline's leaderboard result, the design constraints imposed by the harness, and
the measurement protocol we will use for the next iteration. The central claim is
modest and testable, and the measurement is now in: **a cheap control prior beats
the organisers' sample by 14–23×, but every variant we built lands inside a 0.009
band (0.014–0.023) while the leaderboard median is 0.314 and the leader is 0.588.
On this benchmark the binding constraint is perception, not scheduling, and a held
key is still a bug.**

---

## 1. Introduction

Most game-playing agents are specialists. They are trained or tuned against one
environment, with a known action set, a reward signal, and thousands of
episodes. The GGA benchmark removes all four: the games are hidden, the action
space is a generic mouse-and-keyboard tool list, the only reward is a scalar
read from the game's own state after the episode, and the agent gets one
ten-minute attempt per game.

That changes the problem. The agent cannot learn the game during the episode in
any meaningful sense — ten minutes of wall clock, with a decision every 200 ms,
is a few thousand observations at best. What it *can* do is bring priors:
games usually start with Space, Enter, or a click; movement is usually a held
direction; shooters usually want the pointer and the left button; turn-based
games usually want discrete key presses; a frozen screen usually means a menu.
This entry is an attempt to encode those priors cleanly, measure them, and keep
the measurement honest.

The contribution is not a high leaderboard position. It is a reproducible
baseline, a harness-faithful local test, and a written record of which choices
are defensible before a model is added.

---

## 2. The benchmark

### 2.1 Competition shape

| Field | Value |
|---|---|
| Host | GARC (Generalist Agent Research Collective) |
| Category | Research / agentic |
| Prize pool | $50,000 |
| Teams | 2,130 at the time of writing |
| Deadline | 2027-03-01 |
| Submissions | kernel-only, 5 per day, 2 scored |
| Runtime | 540 min CPU / 540 min GPU |
| Output | `submission.parquet` with `game_id`, `score` |
| Internet | disabled during scoring |

Because `onlyAllowKernelSubmissions` is true, there is no CSV upload path. A
submission is a Kaggle notebook version that runs the organisers' inference
server; the server is the only thing that talks to the hidden games.

### 2.2 The agent contract

The evaluation service constructs `Agent()` once, before the first game's clock
starts, and then hands it game after game. Each call is

```python
def step(self, obs: Observation, tools: list[ToolSpec]) -> Action: ...
```

`obs` carries the current JPEG frame, the last four frames, the frames since the
previous reply (up to eight, evenly spread), the episode clock, what is
currently held, the running input program, the previous action's result, and an
`info` dictionary with the brief (`description`), the controls text, the time
remaining, the viewport, the frame rate, and the grid size. `tools` is the
universal action schema: nine single-input tools (`click`, `move`, `drag`,
`scroll`, `press_key`, `hold_keys`, `key_down`, `key_up`, `wait`), a timed
`sequence` of up to 200 desired input states, and `skip`.

Timing is the hard constraint. The game runs at 20 fps and accepts a reply at a
grid point every four frames (200 ms). A reply that arrives within roughly
130 ms of the observation takes effect at the next grid point; slower replies
take effect one grid point later. A decision may take at most 90 s, but the
game keeps running while the agent thinks, so latency is paid in game time. The
practical rule is: **reply in a few milliseconds, and make the reply itself a
program that keeps playing until the next one.**

`sequence` is the key tool. A step with `duration_ms: 0` holds its keys,
buttons, and pointer until the next reply. That turns the agent from a
frame-by-frame controller into a macro-action scheduler: each decision installs
a small program, and the program keeps acting during the 200 ms the agent is
computing the next one.

### 2.3 Scoring

For each game, the raw score is the best reading of the game's own state during
the episode. It is normalised to `[0, 1]`:

```
maximize:  clamp((raw - floor) / (reference - floor), 0, 1)
minimize:  clamp(reference / raw, 0, 1)          # lap-time metrics
```

`reference` is a calibrated human/measurement target and `floor` is the greater
of the organiser's floor and the idle agent's best raw score, so doing nothing
earns zero. The leaderboard score is the **unweighted mean over the games**;
games that are not run count as zero.

The four public sample games and their references:

| Game | Genre | Metric | Reference |
|---|---|---|---:|
| `asteroid_capitalist` | Action | dollars | 5,760 |
| `blarglike` | Adventure | score | 902 |
| `cavebots` | Strategy | survival seconds | 600 |
| `off_line` | Racing | score | 781 |

The private split is unseen. Public-only tuning is therefore a known trap: a
public notebook that scored well on the sample games alone reported **0.196**,
while agents built for transfer reported **0.35–0.47**. This entry treats the
public score as a regression test, not a target.

---

## 3. Related work

The design sits between two literatures. Vision-language-action agents
(Gemma/Qwen-style policies) can read a brief and a screenshot and emit a JSON
action; the strong public GGA notebooks are in this family. Classical game
agents instead exploit a known state and action space, which GGA does not
provide. This entry deliberately starts below both: a *control prior* with no
model, so that later model calls have a measured floor to beat. The comparison
we care about is not "heuristic versus VLM" in general, but "what does the
cheapest possible generalist get, and where exactly does it fail?"

---

## 4. Method

### 4.1 Baseline: the organisers' sample

The shipped `submission/agent.py` is the reference. It:

1. presses `Space`, then `Enter`, then clicks the centre of the viewport;
2. after that, returns a `sequence` holding `ArrowRight` forever;
3. re-opens the game if a dropped input reports a reload or relaunch (at most
   twice);
4. never inspects the brief, the genre, or the frame.

It is correct, cheap, and almost perfectly non-general: it assumes every game
starts with one of three inputs and is played by moving right. We keep it as
`agents/sample_baseline/agent.py` and as the measurement floor.

### 4.2 v1: control inference plus a macro-action scheduler

`agents/v1_generalist/agent.py` changes one thing at a time.

**Control profile.** On the first observation of a game, the agent concatenates
`info["controls"]`, `info["description"]`, and `info["genre"]` and lowercases
them. If the text mentions mouse, aim, fire, shoot, pointer, or click, the game
is treated as mouse-first; otherwise keyboard-first. If it mentions accelerate,
thrust, or speed up, `ArrowUp` is kept held while steering. The profile is
recomputed only on a new game.

**Moving baseline.** The held direction rotates
`Right → Down → Left → Up` every 12 turns (~2.4 s). This is intentionally dumb:
it is a coverage prior, not a plan. Its purpose is to stop the agent from
pinning itself to one wall, and to give turn-based games a stream of discrete
presses. Because every reply re-installs the program, each turn produces a fresh
key-down, which is what a grid-step game needs.

**Mouse prior.** In mouse games the agent holds the left button and moves the
pointer on a slow Lissajous path around the viewport centre. The brief for the
Action sample is explicit: fly, aim with the mouse, hold fire. The sample never
does the second or third part.

**Menu recovery.** The agent hashes each JPEG with BLAKE2b. If the hash is
unchanged for 15 consecutive turns (~3 s), it concludes the screen is frozen —
a title card, a pause, or a game-over screen — and replays the opener
`Space → Enter → centre click`, one per turn, before resuming. The threshold is
deliberately long: turn-based games change at least a pixel on an accepted
move, so they do not trip it; a genuinely static screen does.

**Failure containment.** Every path returns a valid `Action`. The sample's
reload/relaunch handling is preserved, the click coordinates are read from the
tool schema rather than hard-coded, and no exception can escape `step`.

### 4.3 Why not a VLM in v1

A model would help most on the two games where the control prior is weakest:
the turn-based dungeon (which needs a map) and the strategy game (which needs a
build order). But a model also adds a latency bill on every grid point and a new
failure mode (unparseable output, refused request) that the harness degrades to
`skip`. The defensible order is: measure the prior, then spend the model budget
where the prior is measurably blind. That is the v2 question, not the v1 claim.

### 4.4 v2: greedy on frame change

v2 keeps the sample's opener and turns the *observation* into a reward. After
each macro action it computes the mean absolute difference between the previous
and current 32×24 grayscale thumbnail. That delta is credited to the action that
was running. A tiny ε-greedy bandit (ε = 0.20) then chooses the next macro from a
seven-action library: hold Right / Down / Left / Up, `fire` (mouse games only),
`Space`, and a centre click.

The inductive bias is deliberately crude: an action that changes the screen is
more likely to be doing something than one that does not. It is wrong in
specific ways — a pause screen changes once and then stops; a wall bump can
animate without progressing — which is why the freeze detector and the opener
remain. But it is a *measured* bias, it costs one JPEG decode and a few
arithmetic operations, and it converts the sample's hard-coded `ArrowRight`
into a decision the agent can revise when the screen stops moving.

The greedy policy is optimistic-initialised (every macro is tried once because
its mean is `+∞` until it has a sample), so it cannot get stuck on an untried
action. It re-decides every six turns (~1.2 s) and re-installs the held program
in between, which is the cheapest way to keep acting while the next observation
is pending.

### 4.5 v3 NitroGen-lite: pixels straight to actions

NitroGen ([MineDojo/NitroGen](https://github.com/MineDojo/NitroGen), NVIDIA) is an
open vision-action foundation model trained by behaviour cloning on roughly
40,000 hours of gameplay: raw frames in, actions out, a SigLIP2 ViT encoder and a
diffusion-matching transformer head of about 493M parameters. It emits gamepad
actions; this competition exposes a mouse-keyboard tool list.

`agents/v3_nitrogen/agent.py` keeps the *shape* of that model, not its weights —
there is no network and no download during scoring:

```
pixels -> visual feature -> action, learned online from the agent's own rollouts
```

The encoder is a 20×12 grayscale thumbnail plus four quadrant means and two
motion scalars (247 bytes). The head is a k-nearest-neighbour regressor over
(feature, action, observed screen change) transitions with a UCB exploration
bonus: the same pixels lead to the same action unless the evidence says
otherwise. It is a non-parametric vision-action head rather than a trained
network, and the file says so; the claim is that the recipe survives when the
backbone is shrunk by six orders of magnitude. Mouse games add a held-left-button
fire macro with a sweeping aim, so both halves of the action space are exercised.

### 4.6 v4 Cradle-lite: a scene descriptor plus tabular RL

Cradle ([BAAI-Agents/Cradle](https://github.com/BAAI-Agents/Cradle)) puts a
vision-language model in a general computer-control loop — screenshot → caption
and reasoning → keyboard and mouse. DreamerV3
([danijar/dreamerv3](https://github.com/danijar/dreamerv3)) learns a policy from
pixels through a world model and RL. Neither can run here: no weights, no
network, and a forward pass would miss the grid.

`agents/v4_vlm_rl/agent.py` keeps the loop and replaces the caption with a
12-bit scene descriptor: a 4×3 luma grid thresholded at its mean, plus a flag for
a uniform screen. That descriptor is the "language" state. Q-learning runs over
those states with optimistic initialisation, so every macro is tried at least
once. The reward is the only immediate signal the harness exposes — normalised
thumbnail change — plus a novelty bonus and a small survival term. A stalled-screen
detector triggers a deliberate "reasoning" intervention: confirm the UI with
`Space` or a click, then resume. This is the most model-like of the three in its
control flow and the least model-like in its parameters, which is exactly the
trade the latency budget forces.

### 4.7 v5 Gamer-lite: memory, reasoning and streaming RL

Gamer ([RainBowLuoCS/Gamer](https://github.com/RainBowLuoCS/Gamer), miHoYo) is a
generalist vision-language-action model for long-horizon, real-time games:
observations, short-term history, long-term memory, reasoning, continual
pretraining on gameplay, online RL, and a streaming inference engine that reports
about a 20× latency cut. `agents/v5_gamer/agent.py` keeps the recipe on a tabular
backbone:

- **observations** → the same 4×3 luma descriptor (the "visual token");
- **short-term memory** → the last 12 states, used for loop detection;
- **long-term memory** → Q(s,a), visit counts and first-seen turns, bounded;
- **reasoning** → a planner that breaks loops and confirms stalled screens;
- **streaming inference** → one descriptor per step, a bounded trace set, an
  immediate reply; the held program keeps playing while we think;
- **online RL** → Watkins' Q(λ) with eligibility traces, updated from the
  frame-change reward at every grid point.

The result remembers where it has been, notices when it is circling, deliberately
re-opens a stuck screen, and improves its macro choice online. It is not the
Gamer model; it is the training and inference recipe, shrunk until it runs in a
few milliseconds on CPU.

---

## 5. Experimental setup

**Baseline run.** The organisers' sample was packaged as the kernel
`demonislive/gga-sample-baseline` (notebook in
[`notebooks/gga-sample-baseline/`](notebooks/gga-sample-baseline)) and submitted
once, on 2026-12-09. The notebook writes `agent.py` to `/kaggle/working`, adds
the competition dataset to `sys.path`, and calls `GGAInferenceServer().run()`.
The non-rerun run writes a placeholder `submission.parquet`; the scored rerun is
written by the gateway with the real per-game rows.

**v2 run.** Packaged the same way as `demonislive/gga-v2-greedy`
([notebook](notebooks/gga-v2-greedy)) and submitted once, after explicit
approval, on 2026-12-09 (ref 59585986). The submission budget is five per day
and the entry's rule is one approved submission at a time. `v1_generalist` is
implemented, unit-tested, and deliberately **held**: v2 supersedes it as the
first algorithmic step, and the held version remains the control when we compare
a fixed prior against the bandit.

**Local verification.** `tools/smoke_test.py` injects a stub of `gga.protocol`
and drives the agent through synthetic observations: opening sequence, keyboard
rotation, mouse fire-and-aim, accelerated controls, a frozen screen, a dropped
reload, and a clock reset. It asserts that every reply uses a known tool, that
`sequence` steps carry exactly one duration field, that `x`/`y` travel together,
and that no more than eight keys are held. v1–v5 all pass the seven scenarios.
The test is a correctness gate, not a score predictor — the dataset ships no
score readers, and local runs use the original game builds without the
evaluation's fixes and seeds.

**Metric.** The number we report is the competition's own: mean normalised score
over the games in the run'S split, with unrun games counting as zero.

---

## 6. Results

All five runs are scored. The public leaderboard is the only number we report.

### 6.1 The ladder

| Run | Ref | Policy | Public score | Δ vs sample |
|---|---|---|---:|---:|
| sample baseline | 59585614 | Space, Enter, click, hold `ArrowRight` | **0.001** | — |
| v3 NitroGen-lite | 59601858 | pixels → 247-byte feature → k-NN actions | **0.014** | 14× |
| v2 greedy | 59585986 | ε-greedy over frame-delta reward | **0.018** | 18× |
| v4 Cradle-lite | 59602680 | 12-bit descriptor + tabular Q-learning | **0.019** | 19× |
| v5 Gamer-lite | 59622142 | memory + reasoning + streaming Q(λ) | **0.023** | 23× |
| v6 Perceiver | 59644296 | blobs + scroll-verified rotation + aimed fire | **0.003** | 3× |
| v7 Look | 59841131 | v5 policy + blob aim/click + brief priors | **0.010** | 10× |

**Our best is 0.023 (v5), rank 2,637 of 2,795 teams** (the team count grows
daily). The leader is 0.588 and the median team is 0.322.

### 6.2 v6 was a regression, and that is the useful datum

v6 was built to fix what the first five lacked — perception — and it scored
0.003, *below* the blind v2 and v5. The cause is not that perception hurts. It
is that v6 changed the policy and the perception together: scroll-verified
rotation spun the agent on fixed-camera games, a uniform-screen rule pressed
`Space` in dark scenes, and a click branch clicked on a timer. Any one of those
can end an episode early, and the submission cannot tell us which.

v7 therefore tried to isolate the variable. It kept v5's policy and changed where
the pointer goes: on the most target-like blob when firing, on the most
button-like blob when clicking. When no blob was found it fell back to v5's
sweep and centre click. It scored **0.010** — better than v6, worse than v5.

That is a second regression, and it is honest to say the isolation was also
imperfect: v7 additionally added a fire prior (85% when the brief says hold the
button), a click prior (50% in click-heavy games) and a fix to loop-breaking.
Any of those could have cost the 0.013 gap. What survives is narrower but real:
**two attempts to add hand-written perception to this policy both scored below
the blind v5.** A slightly better pointer does not lift the ceiling. Nothing we
can write by hand about blobs and brightness closes a gap of 0.3.

### 6.3 The band

The four blind, non-sample agents occupy a **0.009 band** (0.014–0.023) on a
benchmark whose leaderboard spans 0.588. That is not four different ideas;
statistically it is one idea measured four times. The ordering — v5 > v4 ≈ v2 >
v3 — is weak evidence at best, and we do not claim it is significant.

Two things do survive the noise:

1. **The sample is a true floor.** 0.001 is what "press Space and hold Right"
   earns: essentially nothing. Any agent that moves at all beats it, which means
   the baseline's only job — proving the packaging — is done.
2. **Every cheap prior we tried hits the same ceiling.** Adding memory, eligibility
   traces, a scene descriptor, or pixel features changes the score by less than
   one hundredth. The bottleneck is not the scheduler, the reward signal, or the
   action library. It is that none of these agents can *see*: no object detection,
   no score reading, no map, no understanding of the brief beyond a keyword scan.

### 6.4 The honest negative result

Frame change is not reward. A screen that moves can be a wall bump, an animation,
or a menu transition, and a screen that is static can be a turn-based game waiting
for input. Both v2 (direct bandit on delta) and v4/v5 (Q-learning on delta plus
novelty) learned this the hard way, and they all converged to the same score.

A 12-bit luma descriptor is not perception. Two completely different game states
quantise to the same 12 bits routinely, so the Q-table aliases and the policy
cannot distinguish "in the menu" from "dead" from "mid-level". Increasing memory
(v5) does not fix aliasing; it only remembers aliased states longer.

The three lineage variants are therefore best read as **infrastructure
validations**, not as competitive entries: the NitroGen, Cradle/DreamerV3 and
Gamer recipes all fit inside the 200 ms grid on CPU, all pass the contract, and
all beat the sample — while scoring far below anything that perceives the screen.

### 6.5 Cost

Seven submissions across three days. Day one used all five slots to map the
space (sample, greedy, three recipes); day two used one for a perception
prototype (v6); day three used one for the cleaner perception test (v7). No run
errored and the two-pending cap was respected by an automated watcher rather
than by hand.

---

## 7. Discussion

Four things are now measured rather than assumed.

**Perception is the whole game.** Our scores span 0.001–0.023; the leaderboard
median is 0.314 and the leader is 0.588. Every architectural difference we tried —
k-NN over pixels, Q-learning over a descriptor, eligibility traces, memory — moved
the score by less than 0.01. What separates the top of that board from us is not
a better action scheduler. It is an agent that can read the screen: find the
player, find the target, read the score, recognise a menu. Until the agent can do
that, extra policy machinery is rearranging deck chairs.

**Latency is a first-class part of the policy.** A 300 ms decision does not just
cost 300 ms; it moves the reply to a later grid point and hands the game a free
turn. The sample is fast because it is trivial. Any model-based successor has to
budget its call against the 200 ms grid and prefer a stale-but-valid macro
action over a fresh-but-late one.

**The action space rewards programs, not clicks.** `sequence` with
`duration_ms: 0` is effectively "keep doing this until I say otherwise." An
agent that thinks in programs can spend its latency on perception; an agent that
thinks in single clicks cannot.

**Public tuning is the main overfitting risk.** The four sample games have
published briefs and references. It is easy to write four scripts and call it a
generalist. The private split is the point of the competition, and the public
notebooks that report a large gap between sample-game scores and transfer scores
are the warning. Our 0.023 is a public score; we expect it to move, and not
necessarily up.

---

## 8. Limitations

- All five agents are blind in the sense that matters: no object detection, no
  OCR, no map, no target. They act on global image statistics.
- The freeze detector uses exact JPEG equality; a game that re-renders a
  timestamp or a blinking cursor will never look frozen.
- The mouse sweep is blind. It does not aim at anything; it only guarantees that
  the pointer and the button are exercised.
- The control profile is a keyword classifier over English briefs. A brief that
  says "steer with A and D" but never says "mouse" will be treated as
  keyboard-first, which is correct, but a brief that says "click to move" will
  be treated as mouse-first even if holding the button is wrong.
- One episode per game, one submission per agent. The benchmark variance is
  unmeasured, so the 0.009 spread between our four agents is not a ranking.
- Per-game scores are not exposed by the Kaggle CLI, so we cannot say which game
  each agent won. The mean is all we have.

---

## 9. Future work

1. **Buy perception first.** A small object detector or a quantised VLM that
   reports "player here, target there, HUD value N" is the single change most
   likely to move the score. Everything else is downstream of it.
2. **Use a real reward.** The game's own state — score, health, level — is the
   signal to learn from, not frame differencing. The harness exposes it in the
   episode result; an agent that reads the HUD can construct it online.
3. **Then re-run the recipes.** NitroGen, Cradle and Gamer all assume a visual
   encoder. Give them one and the comparison becomes meaningful; today it is
   four schedulers arguing about a blank screen.
4. **Measure latency directly.** Log `wall_latency_s` and the frame a reply took
   effect at, and treat the distribution as part of the policy's cost.
5. **Keep the log.** Every submission gets a date, a change, and a settled
   score. The ladder is the judge; the log is the memory.

---

## Appendix A — Reproduction

```bash
# local correctness gate (no Chromium needed)
python challenge_2/tools/smoke_test.py challenge_2/agents/v1_generalist/agent.py

# package an agent as a Kaggle kernel folder
python challenge_2/tools/make_kernel.py \
  --agent challenge_2/agents/v1_generalist/agent.py \
  --slug gga-v1-generalist --title "GGA v1 generalist" \
  --out challenge_2/notebooks/gga-v1-generalist

# upload + Save & Run All (writes the placeholder parquet)
kaggle kernels push -p challenge_2/notebooks/gga-v1-generalist

# submit the finished version (spends one daily submission — ask first)
kaggle competitions submit -c generalist-gaming-agent \
  -k demonislive/gga-v1-generalist -v 1 -f submission.parquet -m "..."
```

## Appendix B — File map

| Path | What it is |
|---|---|
| `agents/sample_baseline/agent.py` | organisers' sample, verbatim |
| `agents/v1_generalist/agent.py` | control-inference scheduler (held) |
| `agents/v2_greedy/agent.py` | ε-greedy frame-change policy (submitted) |
| `agents/v3_nitrogen/agent.py` | vision→action k-NN (NitroGen-lite) |
| `agents/v4_vlm_rl/agent.py` | scene descriptor + tabular Q-learning (Cradle-lite) |
| `agents/v5_gamer/agent.py` | memory + reasoning + streaming Q(λ) (Gamer-lite) |
| `tools/make_kernel.py` | agent → submittable kernel folder |
| `tools/smoke_test.py` | harness-stubbed correctness gate |
| `tools/submit_queue.py` | respects the 2-pending cap; submits the queue |
| `notebooks/gga-sample-baseline/` | submitted baseline kernel |
| `notebooks/gga-v1-generalist/` | prepared, not submitted |
| `notebooks/gga-v2-greedy/` | submitted greedy kernel |
| `notebooks/gga-v3-nitrogen/` | submitted vision-action kernel |
| `notebooks/gga-v4-vlm-rl/` | submitted descriptor + RL kernel |
| `notebooks/gga-v5-gamer/` | submitted memory + streaming kernel |
| `docs/experiment-log.md` | dated submission log |
| `PLAN.md` | operational plan and constraints |

## References

1. GARC, *Generalist Gaming Agent*, Kaggle, 2026. <https://www.kaggle.com/competitions/generalist-gaming-agent>
2. Competition dataset, `gga/scoring.py` and `games.json` (organiser scoring and briefs).
3. `kaggle_evaluation/gga/gga_inference_server.py` (agent loading and the 200 ms grid contract).
4. MineDojo / NVIDIA, *NitroGen: An Open Foundation Model for Generalist Gaming Agents*, <https://github.com/MineDojo/NitroGen>.
5. BAAI-Agents, *Cradle: Empowering Foundation Agents Towards General Computer Control*, <https://github.com/BAAI-Agents/Cradle>; Danijar Hafner et al., *DreamerV3*, <https://github.com/danijar/dreamerv3>.
6. RainBowLuoCS, *Gamer: A Generalist Vision-Language-Action Foundation Model for Long-Horizon Real-Time Game Agents*, <https://github.com/RainBowLuoCS/Gamer>.
