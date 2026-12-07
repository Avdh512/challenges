"""Generate the combined 4-agent Kaggle notebook."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CODE = r'''# PTCG combined validation: all four official sample agents in one run.
# Runs on Kaggle compute. No competition submission is made.
import glob, importlib.util, itertools, json, os, random, sys, time, traceback, warnings
warnings.filterwarnings("ignore")

CANDIDATES = ["dp", "luc", "abo", "iono"]
META = ["opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]
OUT = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

cg_dir = None
for p in glob.glob("/kaggle/input/**/cg", recursive=True):
    if os.path.isdir(p) and (os.path.exists(os.path.join(p, "libcg.so")) or os.path.exists(os.path.join(p, "cg.dll"))):
        cg_dir = p; break
if cg_dir is None:
    for p in glob.glob("/kaggle/input/**/cg", recursive=True):
        if os.path.isdir(p): cg_dir = p; break
assert cg_dir, "cg package not found"
sys.path.insert(0, os.path.dirname(cg_dir))
log("cg:", cg_dir)

from cg.game import battle_start, battle_select, battle_finish

probe = glob.glob("/kaggle/input/**/dp/main.py", recursive=True)
assert probe, "agent dataset not found"
AGENT_ROOT = os.path.dirname(os.path.dirname(sorted(probe, key=len)[0]))
log("agent root:", AGENT_ROOT)

def load(name):
    d = os.path.join(AGENT_ROOT, name)
    spec = importlib.util.spec_from_file_location("k_" + name, os.path.join(d, "main.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    deck = [int(x) for x in open(os.path.join(d, "deck.csv")).read().split() if x.strip()]
    assert len(deck) == 60, (name, len(deck))
    return m.agent, deck

AGENTS = {}
for name in ["dp", "luc", "abo", "iono", "v4"] + META:
    try:
        AGENTS[name] = load(name); log("loaded", name)
    except Exception as exc:
        log("FAILED", name, repr(exc)); traceback.print_exc()

def run_match(a_name, b_name, games, seed=0):
    a, da = AGENTS[a_name]; b, db = AGENTS[b_name]
    random.seed(seed)
    wins = losses = draws = fails = 0; errors = []; t0 = time.time()
    for g in range(games):
        if g % 2 == 0:
            obs, start = battle_start(da, db); my_seat = 0
        else:
            obs, start = battle_start(db, da); my_seat = 1
        if obs is None:
            fails += 1; errors.append("start failed"); continue
        agent0, agent1 = (a, b) if my_seat == 0 else (b, a)
        ok = True
        for _ in range(20000):
            cur = obs.get("current") or {}
            if cur.get("result", -1) != -1: break
            sel = obs.get("select")
            if sel is None: ok = False; errors.append("select None"); break
            pi = cur.get("yourIndex", 0)
            agent = agent0 if pi == 0 else agent1
            try:
                action = agent(obs)
            except Exception as exc:
                errors.append(f"agent{pi} raised {type(exc).__name__}: {exc}"); ok = False; break
            n = len(sel.get("option") or [])
            if not isinstance(action, list):
                errors.append(f"agent{pi} bad {action!r}"); ok = False; break
            if not action and sel.get("minCount", 0) > 0:
                errors.append(f"agent{pi} empty min={sel.get('minCount')}"); ok = False; break
            if any((not isinstance(x, int)) or x < 0 or x >= n for x in action):
                errors.append(f"agent{pi} range {action} n={n}"); ok = False; break
            if len(set(action)) != len(action) or not (sel.get("minCount", 0) <= len(action) <= sel.get("maxCount", 0)):
                errors.append(f"agent{pi} count {len(action)}"); ok = False; break
            obs = battle_select(action)
        if not ok:
            fails += 1; battle_finish(); continue
        res = (obs.get("current") or {}).get("result", -1); battle_finish()
        if res == 2 or res == -1: draws += 1
        elif res == my_seat: wins += 1
        else: losses += 1
    played = max(1, wins + losses + draws)
    rec = dict(a=a_name, b=b_name, games=games, wins=wins, losses=losses, draws=draws,
               fails=fails, winrate=round(wins / played, 3), seconds=round(time.time() - t0, 1),
               errors=errors[:5])
    log(f"{a_name:6} vs {b_name:16} {wins}W {losses}L {draws}D {fails}F wr={rec['winrate']:.3f}")
    return rec

PAIRS = []
for c in CANDIDATES:
    PAIRS.append((c, "v4", 100))
    for o in META:
        PAIRS.append((c, o, 60))
for a, b in itertools.combinations(CANDIDATES, 2):
    PAIRS.append((a, b, 60))

RESULTS = []
for i, (a, b, n) in enumerate(PAIRS):
    try:
        RESULTS.append(run_match(a, b, n, seed=3000 + i))
    except Exception as exc:
        log("PAIR FAILED", a, b, repr(exc)); traceback.print_exc()

def rec_of(a, b):
    return next((r for r in RESULTS if r["a"] == a and r["b"] == b), None)

log("\n=== META MATRIX (row vs column) ===")
cols = META + ["v4"]
log("agent".ljust(8) + "".join(c.replace("opp_", "")[:12].rjust(14) for c in cols))
for a in CANDIDATES:
    row = a.ljust(8)
    for c in cols:
        r = rec_of(a, c)
        row += (f"{r['winrate']:.2f}" if r else "?").rjust(14)
    log(row)

log("\n=== ROUND ROBIN (row vs column) ===")
log("agent".ljust(8) + "".join(c.rjust(14) for c in CANDIDATES))
for a in CANDIDATES:
    row = a.ljust(8)
    for b in CANDIDATES:
        if a == b:
            row += "-".rjust(14)
        else:
            r = rec_of(a, b)
            rev = rec_of(b, a)
            if r: row += f"{r['winrate']:.2f}".rjust(14)
            elif rev: row += f"{1 - rev['winrate']:.2f}".rjust(14)
            else: row += "?".rjust(14)
    log(row)

log("\n=== COMPOSITE ===")
rows = []
for a in CANDIDATES:
    meta = [rec_of(a, o) for o in META]
    meta = [r for r in meta if r]
    meta_wr = sum(r["winrate"] * r["games"] for r in meta) / max(1, sum(r["games"] for r in meta))
    rr = []
    for b in CANDIDATES:
        if b == a: continue
        r = rec_of(a, b) or rec_of(b, a)
        if r:
            wr = r["winrate"] if r["a"] == a else 1 - r["winrate"]
            rr.append(wr)
    rr_wr = sum(rr) / max(1, len(rr))
    v4 = rec_of(a, "v4")
    v4_wr = v4["winrate"] if v4 else 0
    composite = 0.5 * meta_wr + 0.3 * rr_wr + 0.2 * v4_wr
    rows.append((composite, a, meta_wr, rr_wr, v4_wr))
for composite, a, meta_wr, rr_wr, v4_wr in sorted(rows, reverse=True):
    log(f"{a:6} composite={composite:.3f}  meta={meta_wr:.3f}  rr={rr_wr:.3f}  vs_v4={v4_wr:.3f}")

log("\nNote: these are win rates, not ladder Elo. The ladder rating can only be measured by submitting.")
with open("/kaggle/working/results.md", "w") as f:
    f.write("# PTCG combined 4-agent validation\n\n```\n" + "\n".join(OUT) + "\n```\n\n")
    f.write("```json\n" + json.dumps(RESULTS, indent=2) + "\n```\n")
log("wrote /kaggle/working/results.md")
'''

TITLE = "PTCG combined eval: all four official agents"
NOTE = "Dragapult, Lucario, Abomasnow and Iono evaluated in one run."

cells = [
    {"cell_type": "markdown", "metadata": {}, "source": [f"# {TITLE}\n", "\n", NOTE + "\n", "\n",
     "Validation only — no competition submission. Runs on Kaggle compute.\n"]},
    {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
     "source": [ln + "\n" for ln in CODE.splitlines()]},
]
nb = {"cells": cells,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}

d = os.path.join(ROOT, "kaggle_nb_all")
os.makedirs(d, exist_ok=True)
json.dump(nb, open(os.path.join(d, "eval.ipynb"), "w", encoding="utf-8"), indent=1)
meta = {
    "id": "demonislive/ptcg-eval-all",
    "title": "PTCG eval all four",
    "code_file": "eval.ipynb",
    "language": "python",
    "kernel_type": "notebook",
    "is_private": True,
    "enable_gpu": False,
    "enable_tpu": False,
    "enable_internet": True,
    "keywords": [],
    "dataset_sources": ["demonislive/ptcg-agent-eval-set", "kiyotah/cg-lib"],
    "kernel_sources": [],
    "competition_sources": ["the-pokemon-company-ptcg-ai-battle-challenge-playground"],
    "model_sources": [],
}
json.dump(meta, open(os.path.join(d, "kernel-metadata.json"), "w"), indent=2)
print("wrote", d, "code chars", len(CODE))
