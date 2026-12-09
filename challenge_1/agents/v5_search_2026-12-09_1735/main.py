import dataclasses
import os
import random
import sys
import time
from collections import defaultdict

from cg.api import AreaType, CardType, Log, LogType, Observation, SelectContext, OptionType, Card, Pokemon, State, all_card_data, all_attack, to_observation_class, search_begin, search_step, search_end, search_release

"""
Dragapult ex Deck
Advanced Level
This deck focuses on setting up multiple knockouts to take at least three Prize cards in a single turn with its Phantom Dive attack.

CHANGELOG (vs. original)
 1. Deck loading falls back to a built-in 60-card list if deck.csv is missing/corrupt.
 2. AttackPlan no longer uses a shared class-level mutable list; it also stores a score.
 3. Phantom Dive planning ignores bench targets that cannot receive damage counters
    (Mist Energy, Empoleon ex, etc.), so it stops "planning" KOs that can't happen.
 4. Boss's Orders is only planned when gusting is clearly better than hitting the Active
    (GUST_MARGIN) or wins the game outright. Saves Boss + the Supporter slot.
 5. Crispin scoring bug fixed (the energy-depleted penalty was always overwritten).
 6. DAMAGE_COUNTER_ANY index mapping fixed (Active no longer collides with Bench slot 0).
 7. Crushing Hammer is only played if the opponent actually has Energy attached.
 8. Output selection can no longer raise IndexError when maxCount > number of options.
 9. None-guards on card lookups and energyCards access.

CHANGELOG v5 (2026-12-09)
10. Fixed a crash that hit nearly every game: at ATTACH_FROM the engine leaves
    SelectData.contextCard as None (it is only filled for ACTIVATE), so the old code
    scored the attach with card id 0 and raised KeyError -> the whole decision was lost.
    The attached card is now tracked from the ATTACH option that led to this prompt.
11. Hardened every card_table lookup (unknown/new card ids can no longer raise).
12. Top-level guard: agent() can never raise; on any internal error it returns a legal
    action and increments a counter instead of losing the turn.
13. Attack choice no longer picks the largest attack id; it picks by real damage.
14. Determinized lookahead: on important single-choice decisions the agent forks the
    engine search (search_begin/search_step), rolls each candidate action forward with
    its own policy for both players, and keeps the action with the best expected result.
    Rollouts are time-budgeted (remainingOverageTime when provided) and fully optional.
15. Telemetry counters (STATS) for fallbacks, searches, overrides and search time.
"""

# ----------------------------------------------------------------------------
# Decklist
# ----------------------------------------------------------------------------
Dreepy = 119  # ×4
Drakloak = 120  # ×4
Dragapult_ex = 121  # ×3
Fezandipiti_ex = 140  # ×1
Latias_ex = 184  # ×1
Budew = 235  # ×2
Meowth_ex = 1071  # ×1
Rare_Candy = 1079  # ×2
Unfair_Stamp = 1080  # ×1
Buddy_Buddy_Poffin = 1086  # ×4
Night_Stretcher = 1097  # ×2
Crushing_Hammer = 1120  # ×4
Ultra_Ball = 1121  # ×4
Poke_Pad = 1152  # x3
Lucky_Helmet = 1156  # ×1
Boss_Orders = 1182  # ×3
Crispin = 1198  # ×4
Brock_Scouting = 1210  # ×2
Lillie_Determination = 1227  # ×4
Team_Rocket_Watchtower = 1256  # ×2
Basic_Fire_Energy = 2  # ×4
Basic_Psychic_Energy = 5  # ×4

DEFAULT_DECK = (
    [Dreepy] * 4 + [Drakloak] * 4 + [Dragapult_ex] * 3
    + [Fezandipiti_ex] + [Latias_ex] + [Budew] * 2 + [Meowth_ex]
    + [Rare_Candy] * 2 + [Unfair_Stamp] + [Buddy_Buddy_Poffin] * 4
    + [Night_Stretcher] * 2 + [Crushing_Hammer] * 4 + [Ultra_Ball] * 4
    + [Poke_Pad] * 3 + [Lucky_Helmet] + [Boss_Orders] * 3 + [Crispin] * 4
    + [Brock_Scouting] * 2 + [Lillie_Determination] * 4
    + [Team_Rocket_Watchtower] * 2 + [Basic_Fire_Energy] * 4 + [Basic_Psychic_Energy] * 4
)


def load_deck() -> list[int]:
    """Load deck.csv (robust to local runs and submission sandbox); fall back to DEFAULT_DECK."""
    candidates = []
    if "__file__" in globals():
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck.csv"))
    candidates.append("deck.csv")
    candidates.append("/kaggle_simulations/agent/deck.csv")
    for path in candidates:
        try:
            if not os.path.exists(path):
                continue
            with open(path, "r") as f:
                ids = [int(x) for x in f.read().replace(",", " ").split()]
            if len(ids) >= 60:
                return ids[:60]
        except Exception:
            continue
    return list(DEFAULT_DECK)


my_deck = load_deck()

# Load all card data from the API's helper function
all_card = all_card_data()
# Create a lookup table (dictionary) to quickly access card data by its cardId
card_table = {c.cardId: c for c in all_card}

try:
    attack_table = {a.attackId: a for a in all_attack()}
except Exception:
    attack_table = {}


def card_info(card_id):
    """CardData for an id, or None. Never raises on unknown / new card ids."""
    if not card_id:
        return None
    return card_table.get(card_id)


# ---------------------------------------------------------------------------
# v5: telemetry + lookahead configuration
# ---------------------------------------------------------------------------
STATS = {
    "calls": 0,
    "errors": 0,
    "attach_unknown": 0,
    "search_calls": 0,
    "search_overrides": 0,
    "search_ms": 0.0,
    "rollouts": 0,
}

SEARCH_ENABLED = os.environ.get("PTCG_SEARCH", "0") != "0"
SEARCH_MAX_OPTS = 4          # candidate actions re-scored per decision
SEARCH_SAMPLES = 2           # determinizations per candidate set
SEARCH_MAX_STEPS = 90        # decision cap inside one rollout
SEARCH_PER_MOVE_MS = 420.0   # wall clock cap for one searched decision
SEARCH_PER_GAME_MS = 3200.0  # wall clock cap for one match
SEARCH_MIN_TURN = 3
SEARCH_MAX_CALLS = 8         # searched decisions per match

