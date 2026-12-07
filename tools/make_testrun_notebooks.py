import glob
import json
import os
import re
import shutil

ROOT = r"C:\Users\avdh\challenges"
AGENTS = os.path.join(ROOT, "challenge_1", "agents")

import sys
_pattern = sys.argv[1] if len(sys.argv) > 1 else "testrun_[1-9]_*"
dirs = sorted(glob.glob(os.path.join(AGENTS, _pattern)))
assert dirs, "no matching agent dirs"

VALIDATION = r'''# Compare __AGENT__ against the official Dragapult and our v4 on the same seeds.
import glob, importlib.util, os, random, sys, warnings
warnings.filterwarnings("ignore")

AGENT_NAME = "__AGENT__"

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
AGENTS[AGENT_NAME] = load("/kaggle/working/main.py", "/kaggle/working/deck.csv", AGENT_NAME)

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
    wr = wins / played
    print(f"{a_name:12} vs {b_name:16} {wins}W {losses}L {draws}D {fails}F  wr={wr:.3f}")
    return wr

META = ["opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]
results = {}
print("\n=== head-to-head ===")
results["vs_official"] = run(AGENT_NAME, "dp", 120, seed=8100)
results["vs_v4"] = run(AGENT_NAME, "v4", 80, seed=8200)

print("\n=== meta: variant vs official baseline (same seeds) ===")
rows = []
for i, opp in enumerate(META):
    v = run(AGENT_NAME, opp, 60, seed=8300 + i)
    o = run("dp", opp, 60, seed=8300 + i)
    rows.append((opp, v, o, v - o))
    print(f"{opp:16} variant={v:.3f} official={o:.3f} delta={v-o:+.3f}")

vmeta = sum(r[1] for r in rows) / len(rows)
ometa = sum(r[2] for r in rows) / len(rows)
print(f"\nMETA AVG         variant={vmeta:.3f} official={ometa:.3f} delta={vmeta-ometa:+.3f}")
print(f"HEAD-TO-HEAD     vs_official={results['vs_official']:.3f}  vs_v4={results['vs_v4']:.3f}")
print("\n=== SUMMARY ===")
print(f"agent={AGENT_NAME}")
print(f"vs_official={results['vs_official']:.3f}")
print(f"vs_v4={results['vs_v4']:.3f}")
print(f"meta_variant={vmeta:.3f}")
print(f"meta_official={ometa:.3f}")
print(f"meta_delta={vmeta-ometa:+.3f}")
for opp, v, o, d in rows:
    print(f"{opp}:{v:.3f}:{o:.3f}:{d:+.3f}")
'''

TAR = r'''# Build the submission tar (download from the notebook output; NOT submitted).
import glob, os, tarfile
cg_dir = glob.glob("/kaggle/input/**/cg/libcg.so", recursive=True)[0]
cg_dir = os.path.dirname(cg_dir)
out = "/kaggle/working/submission___AGENT__.tar.gz"
with tarfile.open(out, "w:gz") as t:
    t.add("/kaggle/working/main.py", arcname="main.py")
    t.add("/kaggle/working/deck.csv", arcname="deck.csv")
    t.add(cg_dir, arcname="cg")
print(out, round(os.path.getsize(out) / 1048576, 2), "MB")
'''

for d in dirs:
    name = os.path.basename(d)
    main = open(os.path.join(d, "main.py"), encoding="utf-8").read().rstrip() + "\n"
    deck = [int(x) for x in open(os.path.join(d, "deck.csv")).read().split() if x.strip()]
    assert len(deck) == 60

    md = f"""# {name}

Our modified Dragapult policy. Base: official Kaggle sample (Apache-2.0, `kiyotah` / The Pokémon Company).
All edits are marked `# [OURS]`.

This notebook compares **{name}** against:
- the official Dragapult (`dp`), head-to-head;
- our existing v4 Lucario;
- the meta field (Crustle, Abomasnow, Ogerpon, Alakazam, Lucario) with the **official baseline on the same seeds**.

It also builds `submission_{name}.tar.gz` (not submitted).
"""

    cells = [
        {"cell_type": "markdown", "metadata": {}, "source": [ln + "\n" for ln in md.splitlines()]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
         "source": ["%%writefile main.py\n"] + [ln + "\n" for ln in main.splitlines()]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
         "source": ['open("deck.csv", "w").write("\\n".join(map(str, ' + json.dumps(deck) + ')) + "\\n")\n',
                    'print("deck.csv", len(open("deck.csv").read().split()))\n']},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
         "source": [ln + "\n" for ln in VALIDATION.replace("__AGENT__", name).splitlines()]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
         "source": [ln + "\n" for ln in TAR.replace("__AGENT__", name).splitlines()]},
    ]
    nb = {"cells": cells,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}

    out = os.path.join(ROOT, f"kaggle_nb_{name}")
    os.makedirs(out, exist_ok=True)
    json.dump(nb, open(os.path.join(out, "testrun.ipynb"), "w", encoding="utf-8"), indent=1)

    slug = name.replace("_", "-").lower()
    meta = {
        "id": f"demonislive/{slug}",
        "title": name,
        "code_file": "testrun.ipynb",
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
    json.dump(meta, open(os.path.join(out, "kernel-metadata.json"), "w"), indent=2)
    print("wrote", out)
