# Deck strategy for a fixed policy

The ultra900 model's weights are fixed. At inference it reads the board and the legal options; the
only thing we can hand it is **which 60 cards it holds**. So "strategy" here means deck choice, not
policy change — and the deck decides the matchup through the engine's own type and card rules.

## The type math that matters

| Deck | Attacker type | Hits for weakness | Gets hit by |
|---|---|---|---|
| **Mega Lucario ex** | Fighting | Colorless / Darkness / Lightning bodies | **Psychic** (Dragapult ex, Alakazam) |
| **Teal Mask Ogerpon ex** | Grass | Water / Fighting | Fire |
| **Mega Abomasnow ex** | Water | Fire / Fighting | Metal / Lightning |
| **Dragapult ex** | Psychic (Phantom Dive spread) | **Fighting**, Psychic | Darkness |
| **Alakazam / Dusknoir** | Psychic | **Fighting** | Darkness |
| **Crustle** | — (ability wall) | blocks ex damage entirely | anything that bypasses abilities |

That is why a Lucario-heavy field is not answered by "a bigger Lucario deck": **Psychic attackers get
the weakness bonus on Fighting Pokémon**, and Phantom Dive also spreads damage onto the bench, which
is how Dragapult decks break boards that rely on one tanky Active.

## What we measured (100-game paired runs vs official Iono)

| model deck | vs Iono | Note |
|---|---:|---|
| Lucario | 0.610 | best single-opponent result |
| Dragapult (ladder list) | 0.430 | Psychic, spreads counters |
| Riolu | 0.350 | Fighting mirror |
| Ogerpon (top-ladder list) | 0.340 | Grass |
| Snover / Abomasnow | 0.160 | Water |
| Dwebble / Crustle | 0.070 | wall deck, model cannot pilot it |

40-game matrix (same harness, three opponents):

| model deck | vs Iono | vs Lucario | vs Abomasnow |
|---|---:|---:|---:|
| Ogerpon (shipped) | 0.275 | 0.900 | 0.550 |
| Dragapult | 0.400 | 0.900 | 0.325 |
| Lucario | **0.650** | 0.875 | 0.550 |
| **Alakazam / Dusknoir** | 0.325 | **1.000 (40–0)** | 0.500 |

The Alakazam result is the cleanest type interaction we measured: **40 wins from 40 games against
official Mega Lucario**, versus 0.875–0.975 for the other lists. If the ladder field is Fighting-heavy,
this is the list that farms it — and its weakness (Iono-style, 0.325) is exactly what the other decks
are good at, which is why the two remaining slots went one each rather than both to the same idea.

Two things stand out. Every deck the model pilots **beats the Lucario agent about 0.9** — the matchup
is not the bottleneck, the model already handles Fighting decks. And the wall/combo decks (Crustle,
Abomasnow) collapse to 0.07–0.16: the policy cannot sequence them, which is a pilot limitation, not a
card limitation.

## The honest conclusion

Deck choice is worth roughly **±0.2 locally**, but the ladder moves **±60 rating points on its own**
within twenty minutes on the same build. We saw Lucario read +59 over Ogerpon at 13:04 and −23 at
13:21.

So the remaining slots are spent as **information**, not as a claim: each new deck is a fresh rating
sample on the same player, and only the maximum counts. If a Psychic list beats the Lucario build on
the ladder, that tells us the field is Fighting-heavy; if not, the field is not what the official
samples suggest.