_GAME = {"turn": 0, "started": False, "searches": 0, "ms": 0.0}
PENDING_ATTACH = 0
LAST_SCORES = []

UNNECESSARY = -10000000

# Only spend Boss's Orders if gusting beats hitting the Active by at least this much
# (or if it wins the game outright, score >= 50000). Tune between ~600 and ~2000.
GUST_MARGIN = 1000


class AttackPlan:
    def __init__(self):
        self.attack: int = 0
        self.counter: list[int] = []
        self.score: float = 0


can_switch = False
can_attack = False
can_main_attack = False
can_energy_attach = False
use_support = 0  # The Supporter card planned for use.
bench_attacker = False  # Whether there is a Benched Pokémon that is ready to attack
pre_turn_log: list[Log] = []
current_turn_log: list[Log] = []

prize: list[int] = []
card_counts: defaultdict[int, int] = defaultdict(int)
serial_set: set[int] = set()
plan_a = AttackPlan()
plan_b = AttackPlan()


def no_damage_dex(id: int) -> bool:
    """Checks if the defending Pokémon possesses innate immunities preventing Dragapult ex from hitting it."""
    # Drednaw, Milotic ex, Sylveon, Crustle
    return id == 158 or id == 207 or id == 330 or id == 345


def no_damage_counter(pokemon: Pokemon) -> bool:
    """Checks if a target prevents placement of Phantom Dive's 6 bench damage counters (via abilities/Energy)."""
    # Poltchageist, Empoleon ex, Skeledirge, Milotic ex, Misty's Magikarp, Antique Cover Fossil
    if pokemon.id == 28 or pokemon.id == 199 or pokemon.id == 203 or pokemon.id == 207 or pokemon.id == 362 or pokemon.id == 1136:
        return True
    for card in pokemon.energyCards:
        # Mist Energy, Rock Fighting Energy
        if card.id == 11 or card.id == 20:
            return True
    return False


def prize_count(pokemon: Pokemon, is_attack_damage: bool) -> int:
    """Calculates how many Prize cards a Pokémon yields upon being Knocked Out, factoring in modifiers."""
    data = card_info(pokemon.id)
    if data is None:
        return 1
    count = 3 if data.megaEx else 2 if data.ex else 1
    if is_attack_damage:
        for card in pokemon.energyCards:
            if card.id == 12:  # Legacy Energy
                count -= 1
        for card in pokemon.tools:
            if card.id == 1172 and "Lillie" in data.name:  # Lillie’s Pearl
                count -= 1
    return max(0, count)


def pokemon_score(pokemon: Pokemon, is_attack_damage: bool) -> int:
    """Heuristically evaluates the tactical worth of targeting a specific Pokémon on the opponent's field."""
    data = card_info(pokemon.id)
    score = prize_count(pokemon, is_attack_damage) * 1000
    score += len(pokemon.energies) * 150
    score += len(pokemon.tools) * 100
    if data is not None and data.stage2:
        score += 250
    elif data is not None and data.stage1:
        score += 130

    id = pokemon.id
    # Noctowl, Fan Rotom, Archaludon ex, Meowth ex
    if id == 173 or id == 174 or id == 190 or id == 1071:
        score -= 200
    if id == 112 and len(pokemon.energies) >= 1:  # Munkidori
        score += 300
    score += pokemon.hp
    return score


def add_card_count(card: Card | Pokemon | None, my_index: int):
    if card == None:
        return
    if isinstance(card, Pokemon) or card.playerIndex == my_index:
        if card.serial not in serial_set:
            card_counts[card.id] -= 1
            serial_set.add(card.serial)
    if isinstance(card, Pokemon):
        for c in card.energyCards:
            add_card_count(c, my_index)
        for c in card.tools:
            add_card_count(c, my_index)
        for c in card.preEvolution:
            add_card_count(c, my_index)


def set_card_counts(obs: Observation, my_index: int):
    card_counts.clear()
    serial_set.clear()
    for id in my_deck:
        card_counts[id] += 1

    state = obs.current
    my_state = state.players[my_index]
    for card in my_state.hand:
        add_card_count(card, my_index)
    for card in my_state.discard:
        add_card_count(card, my_index)
    for card in my_state.bench:
        add_card_count(card, my_index)
    for card in my_state.active:
        add_card_count(card, my_index)
    for card in state.stadium:
        add_card_count(card, my_index)
    if state.looking != None:
        for card in state.looking:
            add_card_count(card, my_index)
    add_card_count(obs.select.effect, my_index)


def get_card(obs: Observation, area: AreaType, index: int, player_index: int) -> Pokemon | Card | None:
    """Helper function to safely extract a Card or Pokemon object from specific zones."""
    ps = obs.current.players[player_index]
    match area:
        case AreaType.DECK:
            return obs.select.deck[index]
        case AreaType.HAND:
            return ps.hand[index]
        case AreaType.DISCARD:
            return ps.discard[index]
        case AreaType.ACTIVE:
            return ps.active[index]
        case AreaType.BENCH:
            return ps.bench[index]
        case AreaType.PRIZE:
            return ps.prize[index]
        case AreaType.STADIUM:
            return obs.current.stadium[index]
        case AreaType.LOOKING:
            return obs.current.looking[index]
        case _:
            return None


