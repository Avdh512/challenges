"""Poll Kaggle submission scores for Challenge 2 and update the static site data.

Run by .github/workflows/update-status.yml every 15 minutes.
Writes docs/data/gga.json and docs/data/gga.js only when something changed
(unless FORCE=1).

The competition is code-only, so a submission is a kernel version that Kaggle
re-runs in the hidden evaluation environment. Until that rerun finishes the CLI
reports `SubmissionStatus.PENDING` and no score; this script keeps the site
honest about that state instead of printing a placeholder number.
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

COMP = "generalist-gaming-agent"
KAGGLE = shutil.which("kaggle")
if not KAGGLE:
    _cand = os.path.join(os.environ.get("APPDATA", ""), "Python", "Python314", "Scripts", "kaggle.exe")
    KAGGLE = _cand if os.path.exists(_cand) else "kaggle"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_JSON = os.path.join(ROOT, "docs", "data", "gga.json")
DATA_JS = os.path.join(ROOT, "docs", "data", "gga.js")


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


def state_of(raw):
    s = (raw or "").upper()
    if "PENDING" in s:
        return "pending"
    if "ERROR" in s or "FAILED" in s:
        return "error"
    if "COMPLETE" in s:
        return "scored"
    return (raw or "").replace("SubmissionStatus.", "").strip().lower() or "unknown"


def fetch_leaderboard():
    """Return teams, top public score, and our row if it is on the board."""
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
        if not rows:
            return None
        scores = []
        for row in rows:
            try:
                scores.append(float(row["Score"]))
            except (KeyError, ValueError):
                pass
        out = {
            "teams": len(rows),
            "topPublic": max(scores) if scores else None,
            "ours": None,
        }
        for row in rows:
            if "demonislive" in (row.get("TeamMemberUserNames") or ""):
                rank = row.get("\ufeffRank") or row.get("Rank")
                out["ours"] = {"score": float(row["Score"]), "rank": int(rank)}
                break
        return out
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
        row = rows.get(str(sub.get("ref", "")))
        if not row:
            continue
        st = state_of(row.get("status"))
        if sub.get("state") != st:
            sub["state"] = st
            changed = True
        raw = row.get("publicScore", "")
        if not raw:
            continue
        try:
            val = float(raw)
        except ValueError:
            continue
        if sub.get("score") is not None and abs(float(sub["score"]) - val) < 1e-12:
            continue
        sub["score"] = val
        hist = sub.setdefault("history", [])
        if not hist or abs(float(hist[-1]) - val) > 1e-12:
            hist.append(val)
        sub["history"] = hist[-60:]
        changed = True
        print(f"{sub.get('id')}: {val}")

    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    slots = sum(1 for r in rows.values() if str(r.get("date", "")).startswith(today))
    if data.get("slotsUsed") != slots:
        data["slotsUsed"] = slots
        changed = True
        print("slots used today:", slots)

    lb = fetch_leaderboard()
    if lb:
        if data.get("teams") != lb["teams"]:
            data["teams"] = lb["teams"]
            changed = True
        if lb.get("topPublic") is not None and data.get("topPublic") != lb["topPublic"]:
            data["topPublic"] = lb["topPublic"]
            changed = True
        ours = lb.get("ours")
        if ours:
            if data.get("best") != ours["score"]:
                data["best"] = ours["score"]
                changed = True
            if data.get("rank") != ours["rank"]:
                data["rank"] = ours["rank"]
                changed = True
        else:
            # Not on the public board yet: report our best settled submission.
            settled = [float(s["score"]) for s in data.get("submissions", [])
                       if s.get("score") is not None]
            best = max(settled) if settled else None
            if data.get("best") != best:
                data["best"] = best
                changed = True
            if data.get("rank") is not None:
                data["rank"] = None
                changed = True
        print("leaderboard:", lb)

    if not changed and os.environ.get("FORCE") != "1":
        print("no score change")
        return

    data["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(DATA_JS, "w", encoding="utf-8") as f:
        f.write("window.GGA_DATA = " + json.dumps(data, indent=2, ensure_ascii=False) + ";\n")
    print("wrote", DATA_JSON)


if __name__ == "__main__":
    main()
