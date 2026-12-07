import json
import os

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "tuned_base", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "tuned_base", "deck.csv")
OUT = os.path.join(ROOT, "kaggle_nb_focus")
os.makedirs(OUT, exist_ok=True)

code = open(SRC, encoding="utf-8").read().rstrip() + "\n"
deck = [int(x) for x in open(DECK).read().split() if x.strip()]
assert len(deck) == 60

MD = """# PTCG focused validation

The 60-game weight search overfit (tuned 0.633 vs baseline 0.714 on 200 games).
This notebook tests **5 candidate sets with 300 games each** to separate signal from noise.

Candidates:
- baseline (testrun_6 defaults)
- Fez-only: `fez_pre_ko=15000`, `fez_play=25000`
- attach-only: `dragapult_attach_bonus=40000`
- Fez + attach
- Batch-1 mix: Fez + `dreepy_play=54000`, `no_draw_threshold=12`

No submissions used.
"""

FOCUS = r'''import glob, importlib.util, os, random, sys, json, warnings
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
def evaluate(params, games=300, seed=5555):
    AGENT.PARAMS.update(params)
    n_dp = games // 3
    n_v4 = games // 6
    n_meta = (games - n_dp - n_v4) // 5
    dp = run(AGENT.agent, AGENT_DECK, OPP["dp"][0].agent, OPP["dp"][1], n_dp, seed)
    v4 = run(AGENT.agent, AGENT_DECK, OPP["v4"][0].agent, OPP["v4"][1], n_v4, seed + 1)
    mets = []
    for i, opp in enumerate(META):
        mets.append(run(AGENT.agent, AGENT_DECK, OPP[opp][0].agent, OPP[opp][1], n_meta, seed + 10 + i))
    meta = sum(mets) / len(mets)
    score = 0.4 * dp + 0.2 * v4 + 0.4 * meta
    return score, dp, v4, meta

CANDS = {
    "baseline": {},
    "fez_only": {"fez_pre_ko": 15000, "fez_play": 25000},
    "attach_only": {"dragapult_attach_bonus": 40000},
    "fez_attach": {"fez_pre_ko": 15000, "fez_play": 25000, "dragapult_attach_bonus": 40000},
    "batch1_mix": {"fez_pre_ko": 15000, "fez_play": 25000, "dreepy_play": 54000, "no_draw_threshold": 12},
}

results = []
for name, overrides in CANDS.items():
    params = dict(BASE); params.update(overrides)
    sc, dp, v4, meta = evaluate(params, 300, seed=5555)
    results.append((name, sc, dp, v4, meta))
    print(f"{name:12} score={sc:.3f} dp={dp:.3f} v4={v4:.3f} meta={meta:.3f}")

print("\n=== ranked ===")
for name, sc, dp, v4, meta in sorted(results, key=lambda x: -x[1]):
    print(f"{name:12} score={sc:.3f} dp={dp:.3f} v4={v4:.3f} meta={meta:.3f}")
'''

cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [ln + "\n" for ln in MD.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile main.py\n"] + [ln + "\n" for ln in code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ['open("deck.csv", "w").write("\\n".join(map(str, ' + json.dumps(deck) + ')) + "\\n")\n',
                'print("deck.csv", len(open("deck.csv").read().split()))\n']},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in FOCUS.splitlines()]},
]
nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(os.path.join(OUT, "focus.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-focus-validate",
    "title": "PTCG focused validation",
    "code_file": "focus.ipynb",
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
