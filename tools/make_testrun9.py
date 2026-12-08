import datetime
import os
import shutil

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "testrun_7_2026-12-08_1349", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "testrun_7_2026-12-08_1349", "deck.csv")
TS = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d_%H%M")
NAME = f"testrun_9_{TS}"
OUT = os.path.join(ROOT, "challenge_1", "agents", NAME)
os.makedirs(OUT, exist_ok=True)
s = open(SRC, encoding="utf-8").read()

changes = [
    # defensive profile from testrun_3, on top of testrun_7 (balanced + 9 fixes)
    ("""    # [OURS] balanced: was 8
    no_draw = (my_state.deckCount <= 12)""",
     """    # [OURS] defensive: was 8
    no_draw = (my_state.deckCount <= 14)"""),
    ("""                score = 45000 if my_state.deckCount > 10 else UNNECESSARY""",
     """                score = 45000 if my_state.deckCount > 12 else UNNECESSARY"""),
    ("""            elif card.id == Crushing_Hammer:
                # Don't waste the card (and the coin flip) when there is nothing to discard
                score = 40000 if op_has_energy else -1""",
     """            elif card.id == Crushing_Hammer:
                # [OURS] defensive: don't over-commit to coin flips
                score = 20000 if op_has_energy else -1"""),
    ("""        elif pokemon.id == Meowth_ex or pokemon.id == Fezandipiti_ex or pokemon.id == Latias_ex:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                if bench_attacker or field_counts[Budew] >= 1:
                    return 22000
                else:
                    return 18000""",
     """        elif pokemon.id == Meowth_ex or pokemon.id == Fezandipiti_ex or pokemon.id == Latias_ex:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                # [OURS] defensive: less energy investment in the utility Pokemon
                if bench_attacker or field_counts[Budew] >= 1:
                    return 12000
                else:
                    return 10000"""),
]

for old, new in changes:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"expected 1 match, found {n} for:\n{old[:160]}")
    s = s.replace(old, new, 1)

open(os.path.join(OUT, "main.py"), "w", encoding="utf-8").write(s)
shutil.copy(DECK, os.path.join(OUT, "deck.csv"))
print("wrote", NAME)
