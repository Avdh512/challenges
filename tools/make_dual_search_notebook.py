import json
import os

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "tuned_base_v2", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "tuned_base_v2", "deck.csv")
OUT = os.path.join(ROOT, "kaggle_nb_dual")
os.makedirs(OUT, exist_ok=True)

code = open(SRC, encoding="utf-8").read().rstrip() + "\n"
deck = [int(x) for x in open(DECK).read().split() if x.strip()]
assert len(deck) == 60

MD = """# PTCG dual weight search

Two algorithms over the same parameterized Dragapult policy:

- **A — coordinate descent** (local): 16 parameters, 2 sweeps, 60 games per candidate.
- **B — random search + successive halving** (global): **1,024 candidates** → 256 → 64 → 16 → 4 → 1,
  with 10/20/40/80/200 games per round.

Both winners get a **500-game holdout**; only the holdout winner counts.

Parameters: 10 scoring weights + 6 per-action biases (`play`, `attach`, `evolve`, `attack`,
`retreat`, `ability`). A single global bias is a no-op for argmax, so biases are per action type.

Total: ~29,000 games. No submissions used.
"""

SEARCH = r'''import glob, importlib.util, os, random, sys, json, tarfile, time, warnings
warnings.filterwarnings("ignore")

cg_dir = None
for p in glob.glob("/kaggle/input/**/cg", recursive=True):
    if os.path.isdir(p) and (os.path.exists(os.path.join(p, "libcg.so")) or os.path.exists(os.path.join(p, "cg.dll"))):
        cg_dir = p; break
if cg_dir is None:
    for p in glob.glob("/kaggle/input/**/cg", recursive=True):
        if os.path.isdir(p): cg_dir = p; break
assert cg_dir, "cg package not found"
sys.path.insert(0, os.path.dirname(cg_dir))
print("cg:", cg_dir)

from cg.game import battle_start, battle_select, battle_finish

def load(main_path, deck_path, name):
    spec = importlib.util.spec_from_file_location("k_" + name, main_path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    d = [int(x) for x in open(deck_path).read().split() if x.strip()]
    assert len(d) == 60, (name, len(d))
    return m, d

AGENT, AGENT_DECK = load("/kaggle/working/main.py", "/kaggle/working/deck.csv", "tuned")
probe = glob.glob("/kaggle/input/**/dp/main.py", recursive=True)
assert probe, "agent dataset not found"
root = os.path.dirname(os.path.dirname(sorted(probe, key=len)[0]))
OPP = {}
for name in ["dp", "v4", "opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]:
    d = os.path.join(root, name)
    if os.path.exists(os.path.join(d, "main.py")):
        OPP[name] = load(os.path.join(d, "main.py"), os.path.join(d, "deck.csv"), name)
        print("loaded", name)
META = ["opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]

def run(a, da, b, db, games, seed):
    random.seed(seed)
    wins = losses = draws = fails = 0
    for g in range(games):
        if g % 2 == 0:
            obs, start = battle_start(da, db); my_seat = 0
        else:
            obs, start = battle_start(db, da); my_seat = 1
        if obs is None:
            fails += 1; continue
        a0, a1 = (a, b) if my_seat == 0 else (b, a)
        ok = True
        for _ in range(20000):
            cur = obs.get("current") or {}
            if cur.get("result", -1) != -1: break
            sel = obs.get("select")
            if sel is None: ok = False; break
            pi = cur.get("yourIndex", 0)
            agent = a0 if pi == 0 else a1
            try:
                action = agent(obs)
            except Exception:
                ok = False; break
            n = len(sel.get("option") or [])
            if not isinstance(action, list) or (not action and sel.get("minCount", 0) > 0):
                ok = False; break
            if any((not isinstance(x, int)) or x < 0 or x >= n for x in action):
                ok = False; break
            if len(set(action)) != len(action) or not (sel.get("minCount", 0) <= len(action) <= sel.get("maxCount", 0)):
                ok = False; break
            obs = battle_select(action)
        if not ok:
            fails += 1; battle_finish(); continue
        res = (obs.get("current") or {}).get("result", -1); battle_finish()
        if res == 2 or res == -1: draws += 1
        elif res == my_seat: wins += 1
        else: losses += 1
    played = max(1, wins + losses + draws)
    return wins / played

BASE = dict(AGENT.PARAMS)
SPACE = {
    "fez_pre_ko": [0, 10000, 15000, 25000, 50000],
    "fez_play": [25000, 30000, 35000, 40000, 53000],
    "dreepy_play": [48000, 51000, 54000, 57000],
    "budew_play": [48000, 52000, 56000],
    "drakloak_hand": [16000, 20000, 24000],
    "no_draw_threshold": [8, 10, 12, 14],
    "gust_margin": [600, 1000, 1500, 2500],
    "dragapult_attach_bonus": [0, 10000, 25000, 40000],
    "lillie_score": [30000, 45000, 60000],
    "hammer_play": [0, 20000, 40000],
    "play_bias": [-2000, -1000, 0, 1000, 2000],
    "attach_bias": [-2000, -1000, 0, 1000, 2000],
    "evolve_bias": [-2000, -1000, 0, 1000, 2000],
    "attack_bias": [-2000, -1000, 0, 1000, 2000],
    "retreat_bias": [-2000, -1000, 0, 1000, 2000],
    "ability_bias": [-2000, -1000, 0, 1000, 2000],
}
EVAL = 0

def evaluate(params, games, seed):
    global EVAL
    EVAL += 1
    AGENT.PARAMS.update(params)
    n_dp = max(1, games // 3)
    n_v4 = max(1, games // 6)
    n_meta = max(1, (games - n_dp - n_v4) // 5)
    dp = run(AGENT.agent, AGENT_DECK, OPP["dp"][0].agent, OPP["dp"][1], n_dp, seed)
    v4 = run(AGENT.agent, AGENT_DECK, OPP["v4"][0].agent, OPP["v4"][1], n_v4, seed + 1)
    mets = []
    for i, opp in enumerate(META):
        mets.append(run(AGENT.agent, AGENT_DECK, OPP[opp][0].agent, OPP[opp][1], n_meta, seed + 10 + i))
    meta = sum(mets) / len(mets)
    return 0.4 * dp + 0.2 * v4 + 0.4 * meta, dp, v4, meta

def sample():
    return {k: random.choice(v) for k, v in SPACE.items()}

print("=== A: coordinate descent ===")
best_a = dict(BASE)
score_a = evaluate(best_a, 60, 2000)[0]
print("A start", score_a)
for sweep in range(2):
    for key, values in SPACE.items():
        local_best = best_a[key]
        local_score = score_a
        for v in values:
            if v == best_a[key]:
                continue
            cand = dict(best_a); cand[key] = v
            sc = evaluate(cand, 60, 3000)[0]
            if sc > local_score:
                local_score = sc; local_best = v
        best_a[key] = local_best
        score_a = local_score
        print(f"A sweep{sweep+1} {key} -> {local_best} score={local_score:.3f}")
print("A best", json.dumps(best_a), score_a)

print("=== B: random search + successive halving ===")
random.seed(1234)
cands = [sample() for _ in range(1024)]

def race(cands, games, keep, seed0, label):
    scored = []
    for i, c in enumerate(cands):
        sc = evaluate(c, games, seed0 + i)[0]
        scored.append((sc, c))
        if i % max(1, len(cands) // 8) == 0:
            print(f"{label} {i}/{len(cands)} best={max(x[0] for x in scored):.3f}")
    scored.sort(key=lambda x: -x[0])
    print(f"{label} top={scored[0][0]:.3f}")
    return [c for _, c in scored[:keep]], scored[0][0]

cands, _ = race(cands, 10, 256, 10000, "B r1")
cands, _ = race(cands, 20, 64, 11000, "B r2")
cands, _ = race(cands, 40, 16, 12000, "B r3")
cands, _ = race(cands, 80, 4, 13000, "B r4")
cands, _ = race(cands, 200, 1, 14000, "B r5")
best_b = cands[0]
print("B best", json.dumps(best_b))

print("=== holdout (500 games each) ===")
final_a = evaluate(best_a, 500, 7777)
final_b = evaluate(best_b, 500, 7777)
print("FINAL A", final_a)
print("FINAL B", final_b)
best = best_a if final_a[0] >= final_b[0] else best_b
print("WINNER", "A" if final_a[0] >= final_b[0] else "B", json.dumps(best))

json.dump(best, open("/kaggle/working/best_params.json", "w"), indent=2)
code = open("/kaggle/working/main.py").read()
for k, v in best.items():
    code = code.replace(f'"{k}": {BASE[k]}', f'"{k}": {v}')
open("/kaggle/working/tuned_main.py", "w").write(code)
print("wrote best_params.json and tuned_main.py")
'''

