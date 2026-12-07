import json
import os
import re

ROOT = r"C:\Users\avdh\challenges"
MDS = [
    os.path.join(ROOT, "README.md"),
    os.path.join(ROOT, "challenges", "ptcg-ai-battle", "README.md"),
    os.path.join(ROOT, "challenges", "ptcg-ai-battle", "PLAN.md"),
    os.path.join(ROOT, "challenges", "ptcg-ai-battle", "docs", "experiment-log.md"),
]

bad = 0
for md in MDS:
    s = open(md, encoding="utf-8").read()
    for m in re.finditer(r"\]\(([^)]+)\)", s):
        link = m.group(1).strip()
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = link.split("#")[0]
        if not target:
            continue
        p = os.path.normpath(os.path.join(os.path.dirname(md), target))
        if not os.path.exists(p):
            print("BROKEN LINK", os.path.relpath(md, ROOT), "->", link)
            bad += 1
    for m in re.finditer(r'src="([^"]+)"', s):
        link = m.group(1).strip()
        if link.startswith(("http://", "https://")):
            continue
        p = os.path.normpath(os.path.join(os.path.dirname(md), link))
        if not os.path.exists(p):
            print("BROKEN IMG", os.path.relpath(md, ROOT), "->", link)
            bad += 1

# JSON sanity
d = json.load(open(os.path.join(ROOT, "docs", "data", "status.json"), encoding="utf-8"))
print("json ok; leaderboard", d.get("leaderboard"), "agents", len(d["submissions"]))
print("broken:", bad)
