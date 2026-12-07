import datetime
import os
import shutil

ROOT = r"C:\Users\avdh\challenges"
BASE = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "benchmarks", "official", "dp", "main.py")
DECK = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "benchmarks", "official", "dp", "deck.csv")
TS = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d_%H%M")

COMMON = [
    ("""        elif id == Fezandipiti_ex:
            if pre_ko:
                score = 50000""",
     """        elif id == Fezandipiti_ex:
            if pre_ko:
                # [OURS] was 50000; lower so the line/items come first
                score = 15000"""),
    ("""            if card.id == Dreepy:
                score = 51000""",
     """            if card.id == Dreepy:
                # [OURS] was 51000; prioritize the line
                score = 54000"""),
    ("""            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    score = 53000""",
     """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] was 53000; lower so Dreepy/items win
                    score = 35000"""),
    ("""        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score""",
     """        # [OURS] prioritize energy on Dragapult until it can attack
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 25000
        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score"""),
    ("""            if pokemon.id == Dreepy:
                score += 30000""",
     """            if pokemon.id == Dreepy:
                # [OURS] keep 30000; raising it regresses attach-vs-evolve
                score += 30000"""),
    ("""    no_draw = (my_state.deckCount <= 8)  # Whether to restrict actions that reduce the deck""",
     """    # [OURS] was 8; 12 stops deck-outs earlier
    no_draw = (my_state.deckCount <= 12)"""),
    ("""        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                score = 45000""",
     """        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                # [OURS] don't draw into a deck-out
                score = 45000 if my_state.deckCount > 10 else UNNECESSARY"""),
    ("""        elif id == Rare_Candy:
            if no_more_dex:
                score = UNNECESSARY""",
     """        elif id == Rare_Candy:
            # [OURS] item lock also blocks Rare Candy
            if no_more_dex or no_item:
                score = UNNECESSARY"""),
    ("""            elif card.id == Rare_Candy:
                if no_more_dex:
                    score = -1""",
     """            elif card.id == Rare_Candy:
                # [OURS] item lock also blocks Rare Candy
                if no_more_dex or no_item:
                    score = -1"""),
]

