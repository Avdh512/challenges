import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
res = {
    "testrun_1": (0.525, 0.750, -0.010),
    "testrun_2": (0.392, 0.625, +0.017),
    "testrun_3": (0.517, 0.575, -0.003),
    "testrun_4": (0.450, 0.550, -0.050),
    "testrun_5": (0.508, 0.775, -0.033),
}
for r in d["next"]["runs"]:
    key = r["name"].split("_2026")[0]
    if key in res:
        vs_o, vs_v4, md = res[key]
        r["status"] = "done"
        r["vs_official"] = vs_o
        r["vs_v4"] = vs_v4
        r["meta_delta"] = md
d["next"]["projection"] = {"score_low": 500, "score_high": 640, "rank_low": 460, "rank_high": 620}
d["next"]["recommendation"] = "Submit testrun_1 first. testrun_5 and testrun_3 are backups. Skip testrun_4."
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("updated next:", d["next"]["projection"], d["next"]["recommendation"])