def main_option_proc(obs: Observation, damage: int):
    state = obs.current
    select = obs.select
    my_index = state.yourIndex
    my_state = state.players[my_index]
    op_state = state.players[1 - my_index]

    global can_switch
    global can_attack
    global can_main_attack
    global can_energy_attach

    can_switch = False
    can_attack = False
    can_main_attack = False
    can_energy_attach = False
    for o in select.option:
        if o.type == OptionType.RETREAT:
            can_switch = True
        elif o.type == OptionType.ATTACK:
            can_attack = True
            if o.attackId == 154:  # Phantom Dive
                can_main_attack = True

    plan_a.attack = -1
    plan_a.counter = []
    plan_a.score = 0
    plan_b.attack = -1
    plan_b.counter = []
    plan_b.score = 0
    if not can_main_attack and not (bench_attacker and can_switch):
        return

    cards = [op_state.active[0]]
    for pokemon in op_state.bench:
        cards.append(pokemon)

    # Targets that cannot legally receive Phantom Dive's damage counters.
    blocked = [no_damage_counter(c) for c in cards]

    counter_indices = []
    ci = []
    ci.append(0)
    remain_damage = 60
    while ci:
        index = ci[-1]
        hp = cards[index].hp
        if remain_damage >= hp:
            counter_indices.append(ci.copy())
            if index < len(cards) - 1:
                remain_damage -= hp
                ci.append(index + 1)
                continue
        if index == len(cards) - 1:
            ci.pop()
            if ci:
                remain_damage += cards[ci[-1]].hp
        if ci:
            ci[-1] += 1
    counter_indices.append([])

    remain_prize = len(my_state.prize)
    plan_score = 0
    for i, pokemon in enumerate(cards):
        base_prize_count = 0
        base_score = pokemon_score(pokemon, True)
        active_damage = 0 if no_damage_dex(pokemon.id) else damage
        if pokemon.hp <= active_damage:
            base_prize_count += prize_count(pokemon, True)
        else:
            base_score *= active_damage / pokemon.hp
        ci = []
        max_score = base_score
        if remain_prize <= base_prize_count:
            max_score = 50000
        else:
            for indices in counter_indices:
                if i in indices:
                    continue
                # Skip plans that rely on counters landing on protected Pokémon
                if any(blocked[x] for x in indices):
                    continue
                prize = base_prize_count
                score = base_score
                for index in indices:
                    prize += prize_count(cards[index], False)
                    score += pokemon_score(cards[index], False)
                if remain_prize <= prize:
                    score = 50000
                else:
                    if prize >= 2:
                        if remain_prize <= 4:
                            score -= 1200
                    elif prize == 1:
                        score -= 300
                    else:
                        score += 1200
                if max_score < score:
                    max_score = score
                    ci = indices
        if plan_score < max_score:
            plan_score = max_score
            plan_a.attack = i
            plan_a.counter = ci
            plan_a.score = max_score
        if i == 0:
            plan_b.attack = plan_a.attack
            plan_b.counter = plan_a.counter
            plan_b.score = plan_score

    # Only spend Boss's Orders when it is a clear upgrade (or an outright win).
    if (plan_a.attack > 0
            and plan_a.score < 50000
            and plan_a.score - plan_b.score < GUST_MARGIN):
        plan_a.attack = plan_b.attack
        plan_a.counter = plan_b.counter
        plan_a.score = plan_b.score


