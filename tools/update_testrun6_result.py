import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
for r in d["next"]["runs"]:
    if r["name"].startswith("testrun_6"):
        r["status"] = "done"
        r["vs_official"] = 0.450
        r["vs_v4"] = 0.625
        r["meta_delta"] = 0.010
d["next"]["recommendation"] = (
    "Submit testrun_1 first. testrun_5 and testrun_3 are backups. "
    "testrun_6 is the meta pick (best meta delta, +3.3% vs Crustle and Lucario) "
    "but loses the mirror (0.450 vs official) — use it as a 4th/5th slot. Skip testrun_4."
)
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("updated testrun_6", d["next"]["recommendation"])
