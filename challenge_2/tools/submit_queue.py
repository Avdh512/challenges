"""Submit the queued GGA kernels as pending slots free up.

Kaggle code competitions allow at most **2 pending submissions per team**. This
script keeps a queue of (kernel, version, message) triples, checks how many of
our submissions are still pending, and submits only as many as fit.

Two modes:

    python challenge_2/tools/submit_queue.py          # loop every 15 min
    python challenge_2/tools/submit_queue.py --once   # one pass, for CI

The CI workflow (`.github/workflows/submit-queue.yml`) runs `--once` every 15
minutes, so the handoff continues when the laptop is closed. Deduplication is
derived from the submissions list itself: if a message is already there, that
kernel is treated as submitted. No local state is required.

A "Submission not allowed ... pending submissions" or daily-limit error is
treated as "come back later"; the script never retries in a tight loop.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import os
import subprocess
import sys

COMP = "generalist-gaming-agent"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(ROOT, "challenge_2", "tools", "submit_state.json")
KAGGLE = [sys.executable, "-m", "kaggle"]
MAX_PENDING = 2

QUEUE = [
    ("demonislive/gga-v3-nitrogen", 1,
     "GGA v3 nitrogen - vision-action kNN over pixels (NitroGen recipe, small backbone)"),
    ("demonislive/gga-v4-vlm-rl", 1,
     "GGA v4 vlm rl - scene descriptor + tabular Q-learning (Cradle/Dreamer recipe)"),
    ("demonislive/gga-v5-gamer", 1,
     "GGA v5 gamer - memory + reasoning + streaming Q(lambda) (Gamer recipe, small backbone)"),
]

CHECK_EVERY = int(os.environ.get("SUBMIT_CHECK_EVERY", "900"))
MAX_HOURS = float(os.environ.get("SUBMIT_MAX_HOURS", "12"))


def log(msg: str) -> None:
    print(f"[{datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%SZ')}] {msg}", flush=True)


def rows() -> dict[str, dict]:
    proc = subprocess.run(
        KAGGLE + ["competitions", "submissions", "-c", COMP, "--format", "csv"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        log("submissions query failed: " + (proc.stderr or proc.stdout).strip()[:300])
        return {}
    out = {}
    for row in csv.DictReader(io.StringIO(kaggle_csv(proc.stdout))):
        clean = {}
        for k, v in row.items():
            # The Kaggle CLI can print notices (e.g. "outdated version") on
            # stdout and unquoted descriptions can spill into the restkey.
            if isinstance(k, str) and isinstance(v, str):
                clean[k.replace("\ufeff", "").strip()] = v.strip()
        if clean.get("ref"):
            out[clean["ref"]] = clean
    return out


def kaggle_csv(stdout: str) -> str:
    """Return only the CSV table, skipping CLI notices printed before the header."""
    lines = stdout.lstrip("\ufeff").splitlines()
    start = next((i for i, line in enumerate(lines) if line.lstrip("\ufeff").startswith("ref,")), 0)
    return "\n".join(lines[start:])


def pending_count(data: dict[str, dict]) -> int:
    return sum(1 for r in data.values() if "PENDING" in (r.get("status") or "").upper())


def submit(kernel: str, version: int, message: str) -> tuple[bool, str]:
    proc = subprocess.run(
        KAGGLE + ["competitions", "submit", "-c", COMP, "-k", kernel,
                  "-v", str(version), "-f", "submission.parquet", "-m", message],
        capture_output=True, text=True,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip()


def _save_state(entry: dict) -> None:
    state = {}
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            state = {}
    state.setdefault("submitted", {}).update(entry)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def run_once() -> int:
    """One pass. Returns 0 on success (including nothing to do)."""
    data = rows()
    if not data:
        return 0
    pending = pending_count(data)
    seen = {(r.get("description") or "").strip() for r in data.values()}
    todo = [q for q in QUEUE if q[2] not in seen]
    log(f"pending={pending}/{MAX_PENDING} todo={len(todo)}")
    if pending >= MAX_PENDING or not todo:
        return 0

    capacity = MAX_PENDING - pending
    for kernel, version, message in todo[:capacity]:
        ok, info = submit(kernel, version, message)
        if not ok:
            low = info.lower()
            if "pending submissions" in low:
                log("slot filled by another run; stopping")
                return 0
            if "limit" in low:
                log("daily/scored limit reached; stopping")
                return 0
            log(f"submit failed for {kernel}: {info[-400:]}")
            return 1
        ref = ""
        for line in info.splitlines():
            if "Submission ref:" in line:
                ref = line.split(":", 1)[1].strip()
        _save_state({kernel: {"ref": ref, "at": datetime.datetime.now(datetime.timezone.utc)
                              .isoformat(timespec="seconds")}})
        log(f"submitted {kernel} ref={ref or '?'}")
    return 0


def loop() -> int:
    started = datetime.datetime.now(datetime.timezone.utc)
    while True:
        run_once()
        data = rows()
        if data:
            seen = {(r.get("description") or "").strip() for r in data.values()}
            if all(q[2] in seen for q in QUEUE):
                log("queue empty; all kernels submitted")
                return 0
        if (datetime.datetime.now(datetime.timezone.utc) - started).total_seconds() > MAX_HOURS * 3600:
            log("time budget exhausted; remaining queue stays for the next run")
            return 0
        import time
        time.sleep(CHECK_EVERY)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one pass, then exit (CI mode)")
    args = ap.parse_args()
    return run_once() if args.once else loop()


if __name__ == "__main__":
    raise SystemExit(main())
