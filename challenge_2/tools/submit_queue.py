"""Submit queued GGA kernels as pending slots free up.

Kaggle code competitions allow at most **2 pending submissions per team**. This
script keeps a queue of (kernel, version) pairs, polls the submission list, and
submits the next one whenever `pending < 2`. It never exceeds the daily cap: on a
"submission limit" error it stops instead of retrying.

State is written to `challenge_2/tools/submit_state.json` so a restart does not
double-submit.

Usage:
    python challenge_2/tools/submit_queue.py

The queue is the three v3/v4/v5 kernels. Run it in the background; it prints a
timestamped line per check and per submission.
"""
from __future__ import annotations

import csv
import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import time

COMP = "generalist-gaming-agent"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(ROOT, "challenge_2", "tools", "submit_state.json")
KAGGLE = [sys.executable, "-m", "kaggle"]

QUEUE = [
    ("demonislive/gga-v3-nitrogen", 1,
     "GGA v3 nitrogen - vision-action kNN over pixels (NitroGen recipe, small backbone)"),
    ("demonislive/gga-v4-vlm-rl", 1,
     "GGA v4 vlm rl - scene descriptor + tabular Q-learning (Cradle/Dreamer recipe)"),
    ("demonislive/gga-v5-gamer", 1,
     "GGA v5 gamer - memory + reasoning + streaming Q(lambda) (Gamer recipe, small backbone)"),
]

CHECK_EVERY = 240          # seconds between pending checks
MAX_HOURS = 12


def log(msg: str) -> None:
    print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def rows():
    proc = subprocess.run(
        KAGGLE + ["competitions", "submissions", "-c", COMP, "--format", "csv"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        log("submissions query failed: " + proc.stderr.strip()[:200])
        return None
    out = {}
    for row in csv.DictReader(io.StringIO(proc.stdout.lstrip("\ufeff"))):
        clean = {(k or "").replace("\ufeff", "").strip(): (v or "").strip() for k, v in row.items()}
        if clean.get("ref"):
            out[clean["ref"]] = clean
    return out


def pending_count():
    data = rows()
    if data is None:
        return None
    return sum(1 for r in data.values() if "PENDING" in (r.get("status") or "").upper())


def submit(kernel: str, version: int, message: str):
    """Return (ok, info). Uses the CLI so the auth path matches the competition."""
    proc = subprocess.run(
        KAGGLE + ["competitions", "submit", "-c", COMP, "-k", kernel,
                  "-v", str(version), "-f", "submission.parquet", "-m", message],
        capture_output=True, text=True,
    )
    text = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        return True, text
    return False, text


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"submitted": {}, "failed": {}}


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def main() -> None:
    state = load_state()
    started = time.time()
    queue = list(QUEUE)
    while queue and time.time() - started < MAX_HOURS * 3600:
        kernel, version, message = queue[0]
        if kernel in state["submitted"]:
            queue.pop(0)
            continue
        pending = pending_count()
        if pending is None:
            time.sleep(CHECK_EVERY)
            continue
        log(f"pending={pending} next={kernel}")
        if pending >= 2:
            time.sleep(CHECK_EVERY)
            continue
        ok, info = submit(kernel, version, message)
        if ok:
            ref = ""
            for line in info.splitlines():
                if "Submission ref:" in line:
                    ref = line.split(":", 1)[1].strip()
            state["submitted"][kernel] = {"ref": ref, "at": datetime.datetime.now().isoformat(timespec="seconds")}
            save_state(state)
            log(f"submitted {kernel} ref={ref or '?'}")
            queue.pop(0)
            time.sleep(30)
        else:
            low = info.lower()
            state["failed"][kernel] = {"info": info[-800:], "at": datetime.datetime.now().isoformat(timespec="seconds")}
            save_state(state)
            log(f"submit failed for {kernel}: {info[-300:]}")
            if "limit" in low and "pending" not in low:
                log("daily or scored limit reached; stopping")
                return
            time.sleep(CHECK_EVERY)
    if queue:
        log("queue remains: " + ", ".join(k for k, _, _ in queue))
    else:
        log("queue empty; all queued kernels submitted")


if __name__ == "__main__":
    main()