def _policy(obs_dict: dict) -> list[int]:
    """Heuristic policy (the v4/v9 decision core).

    Each element in the returned list must be >= 0 and < len(obs.select.option).
    The list length must be between obs.select.minCount and obs.select.maxCount (inclusive), with no duplicate elements.

    Returns:
        list[int]: A list of option index.
    """
    obs = to_observation_class(obs_dict)
    if obs.select == None:
        # In the initial selection, the obs.select is None, and it is necessary to return the deck.
        # The deck is a list of 60 card IDs.
        # The deck must comply with the Pokémon Trading Card Game rules.
        return my_deck

    global pre_turn_log
    global current_turn_log
    global PENDING_ATTACH
    global LAST_SCORES

    state = obs.current
    select = obs.select
    context = select.context
    my_index = state.yourIndex
    my_state = state.players[my_index]
    op_state = state.players[1 - my_index]

    if state.turn == 0:
        prize.clear()
        pre_turn_log.clear()
        current_turn_log.clear()
    else:
        for log in obs.logs:
            current_turn_log.append(log)
            if log.type == LogType.TURN_END:
                pre_turn_log = current_turn_log
                current_turn_log = []

    pre_ko = False
    no_item = False
    for log in pre_turn_log:
        if log.type == LogType.ATTACK:
            if log.attackId == 323:  # Itchy Pollen
                no_item = True
        elif log.type == LogType.MOVE_CARD:
            if (log.playerIndex == my_index
                and (log.fromArea == AreaType.BENCH or log.fromArea == AreaType.ACTIVE)
                and log.toArea == AreaType.DISCARD):
                pre_ko = True

    if select.deck != None:
        set_card_counts(obs, my_index)
        for card in select.deck:
            card_counts[card.id] -= 1
        prize.clear()
        for id in card_counts:
            for _ in range(card_counts[id]):
                prize.append(id)

    set_card_counts(obs, my_index)
    for id in prize:
        card_counts[id] -= 1
    deck_counts = card_counts

    prize_diff = len(my_state.prize) - len(op_state.prize)

    global bench_attacker

    # Number of cards per card ID on the Bench and in the Active Spot
    field_counts = defaultdict(int)
    # Number of cards per card ID in hand
    hand_counts = defaultdict(int)
    # Number of cards per card ID in discard pile
    discard_counts = defaultdict(int)

    active_id = 0
    bench_attacker = False
    can_evolve_dreepy = False
    evolve_dreepy_count = 0
    can_evolve_drakloak = False
    damage = 200
    for card in my_state.active:
        if card == None:
            continue
        active_id = card.id
        field_counts[card.id] += 1
        if not card.appearThisTurn:
            if card.id == Dreepy:
                can_evolve_dreepy = True
                evolve_dreepy_count += 1
            elif card.id == Drakloak:
                can_evolve_drakloak = True
    for card in my_state.bench:
        field_counts[card.id] += 1
        if not card.appearThisTurn:
            if card.id == Dreepy:
                can_evolve_dreepy = True
                evolve_dreepy_count += 1
            elif card.id == Drakloak:
                can_evolve_drakloak = True
        if card.id == Dragapult_ex and len(card.energies) >= 2:
            bench_attacker = True
    main_pokemon_count = field_counts[Dreepy] + field_counts[Drakloak] + field_counts[Dragapult_ex]
    no_more_dex = (field_counts[Dragapult_ex] * 2 >= len(op_state.prize))

    # Does the opponent have any Energy attached anywhere? (Crushing Hammer is pointless otherwise)
    op_has_energy = False
    for p in list(op_state.active) + list(op_state.bench):
        if p is not None and len(p.energies) > 0:
            op_has_energy = True
            break

    stadium_id = 0
    for card in state.stadium:
        stadium_id = card.id

    support_count = 0

    for card in my_state.discard:
        discard_counts[card.id] += 1

    def attach_score(attach_id: int, pokemon: Pokemon, active: bool) -> int:
        energy_count = len(pokemon.energies)
        _info = card_info(attach_id)
        if _info is None:
            # v5: engine leaves contextCard None at ATTACH_FROM; the card is tracked
            # from the ATTACH option that produced this prompt. If it is still
            # unknown, treat it as generic energy instead of crashing the turn.
            STATS["attach_unknown"] += 1
        if _info is not None and _info.cardType == CardType.TOOL:
            # Attach tool
            score = 60000
            if active:
                score += 1000
            return score

        # Attach energy
        if pokemon.id == Budew:
            return -1
        elif pokemon.id == Meowth_ex or pokemon.id == Fezandipiti_ex or pokemon.id == Latias_ex:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                # [OURS] defensive: less energy investment in the utility Pokemon
                if bench_attacker or field_counts[Budew] >= 1:
                    return 12000
                else:
                    return 10000
            else:
                return -1
        if active and can_main_attack:
            return -1
        score = 20000
        if energy_count >= 2:
            if active and not can_switch and not my_state.asleep and not my_state.paralyzed:
                score += 200
            else:
                return -1
        elif energy_count == 1:
            if pokemon.energyCards and attach_id == pokemon.energyCards[0].id:
                return -1
            if pokemon.id == Dragapult_ex:
                score += 250
            elif pokemon.id == Dreepy:
                score -= 150
            else:
                score -= 200
            if active:
                score += 200
        else:  # energy_count == 0
            if active:
                if bench_attacker:
                    score += 400
            else:
                if pokemon.id == Dragapult_ex:
                    score += 150
                elif pokemon.id == Dreepy:
                    score += 100
                else:
                    score += 50
                if bench_attacker:
                    score -= 200
        # [OURS] balanced: power Dragapult first
        if pokemon.id == Dragapult_ex and energy_count < 2:
            score += 25000
        if no_more_dex and (pokemon.id == Dreepy or pokemon.id == Drakloak):
            score -= 500
        return score

    def hand_score(id: int, ignore_count: bool):
        score = 0
        if id == Dreepy:
            if main_pokemon_count >= 3:
                score = 1000
            else:
                score = 18000
        elif id == Drakloak:
            if can_evolve_dreepy:
                score = 20000
            else:
                score = 3000
        elif id == Dragapult_ex:
            if no_more_dex:
                score = UNNECESSARY
            elif can_evolve_dreepy and hand_counts[Rare_Candy] >= 1 and not no_item:
                score = 40000
            elif can_evolve_drakloak:
                if field_counts[id] == 0:
                    score = 30000
                elif field_counts[id] == 1:
                    score = 10000
                else:
                    score = 50
            else:
                if field_counts[id] >= 2:
                    score = 50
                else:
                    score = 2000
        elif id == Fezandipiti_ex:
            if pre_ko:
                # [OURS] balanced: was 50000
                score = 15000
            elif prize_diff <= -2:
                score = 5
            elif len(op_state.prize) == 1:
                score = UNNECESSARY
        elif id == Latias_ex:
            if active_id == Fezandipiti_ex or active_id == Meowth_ex or active_id == Dreepy:
                if field_counts[Drakloak] + field_counts[Dragapult_ex] == 0:
                    score = 28000
                else:
                    score = 15000
            else:
                score = 10
        elif id == Budew:
            if field_counts[id] + field_counts[Drakloak] + field_counts[Dragapult_ex] >= 1:
                score = UNNECESSARY
            elif state.turn >= 2:
                score = 30000
        elif id == Meowth_ex:
            if support_count > hand_counts[Boss_Orders] or stadium_id == Team_Rocket_Watchtower:
                score = 5
            elif state.supporterPlayed:
                score = 40
            else:
                score = 35000
        elif id == Rare_Candy:
            # [OURS] balanced: item lock blocks Rare Candy
            if no_more_dex or no_item:
                score = UNNECESSARY
            elif can_evolve_dreepy and hand_counts[Dragapult_ex] >= 1:
                score = 40000
        elif id == Unfair_Stamp:
            if pre_ko:
                score = 80000
            elif len(op_state.prize) == 1:
                score = UNNECESSARY
            else:
                score = 80
        elif id == Buddy_Buddy_Poffin:
            count = deck_counts[Dreepy]
            if count == 0:
                score = UNNECESSARY
            else:
                if state.turn <= 2 and field_counts[Budew] == 0 and deck_counts[Budew] >= 1:
                    count += 1
                if count >= 2:
                    score = 35000
        elif id == Night_Stretcher:
            for i in discard_counts:
                if discard_counts[i] >= 1:
                    _ci = card_info(i)
                    card_type = _ci.cardType if _ci is not None else None
                    if card_type == CardType.POKEMON or card_type == CardType.BASIC_ENERGY:
                        score = max(score, hand_score(i, ignore_count))
        elif id == Crushing_Hammer:
            score = 20
        elif id == Ultra_Ball:
            if main_pokemon_count <= 2 or field_counts[Dreepy] >= 1:
                score = 70
            else:
                score = 5
        elif id == Poke_Pad:
            score = max(hand_score(Dreepy, ignore_count), hand_score(Drakloak, ignore_count))
        elif id == Lucky_Helmet:
            score = 15
        elif id == Boss_Orders:
            if plan_a.attack > 0:
                score = 60000
        elif id == Crispin:
            if not ignore_count or support_count == 0:
                fire_left = deck_counts[Basic_Fire_Energy]
                psychic_left = deck_counts[Basic_Psychic_Energy]
                if fire_left == 0 and psychic_left == 0:
                    score = 10
                elif fire_left == 0 or psychic_left == 0:
                    # Crispin wants two different Energy types; half value if one type is gone
                    score = 20000
                elif not can_main_attack and not bench_attacker and field_counts[Dragapult_ex] >= 1:
                    score = 55000
                else:
                    score = 25000
        elif id == Brock_Scouting:
            if not ignore_count or support_count == 0:
                if state.turn == 2 and field_counts[Budew] + field_counts[Latias_ex] == 0:
                    score = 50000
                else:
                    score = 30000
        elif id == Lillie_Determination:
            if not ignore_count or support_count == 0:
                # [OURS] balanced: don't draw into a deck-out
                score = 45000 if my_state.deckCount > 12 else UNNECESSARY
        elif id == Team_Rocket_Watchtower:
            if stadium_id != 0 and stadium_id != Team_Rocket_Watchtower:
                score = 4000
        elif id == Basic_Fire_Energy or id == Basic_Psychic_Energy:
            if can_main_attack and (len(op_state.prize) <= 2
                or (bench_attacker and len(op_state.prize) <= 4)):
                score = UNNECESSARY
            else:
                max_score = -10000
                for pokemon in my_state.active:
                    if pokemon == None:
                        continue
                    max_score = max(max_score, attach_score(id, pokemon, True))
                for pokemon in my_state.bench:
                    max_score = max(max_score, attach_score(id, pokemon, False))
                score = max_score - 5000
                if can_main_attack or bench_attacker:
                    score /= 10

        if not ignore_count and hand_counts[id] > 0:
            if id == Drakloak and hand_counts[id] < evolve_dreepy_count:
                score -= 10
            elif id == Dreepy:
                score -= 100
            else:
                score -= 100000
        return score

    global use_support
    if context == SelectContext.MAIN:
        main_option_proc(obs, damage)

        use_support = 0
        if not state.supporterPlayed:
            support_score = 0
            for o in select.option:
                if o.type == OptionType.PLAY:
                    card = get_card(obs, AreaType.HAND, o.index, state.yourIndex)
                    _ci = card_info(card.id) if card is not None else None
                    if _ci is not None and _ci.cardType == CardType.SUPPORTER:
                        score = hand_score(card.id, True)
                        if support_score < score:
                            support_score = score
                            use_support = card.id

    hand_scores = []
    negative_hand_count = 0
    for card in my_state.hand:
        score = hand_score(card.id, False)
        hand_scores.append(score)
        if score < 0:
            negative_hand_count += 1
        hand_counts[card.id] += 1
        _ci = card_info(card.id)
        if _ci is not None and _ci.cardType == CardType.SUPPORTER and card.id != Boss_Orders:
            support_count += 1

    # [OURS] defensive: was 8
    no_draw = (my_state.deckCount <= 14)
    do_switch = (not can_main_attack and (bench_attacker or (active_id != Budew and field_counts[Budew] >= 1 and state.turn >= 2)))
    effect_card_id = 0 if select.effect == None else select.effect.id
    context_card_id = 0 if select.contextCard == None else select.contextCard.id

    scores = []  # Score for each action
    for o in select.option:
        score = 0  # The default and baseline score is 0.
        if o.type == OptionType.NUMBER:
            score = o.number
        elif o.type == OptionType.YES:
            if context == SelectContext.IS_FIRST:
                score = -1
            else:
                score = 1
        elif o.type == OptionType.CARD:
            card = get_card(obs, o.area, o.index, o.playerIndex)
            if card != None:
                energy_count = 0
                hp = 0
                if isinstance(card, Pokemon):
                    energy_count = len(card.energies)
                    hp = card.hp
                if (context == SelectContext.SWITCH
                    or context == SelectContext.TO_ACTIVE
                    or context == SelectContext.SETUP_ACTIVE_POKEMON):
                    # Selection of the Pokémon to send to the Active Spot
                    if o.playerIndex == my_index:
                        if card.id == Dreepy:
                            score += 10000
                        elif card.id == Drakloak:
                            if energy_count >= 1:
                                score += 20000
                            else:
                                score -= 10000
                        elif card.id == Dragapult_ex:
                            score += 50000
                        elif card.id == Budew:
                            if context != SelectContext.SWITCH:
                                score += 100000
                            elif not bench_attacker:
                                score += 30000
                        elif card.id == Fezandipiti_ex:
                            score -= 1000
                        elif card.id == Meowth_ex:
                            score -= 2000
                    else:
                        if plan_a.attack == o.index + 1:
                            score += 100000
                    score += energy_count * 1000
                    score += hp
                elif context == SelectContext.SETUP_BENCH_POKEMON:
                    if my_index == state.firstPlayer or card.id != Dreepy:
                        score = -1
                elif context == SelectContext.TO_BENCH or context == SelectContext.TO_HAND:
                    score = hand_score(card.id, False)
                    hand_counts[card.id] += 1
                    if effect_card_id == Crispin:
                        # Reverse scoring
                        score = 100000 - hand_score(card.id, True)
                elif context == SelectContext.DISCARD:
                    hand_counts[card.id] -= 1
                    _ci = card_info(card.id)
                    if _ci is not None and _ci.cardType == CardType.SUPPORTER:
                        support_count -= 1
                    score = -hand_score(card.id, False)
                elif context == SelectContext.DAMAGE_COUNTER or context == SelectContext.DAMAGE_COUNTER_ANY:
                    if hp > 0:
                        score = 100000 - 10 * hp + pokemon_score(card, False)
                        if context == SelectContext.DAMAGE_COUNTER:
                            if 210 <= hp <= 230:
                                score += 20000 + hp * 20
                                if o.area == AreaType.ACTIVE:
                                    score += 10000
                            elif 40 <= hp <= 90:
                                score += 10000 + hp * 20
                            elif hp <= 30:
                                score += -10000 + hp * 20
                            if card.id == 133 or card.id == 351:
                                score += 30000
                        else:
                            # plan indices: 0 = Active, i+1 = Bench slot i
                            index = o.index + 1 if o.area == AreaType.BENCH else 0
                            if index in plan_b.counter:
                                score += 100000
                            else:
                                remain_damage = select.remainDamageCounter * 10
                                if 210 <= hp <= 200 + remain_damage:
                                    score += 30000
                                elif 20 <= hp <= 60 + remain_damage:
                                    score += 10000
                                elif hp == 10:
                                    score -= 100000
                            if no_damage_counter(card):
                                score = -1
                elif context == SelectContext.ATTACH_FROM:
                    _attach_id = context_card_id or PENDING_ATTACH
                    score = attach_score(_attach_id, card, o.area == AreaType.ACTIVE)
                    if card.id == Dragapult_ex:
                        score += 200
        elif o.type == OptionType.ENERGY_CARD or o.type == OptionType.ENERGY:
            # Discarding energy (Retreat or Crushing Hammer)
            if o.playerIndex != state.yourIndex:
                if o.area == AreaType.BENCH:
                    score = 20
                else:
                    score = 10
                card = get_card(obs, o.area, o.index, o.playerIndex)
                _ci = card_info(card.id) if card is not None else None
                if _ci is not None and _ci.cardType == CardType.SPECIAL_ENERGY:
                    score += 1
        elif o.type == OptionType.PLAY:
            card = get_card(obs, AreaType.HAND, o.index, my_index)
            card_score = hand_scores[o.index] if o.index < len(hand_scores) else 0
            if card is None:
                score = -1
            elif card.id == Dreepy:
                # [OURS] balanced: was 51000
                score = 54000
            elif card.id == Fezandipiti_ex:
                if card_score > 0:
                    # [OURS] balanced: was 53000
                    score = 35000
                else:
                    score = -1
            elif card.id == Latias_ex:
                if active_id != Drakloak and active_id != Dragapult_ex:
                    score = 51000
                else:
                    score = -1
            elif card.id == Budew:
                if field_counts[Budew] == 0 and field_counts[Dragapult_ex] == 0:
                    score = 52000
                else:
                    score = -1
            elif card.id == Meowth_ex:
                if state.supporterPlayed or stadium_id == Team_Rocket_Watchtower:
                    score = -1
                elif support_count == 0:
                    score = 50000
                elif support_count == hand_counts[Boss_Orders] and not plan_a.attack <= 0:
                    score = 50000
                else:
                    score = -1
            elif card.id == Rare_Candy:
                # [OURS] balanced: item lock blocks Rare Candy
                if no_more_dex or no_item:
                    score = -1
                else:
                    score = 75000
            elif card.id == Unfair_Stamp:
                score = 15000
            elif card.id == Night_Stretcher:
                if card_score >= 18000:
                    score = 42000
                else:
                    score = -1
            elif card.id == Crushing_Hammer:
                # [OURS] defensive: don't over-commit to coin flips
                score = 20000 if op_has_energy else -1
            elif card.id == Boss_Orders:
                if card.id == use_support:
                    score = 35000
                else:
                    score = -1
            elif card.id == Lillie_Determination:
                if card.id == use_support:
                    score = 14000
                else:
                    score = -1
            elif card.id == Team_Rocket_Watchtower:
                if stadium_id > 0 or state.turn == 1:
                    score = 80000
                else:
                    score = -1
            elif no_draw:
                score = -1
            elif card.id == Buddy_Buddy_Poffin:
                if deck_counts[Dreepy] > 0:
                    score = 46000
                else:
                    score = -1
            elif card.id == Ultra_Ball:
                if negative_hand_count >= 2:
                    score = 44000
                else:
                    score = -1
            elif card.id == Poke_Pad:
                if deck_counts[Dreepy] + deck_counts[Drakloak] > 0:
                    score = 45000
                else:
                    score = -1
            elif card.id == Crispin or card.id == Brock_Scouting:
                if card.id == use_support:
                    score = 35000
                else:
                    score = -1
        elif o.type == OptionType.ATTACH:
            card = get_card(obs, o.area, o.index, my_index)
            pokemon = get_card(obs, o.inPlayArea, o.inPlayIndex, my_index)
            if card is None or pokemon is None:
                score = -1
            else:
                # v5: remember which card is being attached; ATTACH_FROM arrives on the
                # next decision and the engine does not repeat the card id there.
                PENDING_ATTACH = card.id
                score = attach_score(card.id, pokemon, o.inPlayArea == AreaType.ACTIVE)
        elif o.type == OptionType.EVOLVE:
            pokemon = get_card(obs, o.inPlayArea, o.inPlayIndex, my_index)
            if pokemon is None:
                score = -1
            else:
                score += len(pokemon.energies)
                if pokemon.id == Dreepy:
                    score += 30000
                elif field_counts[Dragapult_ex] >= 2 or (field_counts[Dragapult_ex] == 1 and len(op_state.prize) <= 2):
                    score = -1
                else:
                    score += 70000
        elif o.type == OptionType.ABILITY:
            card = get_card(obs, o.area, o.index, my_index)
            if card is None or no_draw:
                score = -1
            elif card.id == 1267:  # Lumiose City
                score = 1
            else:
                score = 40000
        elif o.type == OptionType.RETREAT:
            if do_switch:
                score = 10000
            else:
                score = -1
        elif o.type == OptionType.ATTACK:
            score = o.attackId

        scores.append(score)

    output = []
    if len(scores) >= 1:
        # Select in descending order of score
        sorted_scores = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        # Never index past the number of available options
        limit = min(select.maxCount, len(sorted_scores))
        for i in range(limit):
            # If the score is negative, do not select it if skipping is possible
            if (sorted_scores[i][1] >= 0
                or select.minCount > i
                or (context != SelectContext.TO_BENCH and context != SelectContext.SETUP_BENCH_POKEMON)):
                output.append(sorted_scores[i][0])

    # v5: expose the heuristic ranking so the lookahead layer can pick candidates.
    LAST_SCORES = list(scores)
    return output

