import os
import shutil

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "testrun_6_2026-12-07_1650", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "testrun_6_2026-12-07_1650", "deck.csv")
OUT = os.path.join(ROOT, "challenge_1", "agents", "tuned_base")
os.makedirs(OUT, exist_ok=True)
s = open(SRC, encoding="utf-8").read()

PARAMS_BLOCK = '''UNNECESSARY = -10000000

# [TUNER] All weights the search can change. The search mutates PARAMS at runtime.
PARAMS = {
    "fez_pre_ko": 50000,
    "fez_play": 53000,
    "dreepy_play": 51000,
    "budew_play": 52000,
    "drakloak_hand": 20000,
    "no_draw_threshold": 8,
    "gust_margin": 1000,
    "dragapult_attach_bonus": 0,
    "lillie_score": 45000,
    "hammer_play": 40000,
}


def P(key):
    return PARAMS[key]
'''

changes = [
    ("UNNECESSARY = -10000000", PARAMS_BLOCK),
    ("plan_a.score - plan_b.score < GUST_MARGIN", 'plan_a.score - plan_b.score < P("gust_margin")'),
    ("""        elif id == Fezandipiti_ex:
            if pre_ko:
                score = 50000""",
     """        elif id == Fezandipiti_ex:
            if pre_ko:
                score = P("fez_pre_ko")"""),
    ("""            elif card.id == Dreepy:
                score = 51000""",
     """            elif card.id == Dreepy:
                score = P("dreepy_play")"""),
    ("""            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    score = 53000""",
     """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    score = P("fez_play")"""),
    ("""            elif card.id == Budew:
                if field_counts[Budew] == 0 and field_counts[Dragapult_ex] == 0:
                    score = 52000""",
     """            elif card.id == Budew:
                if field_counts[Budew] == 0 and field_counts[Dragapult_ex] == 0:
                    score = P("budew_play")"""),
    ("""        elif id == Drakloak:
            if can_evolve_dreepy:
                score = 20000""",
     """        elif id == Drakloak:
            if can_evolve_dreepy:
                score = P("drakloak_hand")"""),
    ("no_draw = (my_state.deckCount <= 8)", 'no_draw = (my_state.deckCount <= P("no_draw_threshold"))'),
    ("""        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                score = 45000""",
     """        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                score = P("lillie_score")"""),
    ("""            elif card.id == Crushing_Hammer:
                # Don't waste the card (and the coin flip) when there is nothing to discard
                score = 40000 if op_has_energy else -1""",
     """            elif card.id == Crushing_Hammer:
                # Don't waste the card (and the coin flip) when there is nothing to discard
                score = P("hammer_play") if op_has_energy else -1"""),
    ("""        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score""",
     """        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += P("dragapult_attach_bonus")
        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score"""),
]

for old, new in changes:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"expected 1 match, found {n} for:\n{old[:160]}")
    s = s.replace(old, new, 1)

open(os.path.join(OUT, "main.py"), "w", encoding="utf-8").write(s)
shutil.copy(DECK, os.path.join(OUT, "deck.csv"))
print("wrote", OUT)
