import json

p = r"C:\Users\avdh\challenges\docs\data\status.json"
d = json.load(open(p, encoding="utf-8"))
ts = "2026-12-07_1636"
runs = [
    ("testrun_1", "Balanced", "Fez/Dreepy priority, Dragapult energy, deck-out guard, item lock.", 0.567, 0.613),
    ("testrun_2", "Aggressive tempo", "More Dreepy/Budew/Drakloak, less Fez, lower deck guard.", None, None),
    ("testrun_3", "Defensive consistency", "Earlier deck guard, less Fez investment, fewer coin flips.", None, None),
    ("testrun_4", "Wall-breaker", "Boss on live bench counters; Phantom Dive over Jet Headbutt vs Crustle.", None, None),
    ("testrun_5", "Prize race", "Attack score by effective damage and KO/prize value.", None, None),
]
d["next"] = {
    "when": "2026-12-08 00:00 UTC",
    "slots": 5,
    "target": d.get("target", {}).get("score", 669.5),
    "current": d.get("ourBest", 505.8),
    "projection": {"score_low": 520, "score_high": 680, "rank_low": 420, "rank_high": 600},
    "runs": [
        {
            "name": f"{name}_{ts}",
            "profile": profile,
            "note": note,
            "status": "validating",
            "vs_official": vs_o,
            "vs_v4": vs_v4,
            "meta_delta": None,
            "kaggle": f"https://www.kaggle.com/code/demonislive/{name.replace('_', '-')}-2026-12-07-1636",
        }
        for name, profile, note, vs_o, vs_v4 in runs
    ],
}
open(p, "w", encoding="utf-8").write(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
open(r"C:\Users\avdh\challenges\docs\data\status.js", "w", encoding="utf-8").write(
    "window.PTCG_DATA = " + json.dumps(d, indent=2, ensure_ascii=False) + ";\n"
)
print("next:", d["next"]["when"], len(d["next"]["runs"]), "runs")
