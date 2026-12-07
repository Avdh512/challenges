import os

p = r"C:\Users\avdh\challenges\challenges\ptcg-ai-battle\agents\dp_v1\main.py"
s = open(p, encoding="utf-8").read()

changes = [
    # Batch 1: pilot fixes
    (
        """        elif id == Fezandipiti_ex:
            if pre_ko:
                score = 50000""",
        """        elif id == Fezandipiti_ex:
            if pre_ko:
                # [OURS] was 50000; lower so the line/items come first
                score = 15000""",
    ),
    (
        """            if card.id == Dreepy:
                score = 51000""",
        """            if card.id == Dreepy:
                # [OURS] was 51000; prioritize the line
                score = 54000""",
    ),
    (
        """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    score = 53000""",
        """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] was 53000; lower so Dreepy/items win
                    score = 35000""",
    ),
    (
        """        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score""",
        """        # [OURS] prioritize energy on Dragapult until it can attack
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 25000
        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score""",
    ),
    (
        """            if pokemon.id == Dreepy:
                score += 30000""",
        """            if pokemon.id == Dreepy:
                # [OURS] keep 30000; raising it regresses attach-vs-evolve
                score += 30000""",
    ),
    # Batch 2: safety
    (
        """    no_draw = (my_state.deckCount <= 8)  # Whether to restrict actions that reduce the deck""",
        """    # [OURS] was 8; 12 stops deck-outs earlier
    no_draw = (my_state.deckCount <= 12)""",
    ),
    (
        """        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                score = 45000""",
        """        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                # [OURS] don't draw into a deck-out
                score = 45000 if my_state.deckCount > 10 else UNNECESSARY""",
    ),
    (
        """        elif id == Rare_Candy:
            if no_more_dex:
                score = UNNECESSARY""",
        """        elif id == Rare_Candy:
            # [OURS] item lock also blocks Rare Candy
            if no_more_dex or no_item:
                score = UNNECESSARY""",
    ),
    (
        """            elif card.id == Rare_Candy:
                if no_more_dex:
                    score = -1""",
        """            elif card.id == Rare_Candy:
                # [OURS] item lock also blocks Rare Candy
                if no_more_dex or no_item:
                    score = -1""",
    ),
]

for old, new in changes:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"expected 1 match, found {n} for:\n{old[:120]}")
    s = s.replace(old, new, 1)

open(p, "w", encoding="utf-8").write(s)
print("applied", len(changes), "changes")
