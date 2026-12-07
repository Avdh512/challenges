import json
import os

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "kaggle_nb_focus", "focus.ipynb")
OUT = os.path.join(ROOT, "kaggle_nb_confirm")
os.makedirs(OUT, exist_ok=True)

nb = json.load(open(SRC, encoding="utf-8"))

# Replace the markdown intro
nb["cells"][0]["source"] = [
    "# PTCG confirmation: baseline vs attach_only\n",
    "\n",
    "500 games per candidate, same opponent schedule. This is the confirmation run after the\n",
    "300-game focused validation (`attach_only` 0.709 vs baseline 0.629).\n",
    "\n",
    "No submissions used.\n",
]

# Replace the candidate set and game count in the FOCUS code cell
src = "".join(nb["cells"][3]["source"])
start = src.index("CANDS = {")
end = src.index("}\n\nresults", start) + 1
src = src[:start] + 'CANDS = {\n    "baseline": {},\n    "attach_only": {"dragapult_attach_bonus": 40000},\n}' + src[end:]
src = src.replace("evaluate(params, 300, seed=5555)", "evaluate(params, 500, seed=7777)")
nb["cells"][3]["source"] = [ln + "\n" for ln in src.splitlines()]

json.dump(nb, open(os.path.join(OUT, "confirm.ipynb"), "w", encoding="utf-8"), indent=1)

meta = {
    "id": "demonislive/ptcg-confirm",
    "title": "PTCG confirm attach bonus",
    "code_file": "confirm.ipynb",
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
