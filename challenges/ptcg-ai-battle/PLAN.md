# PTCG AI Battle Challenge — Plan, Findings & Roadmap

Last updated: 2026-12-07
Owner: demonislive
Workspace: `C:\Users\avdh\ptcg-challenge`

---

## 1. Objective

Compete in the Kaggle **The Pokémon Company – PTCG AI Battle Challenge Playground**.

- Simulation track: submit a `.tar.gz` containing `main.py`, `deck.csv` (60 card IDs) and `cg/`.
- Agents play full Pokémon TCG games on the official `cabt` engine; rating is an Elo-style ladder.
- Two active submissions allowed; daily submission limit: 5 per team.
- The final score is the **best** of the active submissions, so independent rating draws are useful.
- Deadline: 2027-01-08.

### Scoring reality

- Early ladder scores swing wildly (e.g. 669 → 405 in a few hours). **Judge by settled scores**, not the first reading.
- Only the game result matters; margin of victory does not.
- Local self-play is a weak predictor of ladder performance. It is a regression catcher, not an oracle.

---

## 2. Current state (end of 2026-12-07 work)

| Submission | Agent | Settled score | Notes |
|---|---|---:|---|
| 59423603 | v4 Mega Lucario | 405.9 | previous best |
| 59424005 | v4m | 396.8 | promote-ready variant |
| — | v1 Bellibolt | 276.5 | retired |
| — | v2/v3 | 244.9 / 290.1 | retired |

Leaderboard context: ~987 teams, median ~687, top ~1558. Our rank was **752** at 405.9.

> **Correction (2026-12-07):** the current **659.3** leaderboard score is the **official Iono sample**,
> not our code. The official samples are now kept as the target to beat; our own policy is v4/v4m (~405).

---

## 3. What we learned from 45 of our own ladder replays

Downloaded with:

```
kaggle competitions episodes <submission_id>
kaggle competitions replay <episode_id> -p replays_analysis
```

Our v4 win rate over those 45 games: **22W–23L (49%)**.

### Opponent archetypes and results

- Mega Abomasnow / Kyogre (water): many games, roughly even.
- Dragapult ex: roughly even / slightly behind.
- **Crustle + Mega Kangaskhan: 1–5 (worst matchup).**
- Mega Lucario mirror: roughly even.
- Alakazam: winning.
- Ogerpon toolbox: behind.

### Root causes found

1. **Crustle "Mysterious Rock Inn"** prevents *all* damage from opponent Pokémon `{ex}`.
   Mega Lucario is `megaEx`, so our only real attacker deals **0** to Crustle.
   The agent did not know this and kept trying to fight the wall, then decked out in long games.
2. **Solrock "Cosmic Beam"** does nothing without Lunatone on the bench, but our damage model counted 70.
   This corrupted attack choice, switch decisions and Boss target evaluation.
3. **Boss's Orders** was evaluated using every attacker on our board, but only the Active Pokémon can attack.
4. **Retreat** was almost never used, while top pilots retreat regularly.
5. **Dudunsparce "Run Away Draw"** shuffles itself (and attached cards) into the deck. Using it as the only Active/bench Pokémon can lose the game; our policy used it unconditionally.
6. **Attack selection** did not prefer the cheapest KO; it over-used Mega Brave (270, locks next turn) instead of Aura Jab (130, recycles energy) when Aura Jab already KOs.

### Useful card facts (from the engine card data + skills)

- Mega Lucario ex: 340 HP, `Aura Jab` [F] 130 + attach up to 3 F energy from discard to bench;
  `Mega Brave` [F][F] 270 but cannot use it next turn.
- Crustle (345): 150 HP, `Superb Scissors` [G][C][C] 120; ability blocks all damage from `{ex}`.
- Solrock (676): 110 HP, `Cosmic Beam` [F] 70, **does nothing without Lunatone on bench**.
- Dudunsparce (66): `Run Away Draw` draw 3, then shuffle itself and attached cards into deck.
- Lunatone (675): `Lunar Cycle` discard a Basic F energy to draw 3, requires Solrock in play.
- Dragapult ex (121): 320 HP, `Phantom Dive` [R][P] 200 to Active + 6 damage counters on the opponent's bench.
  This is a multi-prize win condition.
- Fezandipiti ex (140): `Cruel Arrow` 100 to any Pokémon; appears in ~17/45 opponent decks.
- Mega Abomasnow ex (723): 350 HP, `Frost Barrier` 200 and -30 damage next turn; water engine is strong.
- Mega Kangaskhan ex (756): 300 HP, `Rapid-Fire Combo` 200 + coin flips; draws 2 while Active.

