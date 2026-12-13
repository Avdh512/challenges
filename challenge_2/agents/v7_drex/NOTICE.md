# v7 Drex — provenance and changes

## Source

The base is the organisers' Kaggle starter
`martynaplomecka/gga-starter-drex-max-decision-model` (Drex Max decision model,
version published 2026-11-18). Its `Agent`, the 255-way option table, the
`QUESTION` schema and the `DecisionModel.predict` call are kept; the weights are
**not** redistributed here and are read at scoring time from the public
`nace-ai/drex-max` model (`transformers/v1`), which the kernel attaches as a
`model_source`.

No code from the Qwen coach notebooks (`ozertuu/gga-agent-0-429`,
`kindasomethin/gga-0-415-...`, `huikang/gga-public-solver`) is copied. Their
published findings are credited where they informed an edit:

- turn mode / one tap per move — `kindasomethin`, `kozykappa`;
- a deterministic start step — `ozertuu`, `nihilisticneuralnet`;
- the reply-latency measurement — `ozertuu` (0.825 at 0 s, 0.259 at 0.4 s,
  0.118 at 1.25 s on a scripted `off_line`);
- the "never idle" reward principle — the competition's scoring description.

## Edits

| # | Edit | Why |
|---|---|---|
| 1 | Reply pacing 1.25 s → 0.2 s | One action-grid slot instead of six; the latency study says most of a real-time score is lost by 1.25 s. |
| 2 | Turn mode from the brief | A held key usually moves once in a grid game, then pins the key down. Holds become taps. |
| 3 | Deterministic start step | Space → Enter → centre click before the model is asked; title cards are cheap and the model should not guess at them. |
| 4 | Static-screen recovery | Ten unchanged turns release inputs, then tap Space, Enter and the brightest blob. |
| 5 | No-idle bias | A second consecutive `wait` on a moving screen is overruled by the best non-wait option. |
| 6 | Mouse-fire mapping | In aim/fire briefs a click cell becomes pointer + held left button, and held movement keeps firing at the last point. |
| 7 | Graceful fallback | Missing weights or a failed `predict` falls back to a compact v5-style policy; `step()` never raises. |

## Local checks

```
python challenge_2/tools/smoke_test.py  challenge_2/agents/v7_drex/agent.py
python challenge_2/tools/drex_test.py   challenge_2/agents/v7_drex/agent.py
python challenge_2/tools/bench_latency.py
```

`smoke_test` covers the fallback contract; `drex_test` covers the 255-option
table, turn tap, mouse fire, no-idle bias and the quiet-screen wait.

## Licence

Our edits are MIT, like the rest of the repository. The starter and the
competition data remain under Kaggle's competition terms; this directory ships
only the adapter, not the weights.
