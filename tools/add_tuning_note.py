import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
d["next"]["tuning_note"] = (
    "Weight search: 60-game tuning overfit (0.633 vs 0.714 baseline on 200 games). "
    "Focused 300-game validation running."
)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print(d["next"]["tuning_note"])
