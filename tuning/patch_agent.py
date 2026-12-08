"""
patch_agent.py  --  python patch_agent.py main.py main_tunable.py

Turns your hand-written Dragapult agent into a TUNABLE agent without changing its
default behaviour:

  1. Layer P : ~32 magic numbers (the priorities / thresholds) become entries of a
               dict P. Defaults == your current numbers, so with no params file the
               agent plays exactly like testrun_1.
  2. Layer R : a small linear "residual" (weights + biases) is added on top of the
               heuristic score of every option. All zeros by default = no change.

Params are read (first file found) from:
    $PTCG_PARAMS, <dir of main>/params.json, /kaggle_simulations/agent/params.json, ./params.json
Format: {"P": {name: value, ...}, "R": {key: value, ...}}

Every replacement must match EXACTLY ONCE or the script aborts, so it can never
silently produce a half-patched agent.
"""
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "main.py"
DST = sys.argv[2] if len(sys.argv) > 2 else "main_tunable.py"

TUNABLE_BLOCK = r'''
# ===================== TUNABLE LAYER (added by patch_agent.py) =====================
import json as _json

P = {
    "fez_hand_preko": 15000, "stamp_hand_preko": 80000, "poffin_hand": 35000,
    "boss_hand": 60000, "crispin_hand_a": 55000, "crispin_hand_b": 25000,
    "lillie_hand": 45000, "lillie_deck_min": 10, "no_draw_deck": 12,
    "plan_multi_pen": 1200, "plan_one_pen": 300, "plan_zero_bonus": 1200,
    "attach_base": 20000, "attach_dex_bonus": 25000,
    "dreepy_play": 54000, "fez_play": 35000, "latias_play": 51000, "budew_play": 52000,
    "rare_candy_play": 75000, "stamp_play": 15000, "stretcher_play": 42000,
    "hammer_play": 40000, "boss_play": 35000, "lillie_play": 14000,
    "poffin_play": 46000, "ultra_play": 44000, "pad_play": 45000,
    "support_play": 35000, "evolve_dreepy": 30000, "evolve_other": 70000,
    "ability": 40000, "retreat": 10000,
}
RES_SCALE = 10000.0   # 1.0 of residual == 10000 heuristic points


def _residual_keys():
    keys = ["BIAS_TYPE|" + t.name for t in OptionType]
    keys += ["BIAS_CTX|" + c.name for c in SelectContext]
    for t in ("PLAY", "ATTACH", "EVOLVE", "CARD"):
        keys += [t + "|" + str(cid) for cid in sorted(set(my_deck))]
    return keys


RESIDUAL_KEYS = _residual_keys()
R = {}


def _load_tuned():
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "."
    for p in (os.environ.get("PTCG_PARAMS"), os.path.join(here, "params.json"),
              "/kaggle_simulations/agent/params.json", "params.json"):
        if p and os.path.exists(p):
            try:
                with open(p) as f:
                    return _json.load(f)
            except Exception:
                pass
    return {}


_tuned = _load_tuned()
for _k, _v in _tuned.get("P", {}).items():
    if _k in P:
        P[_k] = type(P[_k])(_v)
for _k, _v in _tuned.get("R", {}).items():
    if _k in RESIDUAL_KEYS:
        R[_k] = float(_v)


def _option_card_id(obs, o, my_index):
    try:
        t = o.type.name
        if t == "PLAY":
            c = get_card(obs, AreaType.HAND, o.index, my_index)
        elif t == "ATTACH":
            c = get_card(obs, o.area, o.index, my_index)
        elif t == "EVOLVE":
            c = get_card(obs, o.inPlayArea, o.inPlayIndex, my_index)
        elif t == "CARD":
            c = get_card(obs, o.area, o.index, o.playerIndex)
        else:
            return None
        return None if c is None else c.id
    except Exception:
        return None


def apply_residual(scores, obs, my_index):
    """score_i += RES_SCALE * (bias_type + bias_context + w[type|card]).
    Hard vetoes (negative heuristic scores) are never touched."""
    if not R:
        return scores
    try:
        ctx = obs.select.context.name
        out = []
        for o, base in zip(obs.select.option, scores):
            if base < 0:
                out.append(base)
                continue
            t = o.type.name
            adj = R.get("BIAS_TYPE|" + t, 0.0) + R.get("BIAS_CTX|" + ctx, 0.0)
            cid = _option_card_id(obs, o, my_index)
            if cid is not None:
                adj += R.get(t + "|" + str(cid), 0.0)
            adj = max(-5.0, min(5.0, adj))
            out.append(base + RES_SCALE * adj)
        return out
    except Exception:
        return scores
# ===================================================================================
'''

