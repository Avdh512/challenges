import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
run = {
    "name": "testrun_7_2026-12-08_1349",
    "profile": "Balanced + 9 fixes",
    "note": "testrun_1 weights on testrun_6's engineering fixes; Crustle +15%.",
    "status": "done",
    "vs_official": 0.542,
    "vs_v4": 0.688,
    "meta_delta": 0.003,
    "kaggle": "https://www.kaggle.com/code/demonislive/testrun-7-2026-12-08-1349",
}
if not any(r.get("name") == run["name"] for r in d["next"]["runs"]):
    d["next"]["runs"].append(run)
d["next"]["recommendation"] = (
    "Submitted testrun_1 (ref 59548759, 489.2 early). testrun_7 is the best our-code candidate: "
    "0.542 vs official, 0.688 vs v4, meta +0.003, Crustle +15%. Use a second slot on testrun_7; "
    "testrun_5 and testrun_3 remain backups."
)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("runs", len(d["next"]["runs"]))