TAR = r'''# Build the tuned submission tar (download; NOT submitted).
import glob, os, tarfile
cg_dir = os.path.dirname(glob.glob("/kaggle/input/**/cg/libcg.so", recursive=True)[0])
out = "/kaggle/working/submission_tuned.tar.gz"
with tarfile.open(out, "w:gz") as t:
    t.add("/kaggle/working/tuned_main.py", arcname="main.py")
    t.add("/kaggle/working/deck.csv", arcname="deck.csv")
    t.add(cg_dir, arcname="cg")
print(out, round(os.path.getsize(out) / 1048576, 2), "MB")
'''

cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [ln + "\n" for ln in MD.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile main.py\n"] + [ln + "\n" for ln in code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ['open("deck.csv", "w").write("\\n".join(map(str, ' + json.dumps(deck) + ')) + "\\n")\n',
                'print("deck.csv", len(open("deck.csv").read().split()))\n']},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in SEARCH.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in TAR.splitlines()]},
]
nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(os.path.join(OUT, "dual.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-dual-search",
    "title": "PTCG dual weight search",
    "code_file": "dual.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": False,
    "enable_tpu": False,
    "enable_internet": True,
    "keywords": [],
    "dataset_sources": ["kiyotah/cg-lib", "demonislive/ptcg-agent-eval-set"],
    "kernel_sources": [],
    "competition_sources": ["the-pokemon-company-ptcg-ai-battle-challenge-playground"],
    "model_sources": [],
}
json.dump(meta, open(os.path.join(OUT, "kernel-metadata.json"), "w"), indent=2)
print("wrote", OUT)
