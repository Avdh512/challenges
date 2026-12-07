"""Poll Kaggle submission scores and update the static site data.

Run by .github/workflows/update-status.yml every 15 minutes.
Writes docs/data/status.json and docs/data/status.js only when a score changes
(unless FORCE=1).
"""
import csv
import datetime
import io
import json
import os
import shutil
import subprocess
import sys

COMP = "the-pokemon-company-ptcg-ai-battle-challenge-playground"
KAGGLE = shutil.which("kaggle")
if not KAGGLE:
    _cand = os.path.join(os.environ.get("APPDATA", ""), "Python", "Python314", "Scripts", "kaggle.exe")
    KAGGLE = _cand if os.path.exists(_cand) else "kaggle"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_JSON = os.path.join(ROOT, "docs", "data", "status.json")
DATA_JS = os.path.join(ROOT, "docs", "data", "status.js")

REF_TO_ID = {
    "59497201": "dp",
    "59497196": "iono",
    "59497187": "luc",
    "59497179": "v4m",
    "59497173": "abo",
    "59423603": "v4",
}


def fetch_rows():
    proc = subprocess.run(
        [KAGGLE, "competitions", "submissions", "-c", COMP, "--format", "csv"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print("kaggle failed:", proc.stderr.strip()[:500], file=sys.stderr)
        sys.exit(1)
    rows = {}
    for row in csv.DictReader(io.StringIO(proc.stdout)):
        clean = {(k or "").replace("\ufeff", "").strip(): (v or "").strip() for k, v in row.items()}
        ref = clean.get("ref", "")
        if ref:
            rows[ref] = clean
    return rows


def main():
    with open(DATA_JSON, encoding="utf-8") as f:
        data = json.load(f)

    rows = fetch_rows()
    if not rows:
        print("no submission rows returned", file=sys.stderr)
        sys.exit(1)

    changed = False
    for sub in data.get("submissions", []):
        ref = str(sub.get("ref", ""))
        row = rows.get(ref)
        if not row:
            continue
        raw = row.get("publicScore", "")
        if not raw:
            continue
        try:
            val = float(raw)
        except ValueError:
            continue
        if abs(float(sub.get("score", -1)) - val) < 1e-9:
            continue
        sub["score"] = val
        hist = sub.setdefault("history", [])
        if not hist or abs(float(hist[-1]) - val) > 1e-9:
            hist.append(val)
        sub["history"] = hist[-60:]
        if sub.get("state") == "seed" and val != 600.0:
            sub["state"] = "live"
        changed = True
        print(f"{sub.get('id')}: {val}")

    if not changed and os.environ.get("FORCE") != "1":
        print("no score change")
        return

    live = [s["score"] for s in data.get("submissions", []) if s.get("state") == "live"]
    data["best"] = max(live) if live else data.get("best", 600.0)
    data["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(DATA_JS, "w", encoding="utf-8") as f:
        f.write("window.PTCG_DATA = " + json.dumps(data, indent=2, ensure_ascii=False) + ";\n")
    print("wrote", DATA_JSON)


if __name__ == "__main__":
    main()
