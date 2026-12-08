import datetime
import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))

sub = {
    "id": "testrun_1",
    "name": "testrun_1 (balanced)",
    "short": "testrun_1",
    "official": False,
    "ref": "59548759",
    "score": 600.0,
    "state": "seed",
    "composite": None,
    "meta": None,
    "rr": None,
    "vsv4": None,
    "history": [600.0],
    "note": "Our Batch 1+2 variant. Submitted 2026-12-08 (ref 59548759).",
    "code": "https://github.com/Avdh512/challenges/blob/main/challenge_1/agents/testrun_1_2026-12-07_1636/main.py",
    "kaggle": "https://www.kaggle.com/code/demonislive/testrun-1-2026-12-07-1636",
}
d["submissions"] = [s for s in d["submissions"] if s.get("id") != "testrun_1"]
d["submissions"].insert(0, sub)
d["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
d["next"]["when"] = "2026-12-08"
d["next"]["submitted"] = {
    "ref": "59548759",
    "agent": "testrun_1",
    "date": "2026-12-08",
    "slots_left": 4,
    "status": "pending",
}
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("added", sub["id"], sub["ref"], "updated", d["updated"])
