import difflib
import os

ROOT = r"C:\Users\avdh\challenges\challenges\ptcg-ai-battle"
base = os.path.join(ROOT, "benchmarks", "official", "dp", "main.py")
ours = os.path.join(ROOT, "agents", "dp_v1", "main.py")
diff_path = os.path.join(ROOT, "reports", "dp_v1.diff")
md_path = os.path.join(ROOT, "reports", "dp_v1.md")

a = open(base, encoding="utf-8").read().splitlines()
b = open(ours, encoding="utf-8").read().splitlines()
diff = "\n".join(
    difflib.unified_diff(a, b, fromfile="benchmarks/official/dp/main.py", tofile="agents/dp_v1/main.py", lineterm="")
)
open(diff_path, "w", encoding="utf-8").write(diff + "\n")

md = """# dp_v1 — our Dragapult variant

Base: the official Dragapult sample (`benchmarks/official/dp/main.py`, Apache-2.0).
Status: **unsubmitted**. Compiles clean; needs Kaggle validation before any submission.

## Changes (Batch 1 + Batch 2)

| Area | Was | Now | Why |
|---|---:|---:|---|
| Fezandipiti after a KO | 50000 | **15000** | stop over-prioritizing Fez; play the line/items first |
| Fezandipiti play | 53000 | **35000** | same |
| Dreepy play | 51000 | **54000** | set up Dreepy → Drakloak → Dragapult earlier |
| Energy on Dragapult | +150/+250 | **+25000 when <2 energy** | power the main attacker |
| Dreepy evolve | 30000 | **30000 (kept)** | raising it regresses attach-vs-evolve |
| `no_draw` deck guard | `<= 8` | **`<= 12`** | stop deck-outs earlier |
| Lillie | always 45000 | **guard at deck <= 10** | Lillie draws; don't deck out |
| Rare Candy (hand) | ignored item lock | **checks `no_item`** | Budew item lock |
| Rare Candy (play) | ignored item lock | **checks `no_item`** | same |

Every change is marked with `# [OURS]` in `agents/dp_v1/main.py`.
The exact diff is in [`dp_v1.diff`](dp_v1.diff).

## Not changed yet (Batch 3)

- Boss's Orders scoring when `plan_b.counter` is non-empty (Crustle / bench-counter plan).
- Attack scoring by effective damage/KO instead of `attackId`.
- Deck list.

## Validation plan

1. Run `dp_v1` vs the official Dragapult sample on Kaggle compute (100+ games).
2. Run `dp_v1` vs Crustle, Abomasnow, Ogerpon, Alakazam, Lucario (80+ each).
3. Only then consider a submission.
"""
open(md_path, "w", encoding="utf-8").write(md)
print("wrote", diff_path, "and", md_path)
print(diff[:1500])