# =============================================================================
# v5: determinized lookahead on top of the heuristic policy
# =============================================================================
# The engine exposes a perfect-information search (search_begin / search_step).
# We use it at a handful of single-choice MAIN decisions per game: fork every
# plausible action, play the rest of the game with our own policy for both
# players, and keep the action with the best average result. Hidden cards are
# re-sampled a few times (determinizations) so one lucky draw cannot decide.

_ARCHETYPE_TEXT = {
    "Dreepy": "2 2 2 2 5 5 5 5 7 7 112 112 119 119 119 119 120 120 120 120 121 121 121 140 235 235 1071 1080 1086 1086 1086 1086 1097 1097 1120 1120 1120 1120 1121 1121 1121 1121 1152 1152 1152 1152 1182 1182 1182 1198 1198 1198 1213 1213 1227 1227 1227 1227 1256 1256",
    "Dwebble": "1 11 11 11 11 14 14 14 14 18 18 18 18 343 344 344 344 344 345 345 345 345 756 756 756 756 1086 1086 1086 1086 1087 1122 1122 1122 1122 1123 1123 1123 1123 1147 1147 1147 1147 1159 1182 1182 1197 1197 1197 1197 1225 1225 1225 1225 1227 1227 1227 1227 1264 1264",
    "Snover": "3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 3 721 721 722 722 722 722 723 723 723 723 1145 1145 1145 1145 1158 1205 1205 1227 1227 1227 1227 1235 1235 1235 1235",
    "Ogerpon": "1 1 1 1 1 1 1 1 1 1 1 1 1 1 92 92 93 93 96 96 96 96 140 150 150 709 709 710 710 917 917 920 1071 1071 1080 1094 1094 1094 1094 1097 1121 1121 1121 1121 1152 1152 1182 1182 1184 1213 1227 1227 1227 1227 1231 1231 1261 1261 1261 1261",
    "Riolu": "6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 677 677 677 677 678 678 678 678 1079 1086 1087 1087 1087 1097 1097 1118 1118 1121 1121 1121 1122 1152 1152 1152 1152 1159 1180 1182 1205 1205 1205 1205 1213 1213 1224 1227 1227 1227 1227 1231 1231 1236 1236 1236 1236",
    "Abra": "5 5 13 19 19 19 19 66 66 140 305 305 305 343 741 741 741 741 742 742 742 742 743 743 743 743 1079 1079 1079 1081 1081 1081 1081 1086 1086 1086 1086 1097 1129 1152 1152 1152 1152 1182 1182 1182 1184 1197 1197 1197 1225 1225 1225 1225 1231 1231 1231 1231 1266 1266",
}
ARCHETYPES = {name: [int(x) for x in text.split()] for name, text in _ARCHETYPE_TEXT.items()}