---

## 4. The major discovery: official sample agents and Dragapult

Public Kaggle notebooks by `kiyotah` publish official rule-based sample agents:

- `kiyotah/a-sample-rule-based-agent-mega-lucario-ex-deck`
- `kiyotah/a-sample-rule-based-agent-dragapult-ex-deck`
- `kiyotah/a-sample-rule-based-agent-mega-abomasnow-ex-deck`
- `kiyotah/a-sample-rule-based-agent-iono-s-deck`

They are packaged with the competition engine and are far more complete than our hand-written v4 policy.
The public **"Phantom Dive or Go Home"** notebook (`skarin/...`) repackages the official Dragapult agent
and reported a public score of **789.9**.

### Local head-to-head (ctypes harness, 200 games, 0 fails)

- Dragapult official sample **beat v4 134–66 = 67%**.
- Official Lucario sample beat v4 **68%**, but decked itself out in 17/120 games (~14%).
- Dragapult decision time: ~0.28 ms/decision, max 8 ms. Fast enough for the 600 s budget.

### Local meta gauntlet (60–80 games per cell, opponent piloted by v4 policy)

| Agent | Crustle | Abomasnow | Ogerpon | Alakazam | Lucario |
|---|---:|---:|---:|---:|---:|
| **Dragapult (official)** | **0.62** | **0.94** | **0.91** | 0.95 | 0.60 |
| v4 (current) | 0.35 | 0.82 | 0.70 | 0.97 | 0.61 |

Caveat: the ctypes harness can mispredict some matchups (community reports say the Crustle cell is
especially sensitive), so validation should be repeated in the official `cabt` env on Kaggle.
Still, Dragapult is better in every cell except Alakazam (noise), and the margin on the bad matchups
(Crustle, Ogerpon) is large.

### Why Dragapult is the pick

