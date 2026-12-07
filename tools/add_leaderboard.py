import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
d["leaderboard"] = {"score": 659.3, "rank": 524, "teams": 988}
for s in d["submissions"]:
    if s["id"] in ("dp", "iono", "luc", "abo") and not s["note"].startswith("Official sample benchmark."):
        s["note"] = "Official sample benchmark. " + s["note"]
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("leaderboard", d["leaderboard"])
