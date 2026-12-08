import os
import shutil

ROOT = r"C:\Users\avdh\challenges"
SRC = os.path.join(ROOT, "challenge_1", "agents", "tuned_base", "main.py")
DECK = os.path.join(ROOT, "challenge_1", "agents", "tuned_base", "deck.csv")
OUT = os.path.join(ROOT, "challenge_1", "agents", "tuned_base_v2")
os.makedirs(OUT, exist_ok=True)
s = open(SRC, encoding="utf-8").read()

s = s.replace(
    '''    "hammer_play": 40000,
}''',
    '''    "hammer_play": 40000,
    "play_bias": 0,
    "attach_bias": 0,
    "evolve_bias": 0,
    "attack_bias": 0,
    "retreat_bias": 0,
    "ability_bias": 0,
}''',
    1,
)

s = s.replace(
    """        scores.append(score)

    output = []""",
    """        # [TUNER] per-action-type bias (a single global bias is a no-op for argmax)
        if o.type == OptionType.PLAY:
            score += P("play_bias")
        elif o.type == OptionType.ATTACH:
            score += P("attach_bias")
        elif o.type == OptionType.EVOLVE:
            score += P("evolve_bias")
        elif o.type == OptionType.ATTACK:
            score += P("attack_bias")
        elif o.type == OptionType.RETREAT:
            score += P("retreat_bias")
        elif o.type == OptionType.ABILITY:
            score += P("ability_bias")

        scores.append(score)

    output = []""",
    1,
)

open(os.path.join(OUT, "main.py"), "w", encoding="utf-8").write(s)
shutil.copy(DECK, os.path.join(OUT, "deck.csv"))
print("wrote", OUT)
