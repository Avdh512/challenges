"""Analyze downloaded ladder replays: outcome, loss cause, opponent archetype."""
import glob
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "work"))

from cg.api import all_card_data  # noqa: E402

CT = {c.cardId: c for c in all_card_data()}
MY_NAME = "Demon IsLive"


def name(cid):
    c = CT.get(cid)
    return c.name if c else str(cid)


def is_pokemon(cid):
    c = CT.get(cid)
    return c is not None and int(c.cardType) == 0


def analyze(path):
    d = json.load(open(path, encoding="utf-8"))
    agents = [a.get("Name") for a in d.get("info", {}).get("Agents", [])]
    me = 0 if agents and agents[0] == MY_NAME else 1
    if me == 1 and not (agents and agents[1] == MY_NAME):
        me = None
    rewards = d.get("rewards") or [0, 0]
    statuses = d.get("statuses") or ["?", "?"]
    # initial decks at step 1
    decks = [None, None]
    try:
        for i in (0, 1):
            act = d["steps"][1][i].get("action")
            if isinstance(act, list) and len(act) == 60:
                decks[i] = act
    except Exception:
        pass
    # final observation for each player
    final = [None, None]
    for t in range(len(d["steps"]) - 1, -1, -1):
        for i in (0, 1):
            if final[i] is not None:
                continue
            obs = d["steps"][t][i].get("observation") or {}
            cur = obs.get("current") or {}
            if cur.get("players"):
                final[i] = cur
        if all(x is not None for x in final):
            break

    def board(p):
        return len([x for x in (p.get("active") or []) if x]) + len([x for x in (p.get("bench") or []) if x])

    info = {"ep": d.get("info", {}).get("EpisodeId"), "rounds": None, "me": me}
    info["result"] = "?" if me is None else ("win" if rewards[me] == 1 else ("loss" if rewards[me] == -1 else "draw"))
    if final[me]:
        p = final[me]["players"][me]
        o = final[me]["players"][1 - me]
        info["my"] = dict(deck=p.get("deckCount"), prize=len(p.get("prize") or []), board=board(p))
        info["op"] = dict(deck=o.get("deckCount"), prize=len(o.get("prize") or []), board=board(o))
        info["round"] = final[me].get("round")
        # loss cause
        if info["result"] == "loss":
            if p.get("deckCount") == 0:
                info["cause"] = "deckout"
            elif board(p) == 0:
                info["cause"] = "boardwipe"
            elif len(p.get("prize") or []) == 0:
                info["cause"] = "prizes"
            else:
                info["cause"] = "other"
        elif info["result"] == "win":
            if o.get("deckCount") == 0:
                info["cause"] = "op_deckout"
            elif board(o) == 0:
                info["cause"] = "op_boardwipe"
            elif len(o.get("prize") or []) == 0:
                info["cause"] = "op_prizes"
            else:
                info["cause"] = "other"
    info["status"] = statuses
    # opponent archetype = top pokemon names in their deck
    opp = 1 - me if me is not None else 1
    if decks[opp]:
        mons = [name(c) for c in decks[opp] if is_pokemon(c)]
        info["op_deck"] = Counter(mons).most_common(4)
    if decks[me]:
        info["my_deck_len"] = len(decks[me])
    return info


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "replays_analysis")
    rows = [analyze(p) for p in glob.glob(os.path.join(folder, "episode-*-replay.json"))]
    rows = [r for r in rows if r.get("me") is not None]
    rows.sort(key=lambda r: r["ep"])
    wins = sum(1 for r in rows if r["result"] == "win")
    losses = sum(1 for r in rows if r["result"] == "loss")
    print(f"games {len(rows)}  wins {wins}  losses {losses}  winrate {wins/max(1,wins+losses):.3f}\n")
    print("LOSS CAUSES:", Counter(r.get("cause", "?") for r in rows if r["result"] == "loss"))
    print("WIN CAUSES: ", Counter(r.get("cause", "?") for r in rows if r["result"] == "win"))
    print()
    for r in rows:
        op = ", ".join(f"{n}x{c}" for n, c in (r.get("op_deck") or [])[:3])
        print(f"{r['ep']} {r['result']:4} {r.get('cause','?'):12} rd={r.get('round')} "
              f"my[deck={r.get('my',{}).get('deck')} bd={r.get('my',{}).get('board')}] "
              f"op[deck={r.get('op',{}).get('deck')} bd={r.get('op',{}).get('board')}] | {op}")


if __name__ == "__main__":
    main()
