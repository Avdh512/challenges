# ultra900 — public PPO baseline (NOT our code)

Submitted 2026-12-09 · ref **59600458** · variant `newcard_extended`

> This is a **reproduced public baseline**, kept on the board as a labelled reference point.
> None of the policy is ours. Attribution is in the bundle itself (`THIRD_PARTY_NOTICES.txt`,
> `LICENSE`) and in every table on the site.

## Upstream

| Piece | Author / licence |
|---|---|
| Self-play PPO token-transformer checkpoint | Dipam Chakraborty / Team Unown Gradiant — MIT, commit `a176778d99da74a44b495bf19299b4795faf12f2` |
| Playground-compatible port (dataset) | Cristobal Tudela — MIT, `cristobaltudela/ptcg-playground-public-baseline` |
| BO3 seat fix + R2 new-card embeddings | Akmal Xodarev / busyaprime |

The author's own leaderboard position with this family: **1015.0, rank 119 / 1001**.

## What we ran

The **optimized** notebook (`pokemon-challenge-ultra-900-optimized.ipynb`, "engineering changes v3",
harness-only changes over the original). We pushed it to our account with the competition input plus
the public baseline dataset, and downloaded the produced bundle.

* Kernel: <https://www.kaggle.com/code/demonislive/ptcg-ultra900-bundle> (private)
* Builder: [`tools/kaggle_variant.py`](../../tools/kaggle_variant.py) — copies the notebook, sets
  `SELECTED`, writes `kernel-metadata.json` (competition + baseline dataset), pushes.
* Bundle: **21.9 MB**, `main.py` + `deck.csv` + `cg/` + `model.pt` + `ptcg/` + `data/` + CSV + notices.

## Build verification (from the kernel log)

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

`package_manifest.json` records the selected variant, both hashes and the upstream commit.

## Why it is on the board

The gap between our rule agent (~500 settled) and the field's learned policies (~1000) is not weight
tuning. This bundle makes that visible and measurable on the same ladder, instead of only on paper.

## Files

* `package_manifest.json` — selected variant, `main_sha256`, `model_sha256`, upstream commit
* `preflight.json` — both-seat BO3 preflight rows (wins, think time, fallback errors)
* `kernel-metadata.json` — exact kernel configuration used to rebuild it

The 21.9 MB `submission.tar.gz` is not committed (binary, rebuildable in ~40 s on Kaggle).
