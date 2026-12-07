import json
import os

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "agents", "dp_v1", "main.py")
DECK = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "agents", "dp_v1", "deck.csv")
OUT = os.path.join(ROOT, "kaggle_nb_dp_v1")
os.makedirs(OUT, exist_ok=True)

code = open(SRC, encoding="utf-8").read().rstrip() + "\n"
deck = [int(x) for x in open(DECK).read().split() if x.strip()]
assert len(deck) == 60

md = """# PTCG dp_v1 — modified Dragapult

Our first variant of the official Dragapult sample (Apache-2.0, `kiyotah` / The Pokémon Company).

**Batch 1 — pilot**
- Fezandipiti after a KO: `50000 → 15000`
- Fezandipiti play: `53000 → 35000`
- Dreepy play: `51000 → 54000`
- Energy on Dragapult: `+25000` when `< 2` energy
- Dreepy evolve: kept at `30000`

**Batch 2 — safety**
- `no_draw` deck guard: `<= 8 → <= 12`
- Lillie: guard at `deckCount <= 10`
- Rare Candy: checks Budew item lock (`no_item`)

Every change is marked `# [OURS]`. This notebook validates `dp_v1` against the official sample
and the meta field, and builds a submission tar. It does **not** submit.
"""

validation = r'''# Validation: dp_v1 vs the official sample and the meta field.
import glob, importlib.util, os, random, sys, time, traceback, warnings
warnings.filterwarnings("ignore")

# locate the engine from cg-lib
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
    return m.agent, d

AGENTS = {}
AGENTS["dp_v1"] = load("/kaggle/working/main.py", "/kaggle/working/deck.csv", "dp_v1")

probe = glob.glob("/kaggle/input/**/dp/main.py", recursive=True)
assert probe, "agent dataset not found"
root = os.path.dirname(os.path.dirname(sorted(probe, key=len)[0]))
for name in ["dp", "v4", "opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]:
    d = os.path.join(root, name)
    if os.path.exists(os.path.join(d, "main.py")):
        AGENTS[name] = load(os.path.join(d, "main.py"), os.path.join(d, "deck.csv"), name)
        print("loaded", name)

def run(a_name, b_name, games, seed=0):
    a, da = AGENTS[a_name]; b, db = AGENTS[b_name]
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
    print(f"dp_v1 vs {b_name:16} {wins}W {losses}L {draws}D {fails}F  wr={wins/played:.3f}")
    return wins / played

PAIRS = [("dp", 120), ("v4", 80), ("opp_crustle", 80), ("opp_abomasnow", 80),
         ("opp_ogerpon", 80), ("opp_alakazam", 80), ("opp_lucario", 80)]
results = {}
for i, (opp, n) in enumerate(PAIRS):
    if opp in AGENTS:
        results[opp] = run("dp_v1", opp, n, seed=7000 + i)

print("\n=== dp_v1 summary ===")
for k, v in results.items():
    print(f"{k:16} {v:.3f}")
'''

tar_cell = r'''# Build the submission tar (download from the notebook output; NOT submitted).
import glob, os, tarfile
cg_dir = glob.glob("/kaggle/input/**/cg/libcg.so", recursive=True)[0]
cg_dir = os.path.dirname(cg_dir)
out = "/kaggle/working/submission_dp_v1.tar.gz"
with tarfile.open(out, "w:gz") as t:
    t.add("/kaggle/working/main.py", arcname="main.py")
    t.add("/kaggle/working/deck.csv", arcname="deck.csv")
    t.add(cg_dir, arcname="cg")
print(out, round(os.path.getsize(out) / 1048576, 2), "MB")
'''

cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [ln + "\n" for ln in md.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile main.py\n"] + [ln + "\n" for ln in code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ['open("deck.csv", "w").write("\\n".join(map(str, ' + json.dumps(deck) + ')) + "\\n")\n',
                'print("deck.csv", len(open("deck.csv").read().split()))\n']},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in validation.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in tar_cell.splitlines()]},
]

nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(os.path.join(OUT, "dp_v1.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-dp-v1",
    "title": "PTCG dp_v1 - modified Dragapult",
    "code_file": "dp_v1.ipynb",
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
print("wrote", OUT, "code chars", len(code))
