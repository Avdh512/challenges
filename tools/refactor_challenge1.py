import os

ROOT = r"C:\Users\avdh\challenges"
SKIP = {".git", "__pycache__", "challenges"}
EXT = {".md", ".html", ".js", ".json", ".py", ".yml", ".yaml", ".txt"}

changed = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP and not d.startswith("kaggle_nb_")]
    for fn in filenames:
        if os.path.splitext(fn)[1].lower() not in EXT:
            continue
        p = os.path.join(dirpath, fn)
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        try:
            s = open(p, encoding="utf-8").read()
        except Exception:
            continue
        orig = s
        s = s.replace("challenge_1", "challenge_1")
        s = s.replace("challenges\\ptcg-ai-battle", "challenge_1")
        s = s.replace('"challenge_1"', '"challenge_1"')
        s = s.replace("'challenge_1'", "'challenge_1'")
        if rel == "challenge_1/README.md":
            s = s.replace("../../challenge_1/", "")
        if rel == "challenge_1/tools/update_status.py":
            s = s.replace(
                "ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))",
                "ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))",
            )
        if s != orig:
            open(p, "w", encoding="utf-8").write(s)
            changed.append(rel)

print("changed", len(changed))
for c in changed[:40]:
    print(" ", c)
