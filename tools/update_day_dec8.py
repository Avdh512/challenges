import datetime
import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
for day in d.get("days", []):
    if day.get("date") == "2026-12-08":
        day["points"][2] = (
            "Best validation and best ladder: <b>testrun_7</b> — 0.542 vs official, Crustle +15%; "
            "ladder <b>717.2</b> (early, rank 483)."
        )
d["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("field notes updated")
