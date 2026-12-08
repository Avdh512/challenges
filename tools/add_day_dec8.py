import datetime
import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
day = {
    "date": "2026-12-08",
    "title": "Ship day: five submissions and the Strategy Lab",
    "points": [
        "Submitted <b>testrun_1</b> (ref 59548759) — balanced Dragapult; peak <b>521.9</b>.",
        "Used the remaining four slots: <b>testrun_7, testrun_5, testrun_3, testrun_6</b> (refs 59555523 / 59555510 / 59555502 / 59555491).",
        "Best validation: <b>testrun_7</b> — 0.542 vs official, 0.688 vs v4, <b>Crustle +15%</b>.",
        "Weight search: 60-game tuning overfit; 300/500-game confirmation tied — <b>no tuned winner</b>.",
        "ES/CEM tuners: 1,120 candidates; best 100-game holdout <b>CEM #3 = 0.608</b>.",
        "Added the <b>Strategy Lab</b> plots and the live updater for all five submissions.",
    ],
    "tags": ["5 submissions", "testrun_7", "ES/CEM", "Strategy Lab"],
}
if not any(x.get("date") == "2026-12-08" for x in d["days"]):
    d["days"].append(day)
d["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("days", len(d["days"]), "updated", d["updated"])
