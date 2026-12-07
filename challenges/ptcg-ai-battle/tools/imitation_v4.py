"""Compare v4's decisions against the top Lucario pilot on identical states."""
import glob
import importlib.util
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = sys.argv[1] if len(sys.argv) > 1 else "work_v4"
sys.path.insert(0, os.path.join(ROOT, AGENT))

spec = importlib.util.spec_from_file_location("agent_mod", os.path.join(ROOT, AGENT, "main.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

with open(os.path.join(ROOT, AGENT, "deck.csv")) as f:
    OUR_DECK = [int(x) for x in f.read().splitlines() if x.strip()]

files = [f for f in glob.glob(os.path.join(ROOT, "replay-analysis", "*.json")) if not f.endswith("decks.json")]

agree = total = 0
by_ctx = defaultdict(lambda: [0, 0])
by_type = defaultdict(lambda: [0, 0])
examples = defaultdict(list)

ctx_name = {int(c): c.name for c in mod.SelectContext}
type_name = {int(t): t.name for t in mod.OptionType}
CARD = {c.cardId: c.name for c in mod.all_card_data()}


def describe(sel, idx):
    try:
        o = sel["option"][idx]
    except Exception:
        return "?"
    parts = [type_name.get(int(o.get("type")), str(o.get("type")))]
    for k in ("area", "index", "inPlayArea", "inPlayIndex", "playerIndex", "attackId"):
        if o.get(k) is not None:
            parts.append(f"{k}={o[k]}")
    return " ".join(parts)


for f in files:
    d = json.load(open(f, encoding="utf-8"))
    if not isinstance(d, dict) or "steps" not in d:
        continue
    steps = d["steps"]
    seats = []
    for j in range(2):
        act = None
        for st in steps[:6]:
            a = st[j].get("action") or []
            if len(a) == 60:
                act = a
                break
        seats.append(act)
    luc_seat = None
    for j in range(2):
        if seats[j] is not None and sorted(seats[j]) == sorted(OUR_DECK):
            luc_seat = j
            break
    if luc_seat is None:
        continue
    for i in range(len(steps) - 1):
        obs = steps[i][luc_seat].get("observation") or {}
        sel = obs.get("select")
        cur = obs.get("current")
        if not sel or not cur or cur.get("yourIndex") != luc_seat:
            continue
        rec = steps[i + 1][luc_seat].get("action") or []
        if not rec or not isinstance(rec[0], int):
            continue
        if rec[0] >= len(sel["option"]):
            continue
        try:
            mine = mod.agent(obs)
        except Exception:
            mine = []
        total += 1
        ok = sorted(map(str, rec)) == sorted(map(str, mine))
        agree += ok
        ctx = int(sel.get("context"))
        by_ctx[ctx][0] += ok
        by_ctx[ctx][1] += 1
        t = int(sel["option"][rec[0]]["type"])
        by_type[(ctx, t)][0] += ok
        by_type[(ctx, t)][1] += 1
        if not ok and len(examples[(ctx, t)]) < 6:
            examples[(ctx, t)].append(
                f"  teacher={describe(sel, rec[0])} | mine={[describe(sel, m) for m in mine[:3]]}"
            )

print(f"agreement: {agree}/{total} = {agree / max(1, total):.3f}\n")
print("by context:")
for ctx, (a, n) in sorted(by_ctx.items(), key=lambda kv: -kv[1][1]):
    print(f"  {ctx:3} {ctx_name.get(ctx, '?'):32} {a:4}/{n:4} = {a / n:.2f}")

print("\nworst (ctx, type) with n>=15:")
rows = [(a / n, a, n, k) for k, (a, n) in by_type.items() if n >= 15]
for r in sorted(rows)[:18]:
    ctx, t = r[3]
    print(f"  {ctx_name.get(ctx,'?'):30} {type_name.get(t,'?'):16} {r[1]}/{r[2]} = {r[0]:.2f}")
    for ex in examples.get(r[3], [])[:3]:
        print(ex)
