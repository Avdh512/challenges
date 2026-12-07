import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
d["target"] = {"score": 659.3, "agent": "Iono (official sample)", "ref": "59497196"}
d["ourBest"] = 505.8
d["gap"] = 153.5
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("target", d["target"], "ourBest", d["ourBest"], "gap", d["gap"])
