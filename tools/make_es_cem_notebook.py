import json
import os

ROOT = r"C:\Users\avdh\challenges"
AGENT = os.path.join(ROOT, "challenge_1", "agents", "testrun_1_2026-12-07_1636")
TUNING = os.path.join(ROOT, "tuning")
OUT = os.path.join(ROOT, "kaggle_nb_escem")
os.makedirs(OUT, exist_ok=True)

main_code = open(os.path.join(AGENT, "main.py"), encoding="utf-8").read().rstrip() + "\n"
deck = [int(x) for x in open(os.path.join(AGENT, "deck.csv")).read().split() if x.strip()]
assert len(deck) == 60
patch_code = open(os.path.join(TUNING, "patch_agent.py"), encoding="utf-8").read()
eval_code = open(os.path.join(TUNING, "evaluate.py"), encoding="utf-8").read()
es_code = open(os.path.join(TUNING, "tune_es.py"), encoding="utf-8").read()
cem_code = open(os.path.join(TUNING, "tune_cem.py"), encoding="utf-8").read()

MD = """# PTCG ES + CEM tuning

Two optimisers on the same tunable Dragapult agent (testrun_1 base):

- **ES** — Evolution Strategy over layer P (32 heuristic constants), log-space.
- **CEM** — Cross-Entropy Method over layer R (linear residual weights/biases), stacked on ES.

Each runs **40 generations** (ES 480 candidates, CEM 640 candidates) → **1,000+ candidates** total.
Both print a **top-10 table** on search score and a **100-game holdout**.

No submissions used.
"""

DRIVER = r'''import glob, os, subprocess, sys

cg_dir = None
for p in glob.glob("/kaggle/input/**/cg", recursive=True):
    if os.path.isdir(p) and (os.path.exists(os.path.join(p, "libcg.so")) or os.path.exists(os.path.join(p, "cg.dll"))):
        cg_dir = p; break
if cg_dir is None:
    for p in glob.glob("/kaggle/input/**/cg", recursive=True):
        if os.path.isdir(p): cg_dir = p; break
assert cg_dir, "cg package not found"
os.environ["PYTHONPATH"] = os.path.dirname(cg_dir) + os.pathsep + os.getcwd()
print("cg:", cg_dir)

probe = glob.glob("/kaggle/input/**/dp/main.py", recursive=True)
assert probe, "agent dataset not found"
root = os.path.dirname(os.path.dirname(sorted(probe, key=len)[0]))
opps = [os.path.join(root, n, "main.py") for n in ("dp", "v4", "opp_crustle")]
opps = [p for p in opps if os.path.exists(p)]
print("opponents:", opps)

subprocess.run([sys.executable, "patch_agent.py", "main.py", "main_tunable.py"], check=True)

print("\n================ ES ================")
subprocess.run([sys.executable, "tune_es.py", "--main", "main_tunable.py", "--baseline", "main.py",
                "--opp-extra", *opps, "--gens", "40", "--pop", "12", "--games", "10",
                "--workers", "4", "--target", "0.99", "--out", "best_es.json"], check=False)

print("\n================ CEM ================")
subprocess.run([sys.executable, "tune_cem.py", "--main", "main_tunable.py", "--baseline", "main.py",
                "--opp-extra", *opps, "--init-params", "best_es.json", "--gens", "40", "--pop", "16",
                "--games", "10", "--workers", "4", "--target", "0.99", "--out", "best_cem.json"], check=False)

print("\nDONE")
'''

cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [ln + "\n" for ln in MD.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile main.py\n"] + [ln + "\n" for ln in main_code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ['open("deck.csv", "w").write("\\n".join(map(str, ' + json.dumps(deck) + ')) + "\\n")\n',
                'print("deck.csv", len(open("deck.csv").read().split()))\n']},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile patch_agent.py\n"] + [ln + "\n" for ln in patch_code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile evaluate.py\n"] + [ln + "\n" for ln in eval_code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile tune_es.py\n"] + [ln + "\n" for ln in es_code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": ["%%writefile tune_cem.py\n"] + [ln + "\n" for ln in cem_code.splitlines()]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in DRIVER.splitlines()]},
]
nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(os.path.join(OUT, "escem.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-es-cem",
    "title": "PTCG ES CEM tuning",
    "code_file": "escem.ipynb",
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