- It explicitly handles damage-immunity IDs (including Crustle 345) and no-counter effects.
- It treats Phantom Dive's bench counters as a multi-prize plan.
- It counts prizes correctly (megaEx = 3, ex = 2, Legacy Energy / Lillie's Pearl modifiers).
- It is the official sample pilot, so it is well tested on the engine.
- Dragapult is one of the strongest archetypes in the format (community reports ~47% deck share in
  some events, ~54% win rate), and it beats or splits the top decks.

---

## 5. Agent architecture (how it works)

### Submission contract

```
agent(obs_dict) -> list[int]
  * first call (select is None) -> 60-card deck list
  * otherwise -> option indices in [minCount, maxCount], no duplicates
```

The engine gives the agent a list of legal options each decision. Agents score options and return
the best legal subset. There is no fixed action space, so a rule-based scorer is a natural fit.

### v4 (our hand-written policy)

`Policy(obs)` builds a board snapshot and scores every option by context:
setup, play, attach, evolve, ability, retreat, attack, and card-selection contexts (discard, search,
gust, damage counters, etc.). It is readable and easy to patch, but it is Lucario-specific and had the
bugs listed in section 3.

### Official Dragapult sample

A larger, deck-specific scorer with:
- explicit immunity tables (`no_damage_dex`, `no_damage_counter`),
- prize-count and target-value functions,
- attack plans A/B with bench-damage counter allocation,
- card-count tracking from the deck list + visible zones,
- `pre_turn_log` / `current_turn_log` tracking for item locks and KOs,
- Budew item-lock awareness, Fezandipiti/Latias/Meowth utility scoring,
- go-second preference.

This is the current best candidate.

---

## 6. Roadmap to rank 500 and beyond

### Phase 0 — Validation on Kaggle compute (no submission quota)

- Private dataset: `demonislive/ptcg-agent-eval-set` (agent `main.py` + `deck.csv` only).
- All-in-one validation kernel: `demonislive/ptcg-agent-eval`.
- Four per-agent notebooks (private, one per official sample agent):
  - `demonislive/ptcg-eval-dragapult`
  - `demonislive/ptcg-eval-lucario`
  - `demonislive/ptcg-eval-abomasnow`
  - `demonislive/ptcg-eval-iono`
- One combined notebook with all four agents, a meta matrix and a round-robin:
  - `demonislive/ptcg-eval-all-four`
- Each runs its agent against v4 and the meta opponents (Crustle, Abomasnow, Ogerpon,
  Alakazam, Lucario) on the official engine.
- Record win rates and error counts in `docs/experiment-log.md`.

**Gate:** only proceed to a submission if Dragapult is ≥55% vs v4 and has no crash/illegal-action rate.

### Phase 1 — First submission (needs explicit approval)

- Package Dragapult: `main.py`, `deck.csv`, `cg/` (all platform libs), tar.gz ≤197.7 MiB.
- Submit **one** slot. Keep v4 in the second slot as the settled anchor (405.9).
- Do not judge the score for several hours; wait for it to settle.

### Phase 2 — Second slot and variants

Once Dragapult settles:

- If Dragapult > v4: replace the second slot with a Dragapult variant (two independent draws, max()).
- If Dragapult < v4: keep v4 and investigate the gap with ladder replays.
- Candidate variants (one variable at a time):
  1. official Dragapult (control),
  2. go-first vs go-second opening,
  3. Fezandipiti over-prioritization fix (known issue from community divergence analysis),
  4. Crustle plan: prefer non-ex attackers / bench-counter plan / Boss gust,
  5. Budew item-lock timing,
  6. deck consistency tweaks only after the pilot is stable.

### Phase 3 — Iterate on real ladder replays

For every new submission:

1. Download its episodes and replays.
2. Classify losses by cause (prize-out, board wipe, deck-out, timeout/illegal).
3. Compare the pilot's actions against top pilots on the same states.
4. Make one targeted change, validate, then submit.

### Phase 4 — Beyond 500

- Watch the meta share from the latest episodes; adjust the deck only when a counter-archetype crosses
  a meaningful share.
- Consider a second archetype for slot diversity only if it is locally ≥50% vs the field.
- Keep a written experiment log so results are comparable across days.

---

## 7. Submission policy / guardrails

- **Do not submit until the user approves.**
- **Do not update GitHub until we reach rank 500.**
- Maximum 5 competition submissions per day.
- Never run long simulations on the user's PC; use Kaggle compute for validation.
- Keep at least one settled anchor submission while testing.
- Every submission must be packaged with `main.py`, `deck.csv`, `cg/` at archive root.
- Record submission ref, description, and settled score.

---

## 8. GitHub plan (hold until rank 500)

When we reach rank 500, publish a clean, reproducible repo:

```
ptcg-ai-battle/
  README.md                 # results, approach, how to reproduce
  PLAN.md                   # this roadmap
  agents/
    dragapult/              # main.py + deck.csv (no engine binaries)
    lucario-v4/
  tools/
    local_match.py          # in-process cabt harness
    fetch_replays.py        # download our ladder episodes
    analyze_ladder.py       # loss-cause / archetype analysis
    imitation_v4.py         # compare policy to top pilots
  notebooks/
    validation.ipynb        # Kaggle validation kernel
  docs/
    findings.md             # meta notes, card interactions, bug log
    experiment-log.md       # every submission and its settled score
  LICENSE                   # our code only; engine/card data excluded
```

Rules for the repo:

- **Never commit** `cg/` binaries, `cg.dll`, `libcg.*`, card CSVs/PDFs, or competition data.
  They are competition-use-only and may not be redistributed.
- Include only our `main.py`, `deck.csv`, tooling and write-up.
- Document the engine acquisition step (each user downloads their own competition data).
- Keep the experiment log honest, including failed variants and deck-outs.

---

## 9. Open questions / next experiments

1. Does Dragapult hold up in the official `cabt` env (not just ctypes)?
2. What is its current-ladder win rate vs Crustle and Mega Abomasnow?
3. Does the official Dragapult deck need a tech card for the current Crustle/Kangaskhan builds?
4. Can the official Lucario pilot's 14% deck-out rate be fixed cheaply (raise draw thresholds)?
5. Which of the 5 daily submissions should be spent on variants vs rerolls?

---

## 10. Key files

- `work_v4/` — v4 Lucario agent (current settled anchor).
- `work_dp/` — official Dragapult agent (local copy, deck path patched).
- `work_luc_official/` — official Lucario sample (deck path patched).
- `work_opp_*/` — meta opponent dirs built from our ladder replays.
- `replays_analysis/` — 45 of our v4 ladder replays.
- `opp_decks/` — distinct opponent decklists extracted from those replays.
- `tools/` — harnesses, replay download/analysis, gauntlet, imitation eval.
- `downloads/official_*`, `downloads/phantom*` — pulled public notebooks and packaged submissions.