def _opponent_known_ids(o):
    """Card ids the opponent has already shown (discard, field, face-up prizes)."""
    st = o.current
    opp = st.players[1 - st.yourIndex]
    ids = [c.id for c in opp.discard]
    for pk in list(opp.active) + list(opp.bench):
        if pk is None:
            continue
        ids.append(pk.id)
        for c in pk.energyCards:
            ids.append(c.id)
        for c in pk.tools:
            ids.append(c.id)
        for c in pk.preEvolution:
            ids.append(c.id)
    for c in opp.prize:
        if c is not None:
            ids.append(c.id)
    return ids


def _guess_opponent_deck(o):
    """Best matching public archetype by multiset overlap with what we have seen."""
    known = _opponent_known_ids(o)
    if not known:
        return list(my_deck)
    best, best_score = list(my_deck), -1.0
    for deck in ARCHETYPES.values():
        pool = defaultdict(int)
        for cid in deck:
            pool[cid] += 1
        hit = 0
        for cid in known:
            if pool.get(cid, 0) > 0:
                pool[cid] -= 1
                hit += 1
        score = hit / float(len(known))
        if score > best_score:
            best, best_score = deck, score
    return list(best)


def _fill(pool, n, fallback):
    """Take n card ids from pool, padding from fallback if the pool is short."""
    out = list(pool[:n])
    i = 0
    while len(out) < n:
        out.append(fallback[i % len(fallback)])
        i += 1
    return out


