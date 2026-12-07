"""Local match harness for the PTCG cabt engine (Windows/Linux/macOS).

Usage:
  python tools/local_match.py --agent work --games 20 --opponent random
  python tools/local_match.py --agent work --games 20 --opponent work
  python tools/local_match.py --agent work --games 20 --opponent path/to/other_agent_dir
"""

import argparse
import importlib.util
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "work")
sys.path.insert(0, WORK)

from cg.game import battle_start, battle_select, battle_finish  # noqa: E402


def load_agent(agent_dir):
    path = os.path.join(agent_dir, "main.py")
    name = "agent_" + str(abs(hash(os.path.abspath(path))))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_deck(agent_dir):
    with open(os.path.join(agent_dir, "deck.csv"), "r", encoding="utf-8") as f:
        return [int(x) for x in f.read().splitlines() if x.strip()]


def make_random(deck):
    def agent(obs):
        if obs.get("select") is None:
            return deck
        sel = obs["select"]
        n = len(sel["option"])
        return random.sample(range(n), min(sel["maxCount"], n))

    return agent


class Stats:
    def __init__(self):
        self.decisions = 0
        self.max_dt = 0.0
        self.total_dt = 0.0
        self.errors = []
        self.reasons = {}


def run_game(agent0, agent1, deck0, deck1, stats, max_decisions=20000):
    obs, start = battle_start(deck0, deck1)
    if obs is None:
        return None, None, f"start failed: errorPlayer={start.errorPlayer} errorType={start.errorType}"

    decisions = 0
    while decisions < max_decisions:
        cur = obs.get("current") or {}
        if cur.get("result", -1) != -1:
            break
        sel = obs.get("select")
        if sel is None:
            return None, None, "select is None mid-game"
        pi = cur.get("yourIndex", 0)
        agent = agent0 if pi == 0 else agent1
        t0 = time.perf_counter()
        try:
            action = agent(obs)
        except Exception as exc:
            stats.errors.append(f"agent{pi} raised {type(exc).__name__}: {exc}")
            return None, None, f"agent{pi} raised {type(exc).__name__}: {exc}"
        dt = time.perf_counter() - t0
        stats.decisions += 1
        stats.total_dt += dt
        stats.max_dt = max(stats.max_dt, dt)
        try:
            n = len(sel["option"])
            if not isinstance(action, list):
                raise ValueError(f"bad action type: {action!r}")
            if not action and sel["minCount"] > 0:
                raise ValueError(f"empty action but minCount={sel['minCount']}")
            if any((not isinstance(a, int)) or a < 0 or a >= n for a in action):
                raise ValueError(f"out of range action {action} (n={n})")
            if len(set(action)) != len(action):
                raise ValueError(f"duplicate action {action}")
            if not (sel["minCount"] <= len(action) <= sel["maxCount"]):
                raise ValueError(f"count {len(action)} not in [{sel['minCount']},{sel['maxCount']}]")
        except Exception as exc:
            stats.errors.append(f"agent{pi} illegal: {exc}")
            return None, None, f"agent{pi} illegal: {exc}"
        obs = battle_select(action)
        decisions += 1
    else:
        return None, None, "decision limit hit"

    result = (obs.get("current") or {}).get("result", -1)
    reason = None
    for lg in reversed(obs.get("logs") or []):
        if lg.get("type") == 23:  # RESULT
            reason = lg.get("reason")
            break
    stats.reasons[reason] = stats.reasons.get(reason, 0) + 1
    battle_finish()
    return result, reason, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", default="work")
    ap.add_argument("--opponent", default="random")
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    random.seed(args.seed)
    my_dir = args.agent if os.path.isabs(args.agent) else os.path.join(ROOT, args.agent)
    me = load_agent(my_dir)
    my_deck = load_deck(my_dir)

    if args.opponent == "random":
        opp = make_random(my_deck)
        opp_deck = my_deck
    else:
        opp_dir = args.opponent if os.path.isabs(args.opponent) else os.path.join(ROOT, args.opponent)
        opp_mod = load_agent(opp_dir)
        opp = opp_mod.agent
        opp_deck = load_deck(opp_dir)

    stats = Stats()
    wins = losses = draws = fails = 0
    our_deckouts = 0
    opp_deckouts = 0
    blame = {0: [0, 0], 1: [0, 0]}  # seat -> [wins, losses]
    t0 = time.time()
    for g in range(args.games):
        if g % 2 == 0:
            res, reason, err = run_game(me.agent, opp, my_deck, opp_deck, stats)
            my_seat = 0
        else:
            res, reason, err = run_game(opp, me.agent, opp_deck, my_deck, stats)
            my_seat = 1
        if err:
            fails += 1
            print(f"game {g}: FAIL ({err})")
            continue
        if reason == 2:
            if res == my_seat:
                opp_deckouts += 1
            else:
                our_deckouts += 1
        if res == my_seat:
            wins += 1
            blame[my_seat][0] += 1
            print(f"game {g}: WIN (reason {reason})")
        elif res == 2 or res == -1:
            draws += 1
            print(f"game {g}: draw")
        else:
            losses += 1
            blame[my_seat][1] += 1
            print(f"game {g}: loss (reason {reason})")

    played = max(1, wins + losses + draws)
    print("\n=== summary ===")
    print(f"games: {args.games}  wins: {wins}  losses: {losses}  draws: {draws}  fails: {fails}")
    print(f"win rate (decided): {wins / played:.3f}")
    print(f"by seat: seat0 {blame[0][0]}-{blame[0][1]}  seat1 {blame[1][0]}-{blame[1][1]}")
    print(f"deck-outs: ours={our_deckouts} opp={opp_deckouts}")
    print(f"decisions: {stats.decisions}  avg/game: {stats.decisions / max(1, args.games):.1f}")
    print(f"decision ms: avg {1000 * stats.total_dt / max(1, stats.decisions):.2f}  max {1000 * stats.max_dt:.2f}")
    print(f"wall: {time.time() - t0:.1f}s")
    print("reasons:", stats.reasons)
    if stats.errors:
        print("errors:")
        for e in stats.errors[:20]:
            print("  -", e)


if __name__ == "__main__":
    main()
