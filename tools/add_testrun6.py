import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
run = {
    "name": "testrun_6_2026-12-07_1650",
    "profile": "Engineered v2 (9 fixes)",
    "note": "Deck fallback, safe AttackPlan, blocked counters, Boss margin, Crispin/index fixes, Hammer guard, output bounds, None guards.",
    "status": "validating",
    "vs_official": None,
    "vs_v4": None,
    "meta_delta": None,
    "kaggle": "https://www.kaggle.com/code/demonislive/testrun-6-2026-12-07-1650",
}
if not any(r.get("name") == run["name"] for r in d["next"]["runs"]):
    d["next"]["runs"].append(run)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("runs", len(d["next"]["runs"]))