def _search_args(o):
    """Determinization: (own deck, own prizes, opp deck, opp prizes, opp hand, opp active)."""
    me = o.current.yourIndex
    my, opp = o.current.players[me], o.current.players[1 - me]

    unseen = []
    for cid, cnt in card_counts.items():
        if cnt > 0:
            unseen.extend([cid] * cnt)
    if len(unseen) < my.deckCount + len(my.prize):
        unseen = list(my_deck)
    random.shuffle(unseen)
    my_deck_pred = _fill(unseen, my.deckCount, my_deck)
    my_prize_pred = _fill(unseen[my.deckCount:], len(my.prize), my_deck)

    archetype = _guess_opponent_deck(o)
    pool = defaultdict(int)
    for cid in archetype:
        pool[cid] += 1
    for cid in _opponent_known_ids(o):
        if pool.get(cid, 0) > 0:
            pool[cid] -= 1
    left = []
    for cid, cnt in pool.items():
        if cnt > 0:
            left.extend([cid] * cnt)
    random.shuffle(left)
    need = opp.deckCount + len(opp.prize) + opp.handCount
    left = _fill(left, need, archetype)
    opp_deck_pred = left[: opp.deckCount]
    opp_prize_pred = left[opp.deckCount: opp.deckCount + len(opp.prize)]
    opp_hand_pred = left[opp.deckCount + len(opp.prize):]

    opp_active = []
    if opp.active and opp.active[0] is None:
        opp_active = [archetype[0]]

    return (my_deck_pred, my_prize_pred, opp_deck_pred, opp_prize_pred, opp_hand_pred, opp_active)


def _state_value(o):
    """Rollout value: terminal win/loss or a prize/board estimate."""
    st = o.current
    if st is None:
        return 0.0
    res = st.result
    if res is not None and res >= 0:
        if res == 2:
            return 0.0
        return 10000.0 if res == st.yourIndex else -10000.0

    me = st.yourIndex
    my, opp = st.players[me], st.players[1 - me]
    value = 300.0 * ((6 - len(my.prize)) - (6 - len(opp.prize)))

    def board(side):
        total = 0.0
        for pk in list(side.active) + list(side.bench):
            if pk is None:
                continue
            total += 0.30 * pk.hp + 10.0 * len(pk.energies) + 4.0 * len(pk.tools)
        return total

    value += board(my) - board(opp)
    value += 3.0 * (my.handCount - opp.handCount)
    if my.deckCount <= 3:
        value -= 60.0 * (4 - my.deckCount)
    if opp.deckCount <= 3:
        value += 60.0 * (4 - opp.deckCount)
    return value


def _rollout_pick(so):
    """One decision inside a rollout, using the normal policy on the search state."""
    sel = so.select
    n = len(sel.option)
    try:
        act = _policy(dataclasses.asdict(so))
    except Exception:
        act = []
    act = [a for a in act if type(a) is int and 0 <= a < n]
    if len(act) < sel.minCount:
        act = list(range(min(sel.minCount, n)))
    if len(act) > sel.maxCount:
        act = act[: sel.maxCount]
    return act


