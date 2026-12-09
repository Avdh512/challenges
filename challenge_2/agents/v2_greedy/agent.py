"""Challenge 2 / GGA v2 "greedy first" agent.

Derived from the competition sample (`agents/sample_baseline/agent.py`).
Same one-file contract, same opener, one algorithmic change:

    Greedy action selection on the only reward the agent can see before the
    episode ends: how much the screen changed after its last macro action.

Why this is a fair generalist prior
-----------------------------------
A browser game rarely tells the agent "that was progress". It does tell it,
indirectly, that *something happened*: the frame moved, an animation played, a
menu closed, a bullet left the ship. v2 treats the per-turn frame delta as the
immediate reward and runs an epsilon-greedy bandit over a small library of
macro actions. It is greedy in the RL sense: exploit the action with the best
average immediate delta, explore occasionally, and reset the statistics when a
new game starts.

The candidate library is deliberately tiny and game-agnostic:

    hold Right / Down / Left / Up      movement or turn-based stepping
    fire (mouse games only)            hold LMB, sweep the aim
    Space                              confirm / restart / pause toggle
    click centre                       menu buttons

The delta is the mean absolute difference of a 32x24 grayscale thumbnail. PIL
is present in the Kaggle image; if it is ever missing, the fallback compares a
fixed byte sample of the JPEG, which is coarser but cannot crash.

Kept from the sample: the Space -> Enter -> centre-click opener, the dropped
reload/relaunch re-open (twice at most), centre coordinates from the click tool
schema, and the guarantee that step() never raises.

Added safety: a frozen screen (15 identical frame hashes) replays the opener,
because a greedy bandit on a dead screen would otherwise keep exploiting the
last action forever.

CPU only, no network, no model. Decision cost is one JPEG decode + resize and a
few arithmetic ops: well inside the 200 ms grid and the 90 s deadline.
"""
from __future__ import annotations

import hashlib
import math
import random
from io import BytesIO

from gga.protocol import Action, Observation, ToolSpec

OPENING = ("Space", "Enter", "click")
RESTARTS = ("reload", "relaunch")
DIRECTIONS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")

