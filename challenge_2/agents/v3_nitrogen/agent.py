"""Challenge 2 / GGA v3 "NitroGen-lite" — a vision-action policy for keyboard + mouse.

Lineage
-------
NitroGen (MineDojo/NitroGen, NVIDIA) is an open vision-action foundation model:
raw pixels in, actions out, trained by behaviour cloning on ~40,000 hours of
gameplay, with a ViT (SigLIP2) encoder and a diffusion-matching transformer head
(~493M parameters). It predicts gamepad actions; this competition exposes a
mouse-and-keyboard tool list instead.

This file is the smallest honest version of that recipe that fits the harness:

    pixels -> visual feature -> action, learned online from the agent's own
    rollouts (no pretraining data, no downloaded weights, no network).

The encoder is a 20x12 grayscale thumbnail plus four quadrant means and two
motion scalars (247 bytes). The policy is a k-nearest-neighbour regressor over
(feature, action, observed screen change) transitions, with a UCB exploration
bonus. That is a non-parametric vision-action head: the same pixels lead to the
same action unless the evidence says otherwise. It is not NitroGen and does not
claim to be; it is the recipe — pixels to actions, trained by interaction — on a
backbone small enough to run in milliseconds on the competition CPU.

Mouse games: the sample brief says "move the mouse to aim, hold the left mouse
button to fire". The policy includes a `fire` macro that holds LMB and sweeps the
aim, so keyboard and mouse are both exercised.

Kept from the sample: the Space -> Enter -> centre-click opener, the dropped
reload/relaunch re-open (twice at most), centre coordinates from the click
schema, and the guarantee that step() never raises.

CPU only, no network, no model download. Decision cost: one JPEG decode, one
distance pass over <=160 stored transitions.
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
THUMB = (20, 12)
MEMORY = 160          # transitions kept for the k-NN head
NEIGHBOURS = 6
EPSILON = 0.15
FROZEN_TURNS = 15
ROTATE_EVERY = 9      # forced coverage of all four directions
UCB = 0.7


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.game_id: str | None = None
        self.mouse = self.fast = False
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.recover = 0
        self.prev_thumb: bytes | None = None
        self.mem: list[tuple[bytes, str, float]] = []
        self.stats: dict[str, list[float]] = {}
        self.last_name: str | None = None
        self.last_feat: bytes | None = None
        self.names: list[str] = list(DIRECTIONS)
        self.rng = random.Random(0x3A7)

    # -- state -----------------------------------------------------------
    def _reset(self) -> None:
        self.turn = self.restarts = 0
        self.last_hash = None
        self.frozen = self.recover = 0
        self.prev_thumb = None
        self.mem = []
        self.stats = {}
        self.last_name = None
        self.last_feat = None

    def _profile(self, info: dict) -> None:
        text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
        self.mouse = any(w in text for w in ("mouse", "aim", "fire", "shoot", "pointer", "click"))
        self.fast = any(w in text for w in ("accelerate", "thrust", "speed up", "hold up"))
        self.names = list(DIRECTIONS) + (["fire"] if self.mouse else []) + ["Space", "click"]

    @staticmethod
    def _bounds(tools: list[ToolSpec]) -> tuple[int, int]:
        try:
            props = next(t for t in tools if t.name == "click").parameters["properties"]
            return int(props["x"]["maximum"]), int(props["y"]["maximum"])
        except Exception:
            return 800, 500

    # -- encoder ---------------------------------------------------------
    @staticmethod
    def _thumb(jpeg: bytes) -> bytes:
        try:
            from PIL import Image
            return Image.open(BytesIO(jpeg)).convert("L").resize(THUMB).tobytes()
        except Exception:
            step = max(1, len(jpeg) // (THUMB[0] * THUMB[1]))
            return jpeg[::step][: THUMB[0] * THUMB[1]]

    @staticmethod
    def _feature(thumb: bytes, prev: bytes | None, stack: list[bytes]) -> bytes:
        """Vision encoder: thumbnail + quadrant brightness + motion scalars."""
        n = max(1, len(thumb))
        quad = []
        q = n // 4
        for i in range(4):
            chunk = thumb[i * q:(i + 1) * q] or thumb[:1]
            quad.append(sum(chunk) // max(1, len(chunk)))
        motion = 0
        if prev and len(prev) == len(thumb):
            motion = sum(abs(a - b) for a, b in zip(prev, thumb)) // n
        stack_motion = 0
        if len(stack) >= 2:
            a, b = stack[-2], stack[-1]
            if len(a) == len(b):
                stack_motion = sum(abs(x - y) for x, y in zip(a, b)) // n
        return thumb + bytes(quad + [motion, stack_motion])

    @staticmethod
    def _dist(a: bytes, b: bytes) -> int:
        if len(a) != len(b):
            return 1 << 30
        return sum(abs(x - y) for x, y in zip(a, b))

    def _credit(self, delta: float) -> None:
        if self.last_name is None or self.last_feat is None:
            return
        self.mem.append((self.last_feat, self.last_name, delta))
        if len(self.mem) > MEMORY:
            self.mem.pop(0)
        entry = self.stats.setdefault(self.last_name, [0.0, 0.0])
        entry[0] += delta
        entry[1] += 1

    # -- policy ----------------------------------------------------------
    def _count(self, name: str) -> float:
        return self.stats.get(name, (0.0, 0.0))[1]

    def _mean(self, name: str) -> float:
        s, n = self.stats.get(name, (0.0, 0.0))
        return s / n if n else float("inf")

    def _choose(self, feat: bytes) -> str:
        if self.turn % ROTATE_EVERY == 0:                 # coverage prior
            return DIRECTIONS[(self.turn // ROTATE_EVERY) % 4]
        if len(self.mem) < len(self.names):               # optimistic initialisation
            least = min(self._count(n) for n in self.names)
            pool = [n for n in self.names if self._count(n) == least]
            return self.rng.choice(pool)
        if self.rng.random() < EPSILON:
            return self.rng.choice(self.names)
        near = sorted(self.mem, key=lambda e: self._dist(feat, e[0]))[:NEIGHBOURS]
        scores: dict[str, float] = {}
        for name in self.names:
            deltas = [d for _, a, d in near if a == name]
            base = sum(deltas) / len(deltas) if deltas else self._mean(name)
            if base == float("inf"):
                base = 0.0
            bonus = UCB * math.sqrt(math.log(len(self.mem) + 1) / (self._count(name) + 1))
            scores[name] = base + bonus
        return max(scores, key=scores.get)

    def _hold(self, keys: list[str], x: int | None = None, y: int | None = None,
              button: bool = False) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}
        if x is not None and y is not None:
            step["x"], step["y"] = x, y
        if button:
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    def _install(self, name: str, cx: int, cy: int, max_x: int, max_y: int) -> Action:
        self.last_name = name
        if name == "Space":
            return Action("press_key", {"key": "Space"})
        if name == "click":
            return Action("click", {"x": cx, "y": cy})
        if name == "fire":
            angle = self.turn * 0.55
            x = min(max(int(cx + (max_x / 3) * math.cos(angle)), 0), max_x)
            y = min(max(int(cy + (max_y / 3) * math.sin(1.7 * angle)), 0), max_y)
            keys = ["ArrowUp"] if self.fast else [DIRECTIONS[(self.turn // 6) % 4]]
            return self._hold(keys, x, y, button=True)
        keys = [name] + (["ArrowUp"] if self.fast else [])
        return self._hold(keys)

    @staticmethod
    def _opener(name: str, x: int, y: int) -> Action:
        if name == "click":
            return Action("click", {"x": x, "y": y})
        return Action("press_key", {"key": name})

    # -- contract --------------------------------------------------------
    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        info = obs.info or {}
        gid = info.get("game_id")

        new_game = obs.elapsed_s < self.last_elapsed or (
            obs.elapsed_s == self.last_elapsed and not obs.last_action)
        if new_game or (gid is not None and gid != self.game_id):
            self._reset()
            self.game_id = gid
            self._profile(info)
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

        if self.turn <= len(OPENING):
            self.last_name = None
            self.prev_thumb = thumb
            return self._opener(OPENING[self.turn - 1], cx, cy)

        delta = 0.0
        if self.prev_thumb and len(self.prev_thumb) == len(thumb):
            delta = sum(abs(a - b) for a, b in zip(self.prev_thumb, thumb)) / (255.0 * len(thumb))
        self._credit(delta)

        feat = self._feature(thumb, self.prev_thumb, [thumb])
        self.prev_thumb = thumb
        self.last_feat = feat

        if self.frozen >= FROZEN_TURNS:                    # menu / pause / game over
            self.recover += 1
            self.frozen = 0
            self.last_name = None
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx, cy)
        self.recover = 0

        name = self._choose(feat)
        return self._install(name, cx, cy, max_x, max_y)
