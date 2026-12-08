import json
import re

P = r"C:\Users\avdh\challenges\kaggle_out\escem\ptcg-es-cem-tuning.log"
OUT = r"C:\Users\avdh\challenges\tuning"

data = []
for line in open(P, encoding="utf-8"):
    line = line.strip().lstrip(",")
    try:
        o = json.loads(line)
    except Exception:
        continue
    d = o.get("data", "")
    if d:
        data.append(d)
text = "".join(data)
es_start = text.find("=== TOP 10 ES")
cem_start = text.find("=== TOP 10 CEM")
blocks = {"es": text[es_start:cem_start], "cem": text[cem_start:]}

for name, block in blocks.items():
    rows = {}
    for line in block.splitlines():
        m = re.match(r"\s*(\d+)\s+search=([0-9.]+)\s+holdout=([0-9.]+)\s+(\{.*\})\s*$", line)
        if m:
            rank = int(m.group(1))
            if rank not in rows:
                rows[rank] = {
                    "search": float(m.group(2)),
                    "holdout": float(m.group(3)),
                    "params": json.loads(m.group(4)),
                }
    ordered = [rows[k] for k in sorted(rows)]
    json.dump(ordered, open(f"{OUT}\\top10_{name}.json", "w"), indent=1)
    print(name.upper(), "saved", len(ordered))
    for i, r in enumerate(ordered, 1):
        print(f"{i:>2} search={r['search']:.3f} holdout={r['holdout']:.3f}")
