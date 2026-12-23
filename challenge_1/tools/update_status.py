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
import tempfile
import zipfile

COMP = "the-pokemon-company-ptcg-ai-battle-challenge-playground"
KAGGLE = shutil.which("kaggle")
if not KAGGLE:
    _cand = os.path.join(os.environ.get("APPDATA", ""), "Python", "Python314", "Scripts", "kaggle.exe")
    KAGGLE = _cand if os.path.exists(_cand) else "kaggle"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_JSON = os.path.join(ROOT, "docs", "data", "status.json")
DATA_JS = os.path.join(ROOT, "docs", "data", "status.js")

REF_TO_ID = {
    "59548759": "testrun_1",
    "59555491": "testrun_6",
    "59555502": "testrun_3",
    "59555510": "testrun_5",
    "59555523": "testrun_7",
    "59497201": "dp",
    "59497196": "iono",
    "59497187": "luc",
    "59497179": "v4m",
    "59497173": "abo",
    "59423603": "v4",
    "59600446": "v5",
    "59600458": "ultra900",
    "59602668": "ultra900_luc",
    "59604670": "ultra_dp",
    "59604676": "ultra_abra",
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
    for row in csv.DictReader(io.StringIO(kaggle_csv(proc.stdout))):
        clean = {}
        for k, v in row.items():
            # The Kaggle CLI can print notices (e.g. "outdated version") on
            # stdout and unquoted descriptions can spill into the restkey.
            if isinstance(k, str) and isinstance(v, str):
                clean[k.replace("\ufeff", "").strip()] = v.strip()
        ref = clean.get("ref", "")
        if ref:
            rows[ref] = clean
    return rows


def kaggle_csv(stdout):
    """Return only the CSV table, skipping CLI notices printed before the header."""
    lines = stdout.lstrip("\ufeff").splitlines()
    start = next((i for i, line in enumerate(lines) if line.lstrip("\ufeff").startswith("ref,")), 0)
    return "\n".join(lines[start:])


def fetch_leaderboard():
    """Return our leaderboard row (score, rank, teams) or None."""
    try:
        with tempfile.TemporaryDirectory() as td:
            proc = subprocess.run(
                [KAGGLE, "competitions", "leaderboard", "-c", COMP, "--download", "-q"],
                cwd=td, capture_output=True, text=True,
            )
            if proc.returncode != 0:
                print("leaderboard failed:", proc.stderr.strip()[:300], file=sys.stderr)
                return None
            zips = [f for f in os.listdir(td) if f.endswith(".zip")]
            if not zips:
                return None
            with zipfile.ZipFile(os.path.join(td, zips[0])) as z:
                name = z.namelist()[0]
                rows = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8")))
            for row in rows:
                if "demonislive" in (row.get("TeamMemberUserNames") or ""):
                    rank = row.get("\ufeffRank") or row.get("Rank")
                    return {
                        "score": float(row["Score"]),
                        "rank": int(rank),
                        "teams": len(rows),
                    }
    except Exception as exc:
        print("leaderboard parse failed:", repr(exc), file=sys.stderr)
    return None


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
        if sub.get("state") in ("seed", "pending") and val != 600.0:
            sub["state"] = "live"
        changed = True
        print(f"{sub.get('id')}: {val}")

    lb = fetch_leaderboard()
    if lb and lb != data.get("leaderboard"):
        data["leaderboard"] = lb
        changed = True
        print("leaderboard:", lb)

    official = [s for s in data.get("submissions", []) if s.get("official") and s.get("state") == "live"]
    custom = [s for s in data.get("submissions", []) if not s.get("official") and s.get("state") == "live"]
    our_best = max((float(s.get("score", 0)) for s in custom), default=float(data.get("ourBest", 0)))
    official_scores = [float(s.get("score", 0)) for s in official]
    if official_scores:
        target_score = max(official_scores)
        best_official = max(official, key=lambda s: float(s.get("score", 0)))
    else:
        target_score = float((data.get("leaderboard") or {}).get("score", (data.get("target") or {}).get("score", 600)))
        best_official = None
    target_score = float(target_score)
    target = {
        "score": target_score,
        "agent": best_official.get("name") if best_official else (data.get("target") or {}).get("agent", "Official sample"),
        "ref": best_official.get("ref") if best_official else (data.get("target") or {}).get("ref", ""),
    }
    gap = round(target_score - our_best, 1)
    if data.get("ourBest") != our_best or data.get("target") != target or data.get("gap") != gap:
        data["ourBest"] = our_best
        data["target"] = target
        data["gap"] = gap
        changed = True
        print("target:", target, "ourBest:", our_best, "gap:", gap)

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
