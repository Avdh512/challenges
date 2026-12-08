"""
evaluate.py -- shared harness for tune_es.py and tune_cem.py.

Wired to the competition's cg engine (battle_start / battle_select / battle_finish).
"""
import importlib.util
import json
import os
import random
import tempfile
from concurrent.futures import ProcessPoolExecutor


def load_agent(main_path, params, tag):
    """Import `main_path` as a fresh module whose params come from `params` (dict)."""
    d = tempfile.mkdtemp(prefix="ptcg_")
    pp = os.path.join(d, "params.json")
    with open(pp, "w") as f:
        json.dump(params or {}, f)
    os.environ["PTCG_PARAMS"] = pp
    name = f"ptcg_{tag}_{os.getpid()}_{random.randrange(10**9)}"
    spec = importlib.util.spec_from_file_location(name, os.path.abspath(main_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_game(me, opp, seed, a_first):
    """me/opp are loaded modules. Returns 1.0 (me wins) / 0.5 draw / 0.0 loss."""
    from cg.game import battle_start, battle_select, battle_finish

    deck_me = getattr(me, "my_deck", None) or getattr(me, "MY_DECK", None)
    deck_opp = getattr(opp, "my_deck", None) or getattr(opp, "MY_DECK", None)
    if deck_me is None or deck_opp is None:
        return 0.5

    if a_first:
        obs, start = battle_start(deck_me, deck_opp)
        my_seat = 0
    else:
        obs, start = battle_start(deck_opp, deck_me)
        my_seat = 1
    if obs is None:
        return 0.5

    a0, a1 = (me.agent, opp.agent) if my_seat == 0 else (opp.agent, me.agent)
    ok = True
    for _ in range(20000):
        cur = obs.get("current") or {}
        if cur.get("result", -1) != -1:
            break
        sel = obs.get("select")
        if sel is None:
            ok = False
            break
        pi = cur.get("yourIndex", 0)
        agent = a0 if pi == 0 else a1
        try:
            action = agent(obs)
        except Exception:
            ok = False
            break
        n = len(sel.get("option") or [])
        if not isinstance(action, list) or (not action and sel.get("minCount", 0) > 0):
            ok = False
            break
        if any((not isinstance(x, int)) or x < 0 or x >= n for x in action):
            ok = False
            break
        if len(set(action)) != len(action) or not (sel.get("minCount", 0) <= len(action) <= sel.get("maxCount", 0)):
            ok = False
            break
        obs = battle_select(action)

    if not ok:
        battle_finish()
        return 0.5
    res = (obs.get("current") or {}).get("result", -1)
    battle_finish()
    if res == 2 or res == -1:
        return 0.5
    return 1.0 if res == my_seat else 0.0


def _eval_job(job):
    main_path, params, opponents, seeds = job
    me = load_agent(main_path, params, "me")
    total, n = 0.0, 0
    for opp_path, opp_params in opponents:
        opp = load_agent(opp_path, opp_params, "opp")
        for k, s in enumerate(seeds):
            total += run_game(me, opp, s, a_first=(k % 2 == 0))
            n += 1
    return total / max(1, n)


def evaluate_population(main_path, params_list, opponents, seeds, workers=4):
    """Win rate of every candidate against every opponent, on the SAME seeds."""
    jobs = [(main_path, p, opponents, seeds) for p in params_list]
    if workers <= 1:
        return [_eval_job(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_eval_job, jobs))


def save_params(path, params):
    with open(path, "w") as f:
        json.dump(params, f, indent=1)