HOLD_TURNS = 6            # ~1.2 s per macro action before re-deciding
FROZEN_TURNS = 15         # ~3 s of identical frames = menu / game over
EPSILON = 0.20            # explore one turn in five
THUMB = (32, 24)


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.game_id: str | None = None
        self.mouse = False
        self.fast = False
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.recover = 0
        self.prev_thumb: bytes | None = None
        self.last_candidate: str | None = None
        self.stats: dict[str, list[float]] = {}    # name -> [sum_delta, count]
        self.rng = random.Random(0xC0FFEE)

    # -- state -----------------------------------------------------------
    def _reset(self) -> None:
        self.turn = 0
        self.restarts = 0
        self.last_hash = None
        self.frozen = 0
        self.recover = 0
        self.prev_thumb = None
        self.last_candidate = None
        self.stats = {}

    @staticmethod
    def _bounds(tools: list[ToolSpec]) -> tuple[int, int]:
        try:
            props = next(t for t in tools if t.name == "click").parameters["properties"]
            return int(props["x"]["maximum"]), int(props["y"]["maximum"])
        except Exception:
            return 800, 500

    @staticmethod
    def _opener(name: str, x: int, y: int) -> Action:
        if name == "click":
            return Action("click", {"x": x, "y": y})
        return Action("press_key", {"key": name})

    # -- perception ------------------------------------------------------
    @staticmethod
    def _thumb(jpeg: bytes) -> bytes:
        try:
            from PIL import Image
            im = Image.open(BytesIO(jpeg)).convert("L").resize(THUMB)
            return im.tobytes()
        except Exception:
            step = max(1, len(jpeg) // 512)
            return jpeg[::step]

    @staticmethod
    def _delta(a: bytes | None, b: bytes) -> float:
        if not a or len(a) != len(b):
            return 0.0
        return sum(abs(x - y) for x, y in zip(a, b)) / len(b)

    def _credit(self, thumb: bytes) -> None:
        """Pay the previous macro action for the screen change it produced."""
        if self.last_candidate is not None:
            d = self._delta(self.prev_thumb, thumb)
            entry = self.stats.setdefault(self.last_candidate, [0.0, 0.0])
            entry[0] += d
            entry[1] += 1

    # -- candidates ------------------------------------------------------
    def _candidates(self) -> list[str]:
        names = list(DIRECTIONS)
        if self.mouse:
            names.append("fire")
        names += ["Space", "click"]
        return names

    def _mean(self, name: str) -> float:
        s, n = self.stats.get(name, (0.0, 0.0))
        return s / n if n else float("inf")    # optimistic: try everything once

    def _choose(self) -> str:
        names = self._candidates()
        if self.rng.random() < EPSILON:
            # explore the least-tried action, ties broken randomly
            least = min(self.stats.get(n, (0.0, 0.0))[1] for n in names)
            pool = [n for n in names if self.stats.get(n, (0.0, 0.0))[1] == least]
            return self.rng.choice(pool)
        best = max(self._mean(n) for n in names)
        pool = [n for n in names if self._mean(n) == best]
        return self.rng.choice(pool)

    # -- programs --------------------------------------------------------
    def _hold(self, keys: list[str], x: int | None = None, y: int | None = None,
              button: bool = False) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}
        if x is not None and y is not None:
            step["x"], step["y"] = x, y
        if button:
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    def _install(self, name: str, turn: int, cx: int, cy: int,
                 max_x: int, max_y: int) -> Action:
        self.last_candidate = name
        if name == "Space":
            return Action("press_key", {"key": "Space"})
        if name == "click":
            return Action("click", {"x": cx, "y": cy})
        if name == "fire":
            angle = turn * 0.55
            x = min(max(int(cx + (max_x / 3) * math.cos(angle)), 0), max_x)
            y = min(max(int(cy + (max_y / 3) * math.sin(2 * angle)), 0), max_y)
            keys = ["ArrowUp"] if self.fast else [DIRECTIONS[(turn // HOLD_TURNS) % 4]]
            return self._hold(keys, x, y, button=True)
        keys = [name]
        if self.fast:
            keys.append("ArrowUp")
        return self._hold(keys)

    # -- contract --------------------------------------------------------
    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        info = obs.info or {}
        gid = info.get("game_id")

        new_game = obs.elapsed_s < self.last_elapsed or (
            obs.elapsed_s == self.last_elapsed and not obs.last_action)
        if new_game or (gid is not None and gid != self.game_id):
            self._reset()
            self.game_id = gid
            text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
            self.mouse = any(w in text for w in ("mouse", "aim", "fire", "shoot", "pointer", "click"))
            self.fast = any(w in text for w in ("accelerate", "thrust", "speed up", "hold up"))
        elif self.restarts < 2 and any(
                d.get("code") in RESTARTS for d in (obs.last_action or {}).get("dropped", [])):
            self.turn, self.restarts = 0, self.restarts + 1
            self.recover = 0

        self.last_elapsed = obs.elapsed_s
        self.turn += 1

        max_x, max_y = self._bounds(tools)
        cx, cy = max_x // 2, max_y // 2

        thumb = self._thumb(obs.image)

        digest = hashlib.blake2b(obs.image, digest_size=8).digest()
        if digest == self.last_hash:
            self.frozen += 1
        else:
            self.frozen = 0
            self.last_hash = digest

        # opening
        if self.turn <= len(OPENING):
            self.last_candidate = None
            self.prev_thumb = thumb
            return self._opener(OPENING[self.turn - 1], cx, cy)

        # credit the previous macro action with what just happened
        self._credit(thumb)
        self.prev_thumb = thumb

        # dead screen: replay the opener instead of exploiting a no-op
        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            self.last_candidate = None
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx, cy)
        self.recover = 0

        # greedy decision, re-evaluated every HOLD_TURNS; the held program
        # keeps playing in between, so re-issue the same action cheaply
        if self.last_candidate is None or self.turn % HOLD_TURNS == 0:
            name = self._choose()
        else:
            name = self.last_candidate
        return self._install(name, self.turn, cx, cy, max_x, max_y)
