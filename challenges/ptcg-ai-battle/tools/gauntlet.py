"""Run a pair of agents against each meta opponent and print a win-rate matrix."""
import concurrent.futures as cf
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENTS = ["work_dp", "work_luc_official"]
OPPS = ["work_opp_crustle", "work_opp_abomasnow", "work_opp_dragapult",
        "work_opp_ogerpon", "work_opp_alakazam", "work_opp_lucario"]
GAMES = 60


def run(pair):
    a, b = pair
    p = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", "local_match.py"),
         "--agent", a, "--opponent", b, "--games", str(GAMES), "--seed", "4242"],
        cwd=ROOT, capture_output=True, text=True)
    out = p.stdout + p.stderr
    m = re.search(r"win rate \(decided\):\s*([0-9.]+)", out)
    f = re.search(r"fails:\s*(\d+)", out)
    return a, b, float(m.group(1)) if m else None, int(f.group(1)) if f else -1


pairs = [(a, b) for a in AGENTS for b in OPPS]
res = {}
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for a, b, wr, fails in ex.map(run, pairs):
        res[(a, b)] = (wr, fails)
        print(f"{a:10} vs {b:18} win={wr if wr is not None else '?'} fails={fails}", flush=True)

print("\n=== matrix (agent vs opponent winrate) ===")
print("agent".ljust(10) + "".join(o.replace("work_opp_", "")[:12].rjust(14) for o in OPPS))
for a in AGENTS:
    row = a.ljust(10)
    for b in OPPS:
        wr, fails = res.get((a, b), (None, -1))
        row += (f"{wr:.2f}" if wr is not None else "?").rjust(14)
    print(row)
