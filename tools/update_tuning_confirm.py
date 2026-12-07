import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
d["next"]["tuning_note"] = (
    "Weight search: 60-game search overfit; 300-game focus suggested attach_only; "
    "500-game confirmation tied (baseline 0.696 vs attach 0.685). No tuned winner — keep baseline."
)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print(d["next"]["tuning_note"])
