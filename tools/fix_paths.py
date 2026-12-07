import os
import re

ROOT = r"C:\Users\avdh\challenges"
FILES = [
    "docs/data/status.json",
    "docs/data/status.js",
    "challenges/ptcg-ai-battle/README.md",
    "challenges/ptcg-ai-battle/PLAN.md",
    "challenges/ptcg-ai-battle/docs/experiment-log.md",
    "README.md",
]

for rel in FILES:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print("missing", rel)
        continue
    s = open(p, encoding="utf-8").read()
    orig = s
    # GitHub blob URLs and relative links
    s = re.sub(r"/agents/(dp|iono|luc|abo)/", r"/benchmarks/official/\1/", s)
    s = re.sub(r"ptcg-ai-battle/agents/(dp|iono|luc|abo)/", r"ptcg-ai-battle/benchmarks/official/\1/", s)
    # local commands
    s = s.replace("--agent agents/dp", "--agent benchmarks/official/dp")
    s = s.replace("tools/package.py agents/dp", "tools/package.py benchmarks/official/dp")
    if s != orig:
        open(p, "w", encoding="utf-8").write(s)
        print("updated", rel)
    else:
        print("no change", rel)
