"""Generate 4 Kaggle notebooks, one per official sample agent, and push them."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CODE = r'''# PTCG validation: official __TARGET__ agent vs the current meta field.
# Runs entirely on Kaggle compute. Uses no competition submissions.
import glob, importlib.util, json, os, random, sys, time, traceback, warnings
warnings.filterwarnings("ignore")

TARGET = "__TARGET__"
OUT = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

# locate the competition engine (cg-lib dataset)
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
for name in ["dp", "luc", "abo", "iono", "v4", "opp_crustle", "opp_abomasnow",
             "opp_ogerpon", "opp_alakazam", "opp_lucario"]:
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
    log(f"{a_name:8} vs {b_name:16} {wins}W {losses}L {draws}D {fails}F wr={rec['winrate']:.3f}")
    return rec

OPPS = ["opp_crustle", "opp_abomasnow", "opp_ogerpon", "opp_alakazam", "opp_lucario"]
PAIRS = [(TARGET, "v4", 120)] + [(TARGET, o, 80) for o in OPPS]
if TARGET != "dp": PAIRS.append((TARGET, "dp", 100))
if TARGET != "luc": PAIRS.append((TARGET, "luc", 100))

RESULTS = []
for i, (a, b, n) in enumerate(PAIRS):
    try:
        RESULTS.append(run_match(a, b, n, seed=2000 + i))
    except Exception as exc:
        log("PAIR FAILED", a, b, repr(exc)); traceback.print_exc()

log("\n=== SUMMARY: " + TARGET + " ===")
log("agent".ljust(10) + "".join(o.replace("opp_", "")[:12].rjust(14) for o in OPPS + ["v4"]))
row = TARGET.ljust(10)
for o in OPPS + ["v4"]:
    rec = next((r for r in RESULTS if r["a"] == TARGET and r["b"] == o), None)
    row += (f"{rec['winrate']:.2f}" if rec else "?").rjust(14)
log(row)

with open("/kaggle/working/results.md", "w") as f:
    f.write("# PTCG eval: official " + TARGET + "\n\n```\n" + "\n".join(OUT) + "\n```\n\n")
    f.write("```json\n" + json.dumps(RESULTS, indent=2) + "\n```\n")
log("wrote /kaggle/working/results.md")
'''

TITLES = {
    "dp": ("PTCG eval Dragapult", "Official Dragapult ex sample agent"),
    "luc": ("PTCG eval Lucario", "Official Mega Lucario ex sample agent"),
    "abo": ("PTCG eval Abomasnow", "Official Mega Abomasnow ex sample agent"),
    "iono": ("PTCG eval Iono", "Official Iono sample agent"),
}


def ipynb(code, title, note):
    cells = [
        {"cell_type": "markdown", "metadata": {}, "source": [f"# {title}\n", "\n", f"{note}\n", "\n",
         "Validation only — no competition submission is made. Runs on Kaggle compute.\n"]},
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
         "source": [ln + "\n" for ln in code.splitlines()]},
    ]
    return {"cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


for target, (title, note) in TITLES.items():
    d = os.path.join(ROOT, f"kaggle_nb_{target}")
    os.makedirs(d, exist_ok=True)
    code = CODE.replace("__TARGET__", target)
    with open(os.path.join(d, "eval.ipynb"), "w", encoding="utf-8") as f:
        json.dump(ipynb(code, title, note), f, indent=1)
    meta = {
        "id": f"demonislive/ptcg-eval-{target}",
        "title": title,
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
    with open(os.path.join(d, "kernel-metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("wrote", d)
