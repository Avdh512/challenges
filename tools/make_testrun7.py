import datetime
import os
import shutil

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "testrun_6_2026-12-07_1650", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "testrun_6_2026-12-07_1650", "deck.csv")
TS = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d_%H%M")
NAME = f"testrun_7_{TS}"
OUT = os.path.join(ROOT, "challenge_1", "agents", NAME)
os.makedirs(OUT, exist_ok=True)
s = open(SRC, encoding="utf-8").read()

changes = [
    # testrun_1 balanced weights on top of testrun_6's engineering fixes
    ("""        elif id == Fezandipiti_ex:
            if pre_ko:
                score = 50000""",
     """        elif id == Fezandipiti_ex:
            if pre_ko:
                # [OURS] balanced: was 50000
                score = 15000"""),
    ("""            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    score = 53000""",
     """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] balanced: was 53000
                    score = 35000"""),
    ("""            elif card.id == Dreepy:
                score = 51000""",
     """            elif card.id == Dreepy:
                # [OURS] balanced: was 51000
                score = 54000"""),
    ("""        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score""",
     """        # [OURS] balanced: power Dragapult first
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 25000
        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score"""),
    ("""    no_draw = (my_state.deckCount <= 8)  # Whether to restrict actions that reduce the deck""",
     """    # [OURS] balanced: was 8
    no_draw = (my_state.deckCount <= 12)"""),
    ("""        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                score = 45000""",
     """        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                # [OURS] balanced: don't draw into a deck-out
                score = 45000 if my_state.deckCount > 10 else UNNECESSARY"""),
    ("""        elif id == Rare_Candy:
            if no_more_dex:
                score = UNNECESSARY""",
     """        elif id == Rare_Candy:
            # [OURS] balanced: item lock blocks Rare Candy
            if no_more_dex or no_item:
                score = UNNECESSARY"""),
    ("""            elif card.id == Rare_Candy:
                if no_more_dex:
                    score = -1""",
     """            elif card.id == Rare_Candy:
                # [OURS] balanced: item lock blocks Rare Candy
                if no_more_dex or no_item:
                    score = -1"""),
]

for old, new in changes:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"expected 1 match, found {n} for:\n{old[:160]}")
    s = s.replace(old, new, 1)

open(os.path.join(OUT, "main.py"), "w", encoding="utf-8").write(s)
shutil.copy(DECK, os.path.join(OUT, "deck.csv"))
print("wrote", NAME)
