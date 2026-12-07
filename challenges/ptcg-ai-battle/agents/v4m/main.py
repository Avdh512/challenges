"""PTCG AI Battle agent v2: Mega Lucario ex (Fighting aggro).

Deck: 10x Basic {F} Energy, Riolu -> Mega Lucario ex line, Dunsparce ->
Dudunsparce draw engine, Solrock/Lunatone support, search/supporter package.

Contract: agent(obs_dict) -> list[int]
  * initial call (obs.select is None) -> 60 card ids
  * otherwise -> option indices, len in [minCount, maxCount], no duplicates.
"""

from __future__ import annotations

import os
import sys

from cg.api import (
    AreaType,
    CardType,
    EnergyType,
    Observation,
    OptionType,
    Pokemon,
    SelectContext,
    all_attack,
    all_card_data,
    to_observation_class,
)

# ---------------------------------------------------------------- deck loading


def _resolve_deck_path() -> str:
    cands = []
    if "__file__" in globals():
        cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "deck.csv"))
    cands += ["deck.csv", "/kaggle_simulations/agent/deck.csv"]
    cands += [os.path.join(p, "deck.csv") for p in sys.path if p]
    for path in cands:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("deck.csv not found")


with open(_resolve_deck_path(), "r", encoding="utf-8") as _f:
    MY_DECK = [int(line) for line in _f.read().splitlines() if line.strip()]
if len(MY_DECK) != 60:
    raise ValueError(f"deck.csv must contain 60 card ids, got {len(MY_DECK)}")

CARD_TABLE = {c.cardId: c for c in all_card_data()}
ATTACK_TABLE = {a.attackId: a for a in all_attack()}

# ------------------------------------------------------------------ card ids
class C:
    F_ENERGY = 6
    ROCK_ENERGY = 20

    DUNSPARCE = 305
    DUDUNSPARCE = 66
    DUDUNSPARCE_EX = 306
    RIOLU = 333
    MEGA_LUCARIO = 678
    SOLROCK = 676
    LUNATONE = 675

    PREMIUM_POWER = 1141
    FIGHTING_GONG = 1142
    POKE_PAD = 1152
    ULTRA_BALL = 1121
    POFFIN = 1086
    BOSS = 1182
    JUDGE = 1213
    LILLIE = 1227
    GRAVITY = 1252
    SWITCH = 1123
    HEROS_CAPE = 1159
    POKEGEAR = 1122


LINCHPIN = {C.MEGA_LUCARIO, C.RIOLU, C.DUNSPARCE, C.DUDUNSPARCE, C.SOLROCK, C.LUNATONE}
ENERGY_IDS = {C.F_ENERGY, C.ROCK_ENERGY}
LOW_DECK = 12


# ---------------------------------------------------------------- small utils
def _safe(seq, idx):
    try:
        if seq is None or idx is None or idx < 0 or idx >= len(seq):
            return None
        return seq[idx]
    except Exception:
        return None


def get_card(obs, area, index, player_index):
    try:
        if player_index is None:
            return None
        player = obs.current.players[player_index]
        if area == AreaType.DECK:
            return _safe(getattr(obs.select, "deck", None), index)
        if area == AreaType.HAND:
            return _safe(getattr(player, "hand", None), index)
        if area == AreaType.DISCARD:
            return _safe(getattr(player, "discard", None), index)
        if area == AreaType.ACTIVE:
            return _safe(getattr(player, "active", None), index)
        if area == AreaType.BENCH:
            return _safe(getattr(player, "bench", None), index)
        if area == AreaType.PRIZE:
            return _safe(getattr(player, "prize", None), index)
        if area == AreaType.STADIUM:
            return _safe(getattr(obs.current, "stadium", None), index)
        if area == AreaType.LOOKING:
            return _safe(getattr(obs.current, "looking", None), index)
    except Exception:
        return None
    return None


def prize_value(pokemon) -> int:
    if pokemon is None:
        return 0
    data = CARD_TABLE.get(pokemon.id)
    if data is None:
        return 1
    if data.megaEx:
        return 3
    if data.ex:
        return 2
    return 1


def attack_info(attack_id):
    return ATTACK_TABLE.get(attack_id)