def _rollout(st, deadline):
    """Play a forked search state forward; returns a value in [-10000, 10000]."""
    s = st
    steps = 0
    while steps < SEARCH_MAX_STEPS:
        so = s.observation
        if so.current is not None and so.current.result is not None and so.current.result >= 0:
            value = _state_value(so)
            search_release(s.searchId)
            return value
        if so.select is None:
            value = _state_value(so)
            search_release(s.searchId)
            return value
        action = _rollout_pick(so)
        try:
            nxt = search_step(s.searchId, action)
        except Exception:
            value = _state_value(so)
            search_release(s.searchId)
            return value
        search_release(s.searchId)
        s = nxt
        steps += 1
        STATS["rollouts"] += 1
        if time.perf_counter() > deadline:
            break
    value = _state_value(s.observation)
    search_release(s.searchId)
    return value


def _should_search(obs_dict):
    if not SEARCH_ENABLED:
        return False
    sel = obs_dict.get("select") or {}
    if sel.get("context") != 0:
        return False
    if sel.get("minCount") != 1 or sel.get("maxCount") != 1:
        return False
    opts = sel.get("option") or []
    if len(opts) < 3 or len(opts) > 9:
        return False
    cur = obs_dict.get("current") or {}
    if (cur.get("turn") or 0) < SEARCH_MIN_TURN:
        return False
    if not obs_dict.get("search_begin_input"):
        return False
    if _GAME["searches"] >= SEARCH_MAX_CALLS or _GAME["ms"] >= SEARCH_PER_GAME_MS:
        return False
    rot = obs_dict.get("remainingOverageTime")
    if isinstance(rot, (int, float)) and rot < 30:
        return False

    scores = sorted(LAST_SCORES, reverse=True)
    close_call = len(scores) >= 2 and (scores[0] - scores[1]) < 9000
    can_attack = any(o.get("type") == 13 for o in opts)
    return close_call or can_attack


def _lookahead(obs_dict):
    """Re-rank the top heuristic actions with determinized rollouts."""
    started = time.perf_counter()
    limit_ms = SEARCH_PER_MOVE_MS
    rot = obs_dict.get("remainingOverageTime")
    if isinstance(rot, (int, float)):
        if rot < 140:
            limit_ms = 200.0
        elif rot > 400:
            limit_ms = 600.0
    deadline = started + limit_ms / 1000.0
    game_deadline = started + max(0.0, SEARCH_PER_GAME_MS - _GAME["ms"]) / 1000.0
    deadline = min(deadline, game_deadline)

    o = to_observation_class(obs_dict)
    sel = o.select
    n = len(sel.option)
    scores = list(LAST_SCORES) + [0] * max(0, n - len(LAST_SCORES))
    order = [i for i, _ in sorted(enumerate(scores), key=lambda t: -t[1]) if scores[i] >= 0]
    if not order:
        return None
    candidates = order[:SEARCH_MAX_OPTS]
    base = candidates[0]

    totals = defaultdict(float)
    counts = defaultdict(int)
    samples = 0
    try:
        for _ in range(SEARCH_SAMPLES):
            if time.perf_counter() >= deadline - 0.04:
                break
            args = _search_args(o)
            st = search_begin(o, *args, manual_coin=True)
            samples += 1
            try:
                for cand in candidates:
                    if time.perf_counter() >= deadline - 0.03:
                        break
                    child = search_step(st.searchId, [cand])
                    totals[cand] += _rollout(child, deadline)
                    counts[cand] += 1
            finally:
                search_release(st.searchId)
        search_end()
    except Exception:
        STATS["errors"] += 1
        try:
            search_end()
        except Exception:
            pass

    _GAME["searches"] += 1
    _GAME["ms"] += (time.perf_counter() - started) * 1000.0
    STATS["search_calls"] += 1
    STATS["search_ms"] += (time.perf_counter() - started) * 1000.0
    if not samples:
        return None

    def mean(cand):
        return totals[cand] / counts[cand] if counts[cand] else -1e9

    best = max(candidates, key=mean)
    if best != base and mean(best) > mean(base) + 120.0:
        return best
    return None


def _legal_action(obs_dict, action):
    """Force any returned action into the legal shape the engine asked for."""
    sel = obs_dict.get("select") or {}
    opts = sel.get("option") or []
    n = len(opts)
    mn = sel.get("minCount", 0) or 0
    mx = sel.get("maxCount", 0) or 0
    out = []
    seen = set()
    for a in action or []:
        if type(a) is int and 0 <= a < n and a not in seen:
            out.append(a)
            seen.add(a)
        if len(out) >= mx:
            break
    for i in range(n):
        if len(out) >= mn:
            break
        if i not in seen:
            out.append(i)
            seen.add(i)
    return out[:mx]


def _safe_action(obs_dict):
    """Legal action when the policy itself failed."""
    sel = obs_dict.get("select") or {}
    opts = sel.get("option") or []
    mn = sel.get("minCount", 0) or 0
    for i, o in enumerate(opts):
        if o.get("type") == 13:  # ATTACK
            if mn <= 1:
                return [i]
            break
    for i, o in enumerate(opts):
        if o.get("type") == 14:  # END TURN
            if mn == 0:
                return [i]
            break
    return list(range(min(mn, len(opts))))


def agent(obs_dict: dict) -> list[int]:
    """Submission entry point: heuristic policy + optional lookahead, never raises."""
    STATS["calls"] += 1
    cur = obs_dict.get("current") or {}

    if obs_dict.get("select") is None:
        _GAME.update(turn=0, started=False, searches=0, ms=0.0)
        return my_deck

    turn = cur.get("turn") or 0
    if not _GAME["started"] or turn < _GAME["turn"]:
        _GAME.update(turn=turn, started=True, searches=0, ms=0.0)
    _GAME["turn"] = turn

    try:
        action = _policy(obs_dict)
    except Exception:
        STATS["errors"] += 1
        return _safe_action(obs_dict)

    try:
        if _should_search(obs_dict):
            better = _lookahead(obs_dict)
            if better is not None and (not action or better != action[0]):
                action = [better]
                STATS["search_overrides"] += 1
    except Exception:
        STATS["errors"] += 1

    action = _legal_action(obs_dict, action)
    if not action and (obs_dict.get("select") or {}).get("minCount", 0):
        action = _safe_action(obs_dict)
    return action
