# v5 — crash-free rule core + staged engine lookahead

Submitted 2026-12-09 · ref **59600446** · deck: Dragapult ex (60 cards, unchanged)

`main.py` is the defensive testrun_9 core plus the fixes below. The lookahead code is present
but **disabled by default**; set `PTCG_SEARCH=1` to turn it on.

## The bug that was eating turns

At a manual energy attach the engine asks `ATTACH_FROM` ("which Pokémon gets the card?") and
leaves `SelectData.contextCard = None` — that field is only populated for `ACTIVATE`. The scorer
therefore ran with card id `0`:

```python
attach_score(context_card_id, card, ...)   # context_card_id == 0
...
if card_table[attach_id].cardType == CardType.TOOL:   # KeyError: 0
```

The exception escaped the policy and the decision was lost. Identical code shipped in
`testrun_3`, `testrun_7` and `testrun_9`.

v5 remembers the card id when it picks the `ATTACH` option and reuses it at `ATTACH_FROM`:

```python
elif o.type == OptionType.ATTACH:
    PENDING_ATTACH = card.id          # next decision is ATTACH_FROM
...
elif context == SelectContext.ATTACH_FROM:
    score = attach_score(context_card_id or PENDING_ATTACH, card, ...)
```

## Other changes

1. `card_info()` helper — every `card_table[...]` lookup is now `.get()`, unknown/new ids return `None`.
2. `agent()` wraps `_policy()`; on any exception it returns a legal action (`_safe_action`) and
   increments `STATS["errors"]`, instead of raising.
3. `_legal_action()` clamps the answer to `minCount..maxCount`, `len(option)`, no duplicates.
4. Attack choice scores by real damage from `all_attack()` instead of `score = o.attackId`.
5. Telemetry counters: `calls`, `errors`, `attach_unknown`, `search_*`, `rollouts`.

## Lookahead (staged, off)

* `search_begin / search_step / search_end` from `cg.api` fork the live game with perfect information.
* Determinization: own deck/prizes from `card_counts`; opponent from the best-matching archetype
  (Dreepy / Dwebble / Snover / Ogerpon / Riolu / Abra) minus cards already shown.
* Every candidate action is forked and played to the end by the same policy for both players.
* Value: ±10000 terminal, else 300 × prize swing + board HP/energy + hand, deck-out penalty.
* Budget: 420 ms per searched move, 3.2 s per game, 8 searched decisions per game,
  scaled down when `remainingOverageTime` is low.

Measured on the local engine, seat-swapped, vs testrun_3:

| build | W–L | aborts | ms / decision |
|---|---:|---:|---:|
| v5 + lookahead | 3–17 | 0 | 18.6 |
| **v5 (shipped)** | **22–18** | **0** | **0.28** |

The rollouts disagree with reality often enough that the overrides lose games, so the shipped
default is `PTCG_SEARCH=0`. The code stays for the next iteration (better value, more samples,
move ordering, deeper budget).

## Files

* `main.py` — agent (submission entry point `agent(obs_dict)`)
* `deck.csv` — 60 cards

## Reproduce

```bash
python tools/local_match.py --agent work_v5 --games 40 --opponent work_testrun_3
PTCG_SEARCH=1 python tools/local_match.py --agent work_v5 --games 20 --opponent work_testrun_3
python tools/package.py work_v5 submission_v5.tar.gz
```