def attack_cost(attack_id) -> int:
    atk = ATTACK_TABLE.get(attack_id)
    return len(atk.energies) if atk is not None else 99


def base_damage(attack_id) -> int:
    atk = ATTACK_TABLE.get(attack_id)
    return (atk.damage or 0) if atk is not None else 0


def damage_to(attacker, attack_id, target, power_bonus=0):
    """Damage incl. weakness/resistance. Also adds Premium Power Pro bonus."""
    if attacker is None or target is None:
        return 0
    dmg = base_damage(attack_id) + power_bonus
    adata = CARD_TABLE.get(attacker.id)
    tdata = CARD_TABLE.get(target.id)
    if adata is not None and tdata is not None:
        if tdata.weakness == adata.energyType:
            dmg *= 2
        elif tdata.resistance == adata.energyType:
            dmg = max(0, dmg - 30)
    return dmg


def legal_fallback(select):
    try:
        n = len(select.option)
        return list(range(min(max(0, select.minCount), n)))
    except Exception:
        return []


def legal_fallback_dict(obs_dict):
    try:
        sel = obs_dict.get("select") or {}
        opts = sel.get("option") or []
        return list(range(min(max(0, sel.get("minCount", 0)), len(opts))))
    except Exception:
        return []


def normalize_selection(ranked, scores, select):
    n = len(select.option)
    minc = max(0, min(select.minCount, n))
    maxc = max(minc, min(select.maxCount, n))
    out, seen = [], set()
    for i in ranked:
        if not (0 <= i < n) or i in seen:
            continue
        score = scores[i] if i < len(scores) else 0
        if score > 0 or len(out) < minc:
            out.append(i)
            seen.add(i)
        if len(out) >= maxc:
            break
    for i in range(n):
        if len(out) >= minc:
            break
        if i not in seen:
            out.append(i)
            seen.add(i)
    return out


