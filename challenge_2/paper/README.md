# Six Blind Agents and One That Looks — paper source

arXiv preprint accompanying Challenge 2 of this repository. It reports six
submissions to the Kaggle *Generalist Gaming Agent* benchmark, including the
organisers' sample, four shrunk research recipes, and one perception-first
agent.

> **Read this before submitting it anywhere.** The LaTeX file was drafted with
> AI assistance. That is disclosed inside the paper (§ *Disclosure of AI
> assistance*) and must stay disclosed. Rewrite the prose in your own voice,
> verify every number against the live leaderboard, and keep the disclosure.
> Do not present AI-written text as human-written; do not list an AI as an
> author.

## Files

| File | What it is |
|---|---|
| `main.tex` | the paper (single file, no external `.bib`) |
| `main.pdf` | compiled 9-page preprint |
| `make_figures.py` | regenerates the three figures from measured data |
| `latency.json` | output of `../tools/bench_latency.py` |
| `figures/*.pdf` | vector figures used by LaTeX |
| `figures/*.png` | 200 dpi previews for the repo and slides |

## Build

```bash
# option A: tectonic (self-contained, downloads packages on demand)
tectonic main.tex

# option B: a normal TeX installation
pdflatex main.tex && pdflatex main.tex
```

Two passes are needed for references if you use `pdflatex`; `tectonic` handles
that itself.

## Regenerate the numbers

```bash
# decision latency for every agent -> latency.json
python challenge_2/tools/bench_latency.py

# figures from latency.json + the leaderboard aggregates hard-coded at the top
python challenge_2/paper/make_figures.py
```

The leaderboard constants at the top of `make_figures.py`
(`MEDIAN`, `Q1`, `Q3`, `P90`, `LEADER`, `TEAMS`, `OUR_RANK`) are aggregates
computed from `kaggle competitions leaderboard -c generalist-gaming-agent
--download`. No team rows are stored in this repository.

## Before you publish

- [ ] Replace `pending` in Table 3 and Figure 1 with the settled v6 score, and
      update `SCORES`/`PENDING` in `make_figures.py`.
- [ ] Re-run `bench_latency.py` and `make_figures.py` after any agent change.
- [ ] Recompute the leaderboard aggregates; team counts move daily.
- [ ] Read every sentence and make the framing yours.
- [ ] Keep the AI-assistance disclosure, and add an acknowledgement for anyone
      who reviews it.
- [ ] Set the affiliation and contact line to what you want public.

## arXiv submission

1. Create the archive from the source only:
   ```bash
   cd challenge_2/paper
   zip -r arxiv.zip main.tex figures/*.pdf
   ```
2. Category: `cs.AI` (cross-list `cs.LG` if you want).
3. Licence: CC BY 4.0 is the usual choice for a preprint.
4. Paste the abstract from `main.tex`; arXiv strips LaTeX, so check the rendered
   preview.
5. Add the disclosure line to the "Comments" field if you want it visible
   without opening the PDF, e.g.
   `9 pages, 3 figures. Writing assistance from an AI assistant; all experiments and claims verified by the author.`
6. arXiv moderation takes 1–2 business days for a first submission.

## Claims audit

Every quantitative claim in the paper maps to a source:

| Claim | Source |
|---|---|
| scores 0.001 / 0.014 / 0.018 / 0.019 / 0.023 | `kaggle competitions submissions` |
| rank 2,096 / 2,239, median 0.314, p25 0.093, p75 0.365, p90 0.388, leader 0.588 | leaderboard download, aggregates only |
| 1,614 teams above 0.1 | same |
| 6.5th percentile | `sum(score <= 0.023) / n` |
| latency 0.00–5.67 ms | `tools/bench_latency.py` |
| aim error 1.7 px, scroll sign correct | `tools/perception_test.py` |
| two-pending cap, `FAILED_PRECONDITION` | observed Kaggle API response |

If a number is not in this table, it should not be in the paper.