REPLACEMENTS = [
    ("UNNECESSARY = -10000000\n", "UNNECESSARY = -10000000\n" + TUNABLE_BLOCK),

    # ---- hand_score ----
    ("                # [OURS] was 50000; lower so the line/items come first\n                score = 15000",
     "                score = P['fez_hand_preko']"),
    ("        elif id == Unfair_Stamp:\n            if pre_ko:\n                score = 80000",
     "        elif id == Unfair_Stamp:\n            if pre_ko:\n                score = P['stamp_hand_preko']"),
    ("                if count >= 2:\n                    score = 35000",
     "                if count >= 2:\n                    score = P['poffin_hand']"),
    ("            if plan_a.attack > 0:\n                score = 60000",
     "            if plan_a.attack > 0:\n                score = P['boss_hand']"),
    ("                    score = 55000\n                else:\n                    score = 25000",
     "                    score = P['crispin_hand_a']\n                else:\n                    score = P['crispin_hand_b']"),
    ("                score = 45000 if my_state.deckCount > 10 else UNNECESSARY",
     "                score = P['lillie_hand'] if my_state.deckCount > P['lillie_deck_min'] else UNNECESSARY"),
    ("no_draw = (my_state.deckCount <= 12)", "no_draw = (my_state.deckCount <= P['no_draw_deck'])"),

    # ---- main_option_proc (knockout planning) ----
    ("                            score -= 1200\n                    elif prize == 1:\n                        score -= 300\n                    else:\n                        score += 1200",
     "                            score -= P['plan_multi_pen']\n                    elif prize == 1:\n                        score -= P['plan_one_pen']\n                    else:\n                        score += P['plan_zero_bonus']"),

    # ---- attach_score ----
    ("        score = 20000\n        if energy_count >= 2:", "        score = P['attach_base']\n        if energy_count >= 2:"),
    ("        if pokemon.id == Dragapult_ex and energy_count < 2:\n            score += 25000",
     "        if pokemon.id == Dragapult_ex and energy_count < 2:\n            score += P['attach_dex_bonus']"),

    # ---- OptionType.PLAY ----
    ("                # [OURS] was 51000; prioritize the line\n                score = 54000", "                score = P['dreepy_play']"),
    ("                    # [OURS] was 53000; lower so Dreepy/items win\n                    score = 35000", "                    score = P['fez_play']"),
    ("score = 51000", "score = P['latias_play']"),
    ("score = 52000", "score = P['budew_play']"),
    ("score = 75000", "score = P['rare_candy_play']"),
    ("            elif card.id == Unfair_Stamp:\n                score = 15000",
     "            elif card.id == Unfair_Stamp:\n                score = P['stamp_play']"),
    ("                if card_score >= 18000:\n                    score = 42000",
     "                if card_score >= 18000:\n                    score = P['stretcher_play']"),
    ("            elif card.id == Crushing_Hammer:\n                score = 40000",
     "            elif card.id == Crushing_Hammer:\n                score = P['hammer_play']"),
    ("            elif card.id == Boss_Orders:\n                if card.id == use_support:\n                    score = 35000",
     "            elif card.id == Boss_Orders:\n                if card.id == use_support:\n                    score = P['boss_play']"),
    ("score = 14000", "score = P['lillie_play']"),
    ("score = 46000", "score = P['poffin_play']"),
    ("score = 44000", "score = P['ultra_play']"),
    ("                if deck_counts[Dreepy] + deck_counts[Drakloak] > 0:\n                    score = 45000",
     "                if deck_counts[Dreepy] + deck_counts[Drakloak] > 0:\n                    score = P['pad_play']"),
    ("            elif card.id == Crispin or card.id == Brock_Scouting:\n                if card.id == use_support:\n                    score = 35000",
     "            elif card.id == Crispin or card.id == Brock_Scouting:\n                if card.id == use_support:\n                    score = P['support_play']"),

    # ---- EVOLVE / ABILITY / RETREAT ----
    ("                # [OURS] keep 30000; raising it regresses attach-vs-evolve\n                score += 30000",
     "                score += P['evolve_dreepy']"),
    ("                score += 70000", "                score += P['evolve_other']"),
    ("            elif card.id == 1267:  # Lumiose City\n                score = 1\n            else:\n                score = 40000",
     "            elif card.id == 1267:  # Lumiose City\n                score = 1\n            else:\n                score = P['ability']"),
    ("            if do_switch:\n                score = 10000", "            if do_switch:\n                score = P['retreat']"),

    # ---- residual hook just before the final sort ----
    ("    output = []\n    if len(scores) >= 1:",
     "    scores = apply_residual(scores, obs, my_index)\n    output = []\n    if len(scores) >= 1:"),
]


def main():
    with open(SRC, "r") as f:
        src = f.read()
    for i, (old, new) in enumerate(REPLACEMENTS):
        n = src.count(old)
        if n != 1:
            sys.exit(f"[patch {i}] expected exactly 1 match, found {n} for:\n{old!r}")
        src = src.replace(old, new)
    with open(DST, "w") as f:
        f.write(src)
    print(f"OK: wrote {DST}  ({len(REPLACEMENTS)} edits applied)")


if __name__ == "__main__":
    main()
