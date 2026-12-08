import datetime
import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
run = {
    "name": "testrun_9_2026-12-08_1641",
    "profile": "Defensive + 9 fixes",
    "note": "testrun_3 profile + engineering fixes; meta +2.0%, Crustle +5%.",
    "status": "done",
    "vs_official": 0.450,
    "vs_v4": 0.675,
    "meta_delta": 0.020,
    "kaggle": "https://www.kaggle.com/code/demonislive/testrun-9-2026-12-08-1641",
}
if not any(r.get("name") == run["name"] for r in d["next"]["runs"]):
    d["next"]["runs"].append(run)
d["next"]["recommendation"] = (
    "Tomorrow: keep testrun_3 (619.7) active. Submit testrun_9 (meta +2.0%, Crustle +5%), "
    "v2 CEM #5 (holdout 0.686), testrun_7 reroll, and a testrun_3 reroll. 5 slots."
)
for day in d.get("days", []):
    if day.get("date") == "2026-12-08":
        point = (
            "Built <b>testrun_9</b> (defensive + 9 fixes): meta <b>+2.0%</b>, Crustle +5%, "
            "mirror 0.450 — tomorrow's field pick."
        )
        if point not in day["points"]:
            day["points"].append(point)
d["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("runs", len(d["next"]["runs"]), "days", len(d["days"]))