# ----------------------------------------------------------------- the policy
class Policy:
    def __init__(self, obs: Observation):
        self.obs = obs
        self.state = obs.current
        self.select = obs.select
        self.ctx = self.select.context
        self.me_i = self.state.yourIndex
        self.op_i = 1 - self.me_i
        self.me = self.state.players[self.me_i]
        self.op = self.state.players[self.op_i]
        self.my_active = _safe(self.me.active, 0)
        self.op_active = _safe(self.op.active, 0)

        self.field = {}
        self.hand = {}
        self.discard = {}
        for p in (self.me.active or []) + (self.me.bench or []):
            if p is None:
                continue
            self.field[p.id] = self.field.get(p.id, 0) + 1
        for c in self.me.hand or []:
            self.hand[c.id] = self.hand.get(c.id, 0) + 1
        for c in self.me.discard or []:
            self.discard[c.id] = self.discard.get(c.id, 0) + 1

        self.stadium_id = self.state.stadium[0].id if self.state.stadium else 0
        self.played_this_turn = set()
        self._scan_logs()

    # -- bookkeeping -----------------------------------------------------
    def _scan_logs(self):
        for lg in self.obs.logs or []:
            ltype = getattr(lg, "type", None)
            if ltype == 2 and getattr(lg, "playerIndex", None) == self.me_i:  # TURN_START
                self.played_this_turn = set()
            elif ltype == 10 and getattr(lg, "playerIndex", None) == self.me_i:  # PLAY
                cid = getattr(lg, "cardId", None)
                if cid is not None:
                    self.played_this_turn.add(cid)

    def my_board(self):
        return [p for p in (self.me.active or []) + (self.me.bench or []) if p is not None]

    def op_board(self):
        return [p for p in (self.op.active or []) + (self.op.bench or []) if p is not None]

    def hand_size(self):
        return sum(self.hand.values())

    def bench_used(self):
        return sum(1 for p in (self.me.bench or []) if p is not None)

    def open_bench(self):
        return self.bench_used() < getattr(self.me, "benchMax", 5)

    def energy_in_hand(self):
        return sum(self.hand.get(cid, 0) for cid in ENERGY_IDS)

    def has_attacker_in_play(self):
        return any(p.id in (C.MEGA_LUCARIO, C.RIOLU, C.SOLROCK, C.LUNATONE) for p in self.my_board())

    def has_fighting_attacker(self):
        for p in self.my_board():
            data = CARD_TABLE.get(p.id)
            if data is not None and data.energyType == EnergyType.FIGHTING and data.attacks:
                return True
        return False

    def power_bonus(self, attacker=None):
        """+30 while Premium Power Pro is (about to be) active this turn."""
        if C.PREMIUM_POWER in self.played_this_turn:
            return 30
        if self.hand.get(C.PREMIUM_POWER, 0) and self.has_fighting_attacker():
            return 30
        return 0

    def best_damage(self, attacker, target, bonus=None):
        if attacker is None or target is None:
            return 0
        data = CARD_TABLE.get(attacker.id)
        if data is None:
            return 0
        b = self.power_bonus() if bonus is None else bonus
        return max((damage_to(attacker, a, target, b) for a in data.attacks), default=0)

    def can_ko(self, attacker, target):
        return attacker is not None and target is not None and self.best_damage(attacker, target) >= target.hp

    # -- ranking ---------------------------------------------------------
    def rank(self):
        opts = self.select.option
        if not opts or self.select.maxCount == 0:
            return [], []
        scores = [self.score_option(o) for o in opts]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return ranked, scores

    def choose(self):
        ranked, scores = self.rank()
        if not ranked:
            return legal_fallback(self.select)
        return normalize_selection(ranked, scores, self.select)

    # -- option dispatch -------------------------------------------------
    def score_option(self, option):
        t = option.type
        if t == OptionType.NUMBER:
            return option.number or 0
        if t == OptionType.YES:
            return self.score_yes()
        if t == OptionType.NO:
            return self.score_no()
        if t == OptionType.CARD:
            return self.score_card(option)
        if t == OptionType.PLAY:
            return self.score_play(option)
        if t == OptionType.ATTACH:
            return self.score_attach(option)
        if t == OptionType.EVOLVE:
            return self.score_evolve(option)
        if t == OptionType.ABILITY:
            return self.score_ability(option)
        if t == OptionType.RETREAT:
            return self.score_retreat()
        if t == OptionType.ATTACK:
            return self.score_attack(option)
        if t == OptionType.ENERGY:
            return self.score_energy(option)
        if t == OptionType.TOOL_CARD or t == OptionType.ENERGY_CARD:
            return self.score_attached(option)
        if t == OptionType.SPECIAL_CONDITION:
            return self.score_special_condition(option)
        if t == OptionType.END:
            return 0
        return 0

    def score_yes(self):
        ctx = self.ctx
        if ctx == SelectContext.IS_FIRST:
            return 100
        if ctx in (SelectContext.MULLIGAN, SelectContext.RECOVER_SPECIAL_CONDITION):
            return 100
        if ctx == SelectContext.MORE_DEVOLVE:
            card = self.select.contextCard
            if card is not None and card.playerIndex == self.op_i:
                return 5
            return 0
        return 10

    def score_no(self):
        if self.ctx == SelectContext.IS_FIRST:
            return 0
        if self.ctx == SelectContext.MORE_DEVOLVE:
            return 3
        return 0

    # -- MAIN: abilities -------------------------------------------------
    def score_ability(self, option):
        card = get_card(self.obs, option.area, option.index, self.me_i)
        if card is None:
            return 1000
        if card.id == C.DUDUNSPARCE:
            if self.me.deckCount <= LOW_DECK:
                return -1
            return 15000 if self.hand_size() <= 9 else 2000
        if card.id == C.LUNATONE:
            if self.me.deckCount <= LOW_DECK:
                return -1
            if self.field.get(C.SOLROCK, 0) <= 0:
                return -1
            if self.energy_in_hand() <= 0 or self.hand_size() > 9:
                return -1
            return 14500
        return 11000

    # -- MAIN: play ------------------------------------------------------
    def score_play(self, option):
        card = get_card(self.obs, AreaType.HAND, option.index, self.me_i)
        if card is None:
            return 0
        data = CARD_TABLE.get(card.id)
        if data is None:
            return 0
        if data.cardType == CardType.POKEMON:
            return self.score_play_pokemon(card)
        return self.score_play_trainer(card, data)

    def score_play_pokemon(self, card):
        if not self.open_bench():
            return -1
        n = self.field.get(card.id, 0)
        if card.id == C.RIOLU:
            if n >= 2 or (n >= 1 and self.field.get(C.MEGA_LUCARIO, 0) >= 1):
                return -1
            return 19200 if n == 0 else 12500
        if card.id == C.DUNSPARCE:
            if self.field.get(C.DUNSPARCE, 0) + self.field.get(C.DUDUNSPARCE, 0) >= 2:
                return -1
            return 18500 if n == 0 else 13500
        if card.id == C.SOLROCK:
            if n >= 1:
                return -1
            return 18000
        if card.id == C.LUNATONE:
            if n >= 1 or self.field.get(C.SOLROCK, 0) <= 0:
                return 400
            return 17800
        return 16000 - 200 * n

    def score_play_trainer(self, card, data):
        cid = card.id

        if cid == C.PREMIUM_POWER:
            if cid in self.played_this_turn:
                return -1
            if not self._active_can_attack():
                return 3000
            return 15000 if self.has_fighting_attacker() else 4000

        if cid == C.HEROS_CAPE:
            # tool; handled as ATTACH normally, but PLAY may be an option too
            return 14500 if self.field.get(C.MEGA_LUCARIO, 0) else 2000

        if cid == C.LILLIE:
            if self.state.supporterPlayed or self.me.deckCount <= LOW_DECK:
                return -1
            return 12000 if self.hand_size() <= 3 else 2000

        if cid == C.POFFIN:
            if not self.open_bench():
                return -1
            room = self.bench_used() <= 3
            need = self.field.get(C.RIOLU, 0) < 2
            return 13800 if (room and need) else 3000

        if cid == C.FIGHTING_GONG:
            need_energy = self.energy_in_hand() <= 0 and self._energy_short()
            need_mon = self.field.get(C.RIOLU, 0) <= 0
            return 13200 if (need_energy or need_mon) else 4000

        if cid == C.POKE_PAD:
            need_mon = (
                self.field.get(C.RIOLU, 0) <= 0
                or self.field.get(C.DUNSPARCE, 0) + self.field.get(C.DUDUNSPARCE, 0) <= 0
                or self.bench_used() < 3
            )
            return 13600 if need_mon else 3000

        if cid == C.ULTRA_BALL:
            if self.hand_size() < 3:
                return -1
            need_mon = (
                (self.field.get(C.MEGA_LUCARIO, 0) <= 0 and self.field.get(C.RIOLU, 0) > 0)
                or self.field.get(C.RIOLU, 0) <= 0
                or self.field.get(C.DUNSPARCE, 0) + self.field.get(C.DUDUNSPARCE, 0) <= 0
            )
            return 12400 if need_mon else 3500

        if cid == C.POKEGEAR:
            if self.state.supporterPlayed:
                return -1
            return 10500 if self.me.deckCount > 10 else 500

        if cid == C.BOSS:
            if self.state.supporterPlayed:
                return -1
            return self.score_boss()

        if cid == C.JUDGE:
            if self.state.supporterPlayed:
                return -1
            if self.op.handCount >= 6 and self.hand_size() >= 4:
                return 8500
            return 500

        if cid == C.GRAVITY:
            if self.state.stadiumPlayed:
                return -1
            if self.stadium_id == C.GRAVITY:
                return -1
            return 7500 if self.stadium_id else 400

        if cid == C.SWITCH:
            if not self._switch_useful():
                return 300
            active = self.my_active
            bench_ready = any(
                p is not None and p.id == C.MEGA_LUCARIO and len(p.energies) >= 1
                for p in (self.me.bench or [])
            )
            return 14000 if (bench_ready and (active is None or active.id != C.MEGA_LUCARIO)) else 9000

        if cid in (C.F_ENERGY, C.ROCK_ENERGY):
            return 1000  # energies are attached, not "played"

        return 9000

    def _active_can_attack(self):
        active = self.my_active
        if active is None:
            return False
        data = CARD_TABLE.get(active.id)
        if data is None:
            return False
        have = len(active.energies)
        return any(attack_cost(a) <= have for a in data.attacks)

    def _energy_short(self):
        for p in self.my_board():
            data = CARD_TABLE.get(p.id)
            if data is None or not data.attacks:
                continue
            need = min(attack_cost(a) for a in data.attacks)
            if len(p.energies) < need:
                return True
        return False

    def _switch_useful(self):
        active = self.my_active
        if active is None:
            return False
        if getattr(self.me, "paralyzed", False) or getattr(self.me, "asleep", False):
            return True
        if getattr(self.me, "confused", False):
            return True
        opp = self.op_active
        if opp is None:
            return False
        bench = [p for p in (self.me.bench or []) if p is not None]
        # a ready Mega Lucario on the bench beats a support body in front
        if active.id != C.MEGA_LUCARIO:
            for p in bench:
                if p.id == C.MEGA_LUCARIO and len(p.energies) >= 1 and self.best_damage(p, opp) > 0:
                    return True
        if self.best_damage(active, opp) > 0:
            return False
        for p in bench:
            if self.best_damage(p, opp) > 0:
                return True
        return False

    def score_boss(self):
        """Gust is good when it turns into a KO, or when the active is a wall."""
        active, opp = self.my_active, self.op_active
        if active is None or opp is None:
            return 300
        if self.can_ko(active, opp):
            return 300  # just attack the active
        best = 0
        for p in self.me.bench or []:
            pass
        for target in self.op.bench or []:
            if target is None:
                continue
            for attacker in self.my_board():
                if self.can_ko(attacker, target):
                    best = max(best, 5000 + prize_value(target) * 400)
        if best:
            return 9000 + best / 10
        if self.best_damage(active, opp) <= 0:
            return 8500
        return 500

    # -- MAIN: attach ----------------------------------------------------
    def score_attach(self, option):
        card = get_card(self.obs, option.area, option.index, self.me_i)
        target = get_card(self.obs, option.inPlayArea, option.inPlayIndex, self.me_i)
        if not isinstance(target, Pokemon):
            return 0
        if card is not None and card.id in (C.HEROS_CAPE,):
            if target.id == C.MEGA_LUCARIO:
                return 14600
            if target.id == C.RIOLU:
                return 13000
            return 300
        return self.energy_target_score(target, option.inPlayArea == AreaType.ACTIVE)

    def energy_target_score(self, pokemon, is_active):
        data = CARD_TABLE.get(pokemon.id)
        if data is None or not data.attacks:
            return 100
        costs = [attack_cost(a) for a in data.attacks]
        need = min(costs) if costs else 99
        have = len(pokemon.energies)
        if pokemon.id == C.MEGA_LUCARIO:
            base = 16500 if have < 2 else 3500
        elif pokemon.id == C.RIOLU:
            base = 16000 if have < 2 else 3000
        elif pokemon.id in (C.SOLROCK, C.LUNATONE):
            base = 12000 if have < need else 1500
        else:
            base = 9000 if have < need else 800
        if is_active:
            base += 200
        return base

    # -- MAIN: evolve ----------------------------------------------------
    def score_evolve(self, option):
        card = get_card(self.obs, AreaType.HAND, option.index, self.me_i)
        target = get_card(self.obs, option.inPlayArea, option.inPlayIndex, self.me_i)
        cid = card.id if card is not None else None
        if cid == C.MEGA_LUCARIO:
            base = 23000
        elif cid == C.DUDUNSPARCE:
            base = 20500
        elif cid == C.DUDUNSPARCE_EX:
            base = 19000
        else:
            base = 18000
        if isinstance(target, Pokemon):
            base += len(target.energies) * 30
        return base

    # -- MAIN: retreat ---------------------------------------------------
    def score_retreat(self):
        return 7000 if self._switch_useful() else -1

    # -- MAIN: attack ----------------------------------------------------
    def score_attack(self, option):
        active, opp = self.my_active, self.op_active
        if active is None or opp is None:
            return 800
        dmg = damage_to(active, option.attackId, opp, self.power_bonus())
        if dmg <= 0:
            return -1
        score = 1000 + min(dmg, 350)
        if opp.hp <= dmg:
            score += 2500 + prize_value(opp) * 200
        return score

    # -- energy / attached options --------------------------------------
    def score_energy(self, option):
        owner = option.playerIndex
        pokemon = get_card(self.obs, option.area, option.index, owner)
        if isinstance(pokemon, Pokemon) and owner == self.me_i:
            return 1000 - self.energy_target_score(pokemon, False) / 10
        return 500

    def score_attached(self, option):
        owner = option.playerIndex
        pokemon = get_card(self.obs, option.area, option.index, owner)
        if isinstance(pokemon, Pokemon) and owner == self.me_i:
            return 1000 - self.energy_target_score(pokemon, False) / 10
        return 500

    def score_special_condition(self, option):
        cond = option.specialConditionType
        if cond is None:
            return 0
        return {3: 50, 2: 40, 4: 30, 1: 20, 0: 10}.get(int(cond), 0)

    # -- card selections -------------------------------------------------
    def score_card(self, option):
        card = get_card(self.obs, option.area, option.index, option.playerIndex)
        if card is None:
            return 0
        ctx = self.ctx

        if ctx == SelectContext.SETUP_ACTIVE_POKEMON:
            return self.score_setup_active(card)
        if ctx in (SelectContext.SETUP_BENCH_POKEMON, SelectContext.TO_BENCH, SelectContext.TO_FIELD):
            return self.score_to_bench(card)
        if ctx in (SelectContext.SWITCH, SelectContext.TO_ACTIVE):
            return self.score_active_choice(option, card)
        if ctx == SelectContext.TO_HAND:
            return self.score_to_hand(card)
        if ctx == SelectContext.ATTACH_FROM:
            if isinstance(card, Pokemon):
                return self.energy_target_score(card, option.inPlayArea == AreaType.ACTIVE)
            return 0
        if ctx == SelectContext.ATTACH_TO:
            return 120 if card.id in ENERGY_IDS else 20
        if ctx in (SelectContext.TO_HAND_ENERGY,):
            return 120 if card.id in ENERGY_IDS else 20
        if ctx in (
            SelectContext.DISCARD,
            SelectContext.DISCARD_CARD_OR_ATTACHED_CARD,
            SelectContext.DISCARD_ENERGY,
            SelectContext.DISCARD_ENERGY_CARD,
            SelectContext.DISCARD_TOOL_CARD,
        ):
            return self.score_discard(card)
        if ctx in (SelectContext.DAMAGE_COUNTER, SelectContext.DAMAGE_COUNTER_ANY):
            if isinstance(card, Pokemon):
                if option.playerIndex == self.op_i:
                    return 10000 + prize_value(card) * 1000 - getattr(card, "hp", 0)
                return -getattr(card, "hp", 0)
            return 0
        if ctx in (
            SelectContext.TO_DECK,
            SelectContext.TO_DECK_BOTTOM,
            SelectContext.TO_PRIZE,
            SelectContext.TO_DECK_ENERGY,
        ):
            return self.score_putback(card)
        if ctx in (SelectContext.HEAL, SelectContext.REMOVE_DAMAGE_COUNTER):
            if isinstance(card, Pokemon) and option.playerIndex == self.me_i:
                return getattr(card, "maxHp", 0) - getattr(card, "hp", 0)
            return 0
        if ctx == SelectContext.EVOLVES_TO:
            return 100 if isinstance(card, Pokemon) else 0
        if ctx == SelectContext.EVOLVES_FROM:
            return -self.energy_target_score(card, False) if isinstance(card, Pokemon) else 0
        return 0

    def score_setup_active(self, card):
        if card.id == C.RIOLU:
            return 10
        if card.id == C.DUNSPARCE:
            return 9
        if card.id == C.SOLROCK:
            return 8
        if card.id == C.LUNATONE:
            return 7
        return 5

    def score_to_bench(self, card):
        data = CARD_TABLE.get(card.id)
        if data is None or data.cardType != CardType.POKEMON:
            return 0
        if card.id == C.RIOLU:
            v = 300
        elif card.id == C.DUNSPARCE:
            v = 260
        elif card.id == C.SOLROCK:
            v = 240
        elif card.id == C.LUNATONE:
            v = 230
        else:
            v = 120
        return v - 40 * self.field.get(card.id, 0) - 10 * self.bench_used()

    def score_active_choice(self, option, card):
        if not isinstance(card, Pokemon):
            return 0
        if option.playerIndex == self.op_i:
            # Boss's Orders / opponent switch-in: pick the best gust target
            return self.score_gust_target(card)
        opp = self.op_active
        score = len(card.energies) * 12
        if opp is not None and self.best_damage(card, opp) > 0:
            score += 200
        if card.id == C.MEGA_LUCARIO:
            score += 160
        elif card.id == C.SOLROCK:
            score += 70
        elif card.id == C.LUNATONE:
            score += 60
        elif card.id == C.RIOLU:
            score += 50
        return score + 1

    def score_gust_target(self, card):
        can_ko = any(self.can_ko(p, card) for p in self.my_board())
        score = prize_value(card) * 300 + (2000 if can_ko else 0)
        # prefer fragile / valuable support targets
        data = CARD_TABLE.get(card.id)
        if data is not None:
            if data.stage2 or data.stage1:
                score += 100
        score -= min(getattr(card, "hp", 0), 400)
        return score

    def score_to_hand(self, card):
        cid = card.id
        in_play = self.field.get(cid, 0)
        in_hand = self.hand.get(cid, 0)
        score = 200 - in_hand * 60

        if cid == C.RIOLU:
            score += 350 if in_play <= 0 else 100
        elif cid == C.MEGA_LUCARIO:
            score += 300 if self.field.get(C.RIOLU, 0) > 0 else 50
        elif cid == C.DUNSPARCE:
            score += 220 if self.field.get(C.DUNSPARCE, 0) + self.field.get(C.DUDUNSPARCE, 0) <= 0 else 40
        elif cid == C.DUDUNSPARCE:
            score += 240 if self.field.get(C.DUNSPARCE, 0) > 0 else 20
        elif cid == C.SOLROCK:
            score += 180 if self.field.get(C.SOLROCK, 0) <= 0 else 20
        elif cid == C.LUNATONE:
            score += 170 if self.field.get(C.LUNATONE, 0) <= 0 else 20
        elif cid in ENERGY_IDS:
            score += 200 if self.energy_in_hand() <= 0 or self._energy_short() else 20
        elif cid in (C.LILLIE, C.BOSS, C.JUDGE):
            score += 120 if not self.state.supporterPlayed else 10
        elif cid in (C.POFFIN, C.FIGHTING_GONG, C.POKE_PAD, C.ULTRA_BALL):
            score += 100
        return score

    def score_discard(self, card):
        cid = card.id
        if cid in ENERGY_IDS:
            return 55 if self.energy_in_hand() >= 2 else 15
        if self.hand.get(cid, 0) >= 2:
            return 70
        if cid in (C.MEGA_LUCARIO, C.RIOLU) and self.field.get(cid, 0) <= 0:
            return -70
        if cid in LINCHPIN:
            return -30 if self.field.get(cid, 0) <= 1 else 20
        if cid in (C.LILLIE, C.BOSS, C.JUDGE) and self.state.supporterPlayed:
            return 40
        if cid == C.GRAVITY and self.stadium_id == C.GRAVITY:
            return 40
        return 0

    def score_putback(self, card):
        cid = card.id
        if self.hand.get(cid, 0) >= 2:
            return 60
        if cid in ENERGY_IDS and self.energy_in_hand() >= 3:
            return 40
        if cid in LINCHPIN:
            return -40
        return 10


# ------------------------------------------------------------------- entry
def agent(obs_dict: dict) -> list[int]:
    try:
        if isinstance(obs_dict, dict) and obs_dict.get("select") is None:
            return MY_DECK
    except Exception:
        return MY_DECK

    try:
        obs = to_observation_class(obs_dict)
        if obs.select is None:
            return MY_DECK
        if not obs.select.option:
            return []
        return Policy(obs).choose()
    except Exception:
        return legal_fallback_dict(obs_dict if isinstance(obs_dict, dict) else {})
