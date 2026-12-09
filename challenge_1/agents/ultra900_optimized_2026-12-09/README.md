# ultra900 — public PPO baseline, optimized build (NOT our policy)

Submitted 2026-12-09 · ref **59600458** · variant `newcard_extended` · **peaked 1152.6 (rank 42 / 1003), settling around 924**

> This is a **reproduced public baseline**, kept on the board as a labelled reference point.
> The policy is not ours. Attribution is in the bundle (`THIRD_PARTY_NOTICES.txt`, `LICENSE`)
> and in every table on the site.

## Provenance, step by step

| Step | Who | What |
|---|---|---|
| 1. Model | **Dipam Chakraborty / Team Unown Gradiant** — MIT | Self-play PPO token-transformer checkpoint, commit `a176778d99da74a44b495bf19299b4795faf12f2` |
| 2. Port | **Cristobal Tudela** — MIT | Playground-compatible port, `cristobaltudela/ptcg-playground-public-baseline` |
| 3. Fixes + new cards | **Akmal Xodarev / busyaprime** | BO3 seat fix, R2 new-card embeddings ("LB 1132.4") |
| 4. Public notebook | **matterhorn3838** ("Dark Energy Hydra", **1015 · rank 119**) | <https://www.kaggle.com/code/matterhorn3838/pokemon-challenge-ultra-900> — evaluation arena, variant builder, packaging |
| 5. Optimized notebook | **us, with Claude** | "Engineering changes v3", harness-only: parallel BO3 arena, lazy fallback-log reads, memoryview byte patching, vectorized Wilson intervals, bounded BFS file discovery, `compresslevel=1` packaging |
| 6. Build + submit | **us** | Pushed the optimized notebook as a private kernel with the competition input + baseline dataset, downloaded the produced 21.9 MB bundle, submitted it |

The optimized notebook states the rule explicitly: *model, deck and match semantics unchanged* — the
optimization is in validation and packaging, not in the player. We kept that boundary.

## What we ran

* Builder: [`tools/kaggle_variant.py`](../../tools/kaggle_variant.py) — copies the notebook, sets
  `SELECTED`, writes `kernel-metadata.json` (competition + baseline dataset), pushes.
* Kernel: <https://www.kaggle.com/code/demonislive/ptcg-ultra900-bundle> (private)
* Bundle: **21.9 MB** — `main.py` + `deck.csv` + `cg/` + `model.pt` + `ptcg/` + `data/` + CSV + notices.

## Build verification (kernel log)

```
Original checkpoint and public expansion verified by SHA256 (1.8s).
Selected main SHA256: 578598cc08e8394218e7534f04ff6585db1d48a24893e2836f4bbf0f939fed63
newcard_extended {'ready': True, 'entry': 'agent', 'load_s': 4.31}
previous_rule    {'ready': True, 'entry': 'agent', 'load_s': 0.006}
Both player seats passed BO3 preflight; no hidden fallback errors.
Notebook submission bundle ready: 21944721 bytes
```

Preflight: 2–0 in both seat orders vs the previous rule agent, `fallback_errors = [0, 0]`,
max decision 133 ms, 5.4 s total think time for 83 decisions.

## Ladder result

| Ref | Score | Rank |
|---|---|---|
| 59600458 | **600 seed → 1064.1 → 1152.6 → 923.7** | best **42 / 1003**, now ~248 |

The rating is still moving; read the peak as an upper bound, not a settled result.
It is still above the public notebook's own 1015 on the same policy family.

## Can it be made better? What we tried

| Attempt | Result |
|---|---|
| Enable the bundle's own `ptcg/rl/search_agent.py` (`SearchCfg`: turn mode, depth 2, top-3, 2 determinizations, value-head leaves, `gate_gap=0.35`, `margin=0.02`) | **29–31** vs the shipped policy over 60 games — no gain, 4× slower (83 ms/decision, 5.7 s worst case). The author ships `cfg=None` deliberately. |
| Value-head rerank appendix from the public "search_tuned" build | Temperature scaling does not change the argmax; only a ±0.06–0.08 tactical bonus can flip a near-tie. Effectively a no-op, which is why the optimized build dropped it. |
| Deck swap (shipped Ogerpon deck vs our Dragapult list vs Lucario / Iono / Abomasnow lists) | 40-game matrix: Lucario list 0.692 average (0.650 vs Iono) vs shipped 0.575 (0.275 vs Iono). Under 100-game confirmation. |
| Force "go second" or let the model choose the `IS_FIRST` answer | 0.350 / 0.367 vs 0.350 for the shipped "go first" over 60 games each — no signal. |

**Measurement caveat:** local comparisons of this agent are noisy (the same build measured 0.275,
0.35 and 0.55 against Iono in three runs). The cause and the fixed harness are written up in
[`reports/measurement.md`](../../reports/measurement.md). We only trust ≥100-game paired runs now.

## Code fixes carried into the next build (`v2`)

Neither changes the policy, both remove a way to lose for free:

1. **UTF-8 everywhere.** `ptcg/effects.py` and two reads in `ptcg/rl/search_agent.py` opened files
   with the platform default encoding. `lingering_effects.json` contains non-ASCII, so on any
   non-UTF-8 locale (Windows) the import path raised `UnicodeDecodeError` and the agent fell back to
   its legal-random answer. All reads are now `encoding="utf-8"`.
2. **The panic valve no longer plays at random.** Below 30 s of overage the wrapper used to answer
   with `_legal_random(sel)`. It now plays the normal policy with a zero search budget, keeping only
   the reject-recovery path for genuine rejection loops. Strictly better when the clock is tight.

**Measurement bug found on the way:** the agent resets its overage-clock estimate only on the
episode-opening deck request (`select is None`). The local engine never sends that request, so in a
single long process the estimate decayed into panic mode and the agent degraded to random moves —
an 80-game matrix read 0.025 vs Iono when the truth was ~0.55. `tools/local_match.py` now sends the
deck request before every game. Any older ultra900 number measured in long local batches should be
discarded.

## Files

* `package_manifest.json` — selected variant, `main_sha256`, `model_sha256`, upstream commit
* `preflight.json` — both-seat BO3 preflight rows
* `kernel-metadata.json` — exact kernel configuration used to rebuild it

The 21.9 MB `submission.tar.gz` is not committed (binary, rebuildable in ~40 s on Kaggle).