VARIANTS = {
    "testrun_1": {
        "desc": "Balanced: Fez/Dreepy priority, Dragapult energy, deck-out guard, item lock.",
        "extra": [],
    },
    "testrun_2": {
        "desc": "Aggressive tempo: even more Dreepy/Budew/Drakloak, less Fez, lower deck guard.",
        "extra": [
            ("""            if card.id == Dreepy:
                # [OURS] was 51000; prioritize the line
                score = 54000""",
             """            if card.id == Dreepy:
                # [OURS] aggressive tempo: was 51000
                score = 56000"""),
            ("""            elif card.id == Budew:
                if field_counts[Budew] == 0 and field_counts[Dragapult_ex] == 0:
                    score = 52000""",
             """            elif card.id == Budew:
                if field_counts[Budew] == 0 and field_counts[Dragapult_ex] == 0:
                    # [OURS] aggressive tempo: was 52000
                    score = 56000"""),
            ("""        elif id == Drakloak:
            if can_evolve_dreepy:
                score = 20000""",
             """        elif id == Drakloak:
            if can_evolve_dreepy:
                # [OURS] aggressive tempo: was 20000
                score = 26000"""),
            ("""            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] was 53000; lower so Dreepy/items win
                    score = 35000""",
             """            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] aggressive tempo: was 53000
                    score = 30000"""),
            ("""        # [OURS] prioritize energy on Dragapult until it can attack
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 25000""",
             """        # [OURS] aggressive tempo: prioritize energy on Dragapult
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 30000"""),
            ("""    # [OURS] was 8; 12 stops deck-outs earlier
    no_draw = (my_state.deckCount <= 12)""",
             """    # [OURS] aggressive tempo: was 8
    no_draw = (my_state.deckCount <= 10)"""),
        ],
    },
    "testrun_3": {
        "desc": "Defensive consistency: earlier deck guard, less Fez investment, fewer coin flips.",
        "extra": [
            ("""    # [OURS] was 8; 12 stops deck-outs earlier
    no_draw = (my_state.deckCount <= 12)""",
             """    # [OURS] defensive: was 8
    no_draw = (my_state.deckCount <= 14)"""),
            ("""                score = 45000 if my_state.deckCount > 10 else UNNECESSARY""",
             """                score = 45000 if my_state.deckCount > 12 else UNNECESSARY"""),
            ("""            elif card.id == Crushing_Hammer:
                score = 40000""",
             """            elif card.id == Crushing_Hammer:
                # [OURS] defensive: don't over-commit to coin flips
                score = 20000"""),
            ("""        elif pokemon.id == Meowth_ex or pokemon.id == Fezandipiti_ex or pokemon.id == Latias_ex:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                if bench_attacker or field_counts[Budew] >= 1:
                    return 22000
                else:
                    return 18000""",
             """        elif pokemon.id == Meowth_ex or pokemon.id == Fezandipiti_ex or pokemon.id == Latias_ex:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                # [OURS] defensive: less energy investment in the utility Pokémon
                if bench_attacker or field_counts[Budew] >= 1:
                    return 12000
                else:
                    return 10000"""),
        ],
    },
    "testrun_4": {
        "desc": "Wall-breaker: Boss when bench counters are live, Phantom Dive over Jet Headbutt vs Crustle.",
        "extra": [
            ("""        elif id == Boss_Orders:
            if plan_a.attack > 0:
                score = 60000""",
             """        elif id == Boss_Orders:
            # [OURS] wall-breaker: also gust when the bench-counter plan is live
            if plan_a.attack > 0 or len(plan_b.counter) > 0:
                score = 60000"""),
            ("""        elif o.type == OptionType.ATTACK:
            score = o.attackId""",
             """        elif o.type == OptionType.ATTACK:
            # [OURS] wall-breaker: Phantom Dive's bench counters still work vs Crustle
            active = op_state.active[0] if op_state.active else None
            if active is None:
                score = o.attackId
            elif o.attackId == 154:  # Phantom Dive
                score = 1000 + (0 if no_damage_dex(active.id) else 200) + 60
            elif o.attackId == 153:  # Jet Headbutt
                score = 1000 + (0 if no_damage_dex(active.id) else 70)
            else:
                score = o.attackId"""),
        ],
    },
    "testrun_5": {
        "desc": "Prize race: score attacks by effective damage and KO/prize value.",
        "extra": [
            ("""        elif o.type == OptionType.ATTACK:
            score = o.attackId""",
             """        elif o.type == OptionType.ATTACK:
            # [OURS] prize race: prefer the attack that KOs; value prizes
            active = op_state.active[0] if op_state.active else None
            if active is None:
                score = o.attackId
            else:
                dmg = 0 if no_damage_dex(active.id) else (200 if o.attackId == 154 else 70 if o.attackId == 153 else 0)
                score = 1000 + dmg
                if active.hp <= dmg:
                    score += 2500 + prize_count(active, True) * 200"""),
        ],
    },
}


def apply(text, pairs):
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            raise SystemExit(f"expected 1 match, found {n} for:\n{old[:160]}")
        text = text.replace(old, new, 1)
    return text


base = open(BASE, encoding="utf-8").read()
for name, spec in VARIANTS.items():
    d = os.path.join(ROOT, "challenges", "ptcg-ai-battle", "agents", f"{name}_{TS}")
    os.makedirs(d, exist_ok=True)
    text = apply(base, COMMON)
    text = apply(text, spec["extra"])
    open(os.path.join(d, "main.py"), "w", encoding="utf-8").write(text)
    shutil.copy(DECK, os.path.join(d, "deck.csv"))
    print("wrote", name, TS, spec["desc"])

print("TS", TS)
