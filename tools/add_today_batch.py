import datetime
import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))

new = [
    ("testrun_7", "59555523", "testrun_7_2026-12-08_1349", "Balanced + 9 fixes. Best validation: 0.542 vs official, Crustle +15%."),
    ("testrun_5", "59555510", "testrun_5_2026-12-07_1636", "Prize race. Strong vs v4 (0.775)."),
    ("testrun_3", "59555502", "testrun_3_2026-12-07_1636", "Defensive consistency. Even vs official (0.517)."),
    ("testrun_6", "59555491", "testrun_6_2026-12-07_1650", "Engineered v2 (9 fixes). Meta +0.010."),
]
for sid, ref, dirname, note in new:
    if any(s.get("id") == sid for s in d["submissions"]):
        continue
    d["submissions"].insert(1, {
        "id": sid,
        "name": sid,
        "short": sid,
        "official": False,
        "ref": ref,
        "score": 600.0,
        "state": "seed",
        "composite": None,
        "meta": None,
        "rr": None,
        "vsv4": None,
        "history": [600.0],
        "note": note + f" Submitted 2026-12-08 (ref {ref}).",
        "code": f"https://github.com/Avdh512/challenges/blob/main/challenge_1/agents/{dirname}/main.py",
        "kaggle": "https://www.kaggle.com/code/demonislive/" + dirname.replace("_", "-").replace("2026-12-", "2026-12-"),
    })

d["next"]["submitted"] = {
    "date": "2026-12-08",
    "slots_left": 0,
    "submissions": [
        {"ref": "59548759", "agent": "testrun_1"},
        {"ref": "59555491", "agent": "testrun_6"},
        {"ref": "59555502", "agent": "testrun_3"},
        {"ref": "59555510", "agent": "testrun_5"},
        {"ref": "59555523", "agent": "testrun_7"},
    ],
}
d["next"]["recommendation"] = (
    "Five submissions used today: testrun_1 (521.9), testrun_6, testrun_3, testrun_5, testrun_7. "
    "0 slots left. testrun_7 is the best validation; all scores are settling."
)
d["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("submissions", len(d["submissions"]), "updated", d["updated"])
