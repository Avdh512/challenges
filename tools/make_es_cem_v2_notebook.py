import json
import os

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "kaggle_nb_escem", "escem.ipynb")
OUT = os.path.join(ROOT, "kaggle_nb_escem_v2")
os.makedirs(OUT, exist_ok=True)

nb = json.load(open(SRC, encoding="utf-8"))

# Markdown update
md = "".join(nb["cells"][0]["source"])
md = md.replace("40 generations", "80 generations")
md = md.replace("ES 480 candidates, CEM 640 candidates", "ES 1,280 candidates, CEM 1,600 candidates")
md = md.replace("1,000+ candidates", "2,800+ candidates")
nb["cells"][0]["source"] = [ln + "\n" for ln in md.splitlines()]

# Driver cell = last code cell
idx = None
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] == "code" and "================ ES" in "".join(c["source"]):
        idx = i
        break
assert idx is not None
src = "".join(nb["cells"][idx]["source"])

# CEM pop first (16 -> 20), then ES pop (12 -> 16)
src = src.replace('"--pop", "16"', '"--pop", "20"')
src = src.replace('"--pop", "12"', '"--pop", "16"')
src = src.replace('"--gens", "40"', '"--gens", "80"')
src = src.replace('("dp", "v4", "opp_crustle")', '("dp", "v4", "opp_crustle", "opp_abomasnow")')
nb["cells"][idx]["source"] = [ln + "\n" for ln in src.splitlines()]

json.dump(nb, open(os.path.join(OUT, "escem_v2.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-es-cem-v2",
    "title": "PTCG ES CEM v2",
    "code_file": "escem_v2.ipynb",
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
print("gens 80; ES pop 16; CEM pop 20; opponents 4")
