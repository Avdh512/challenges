"""Challenge 2 / GGA v4 "Cradle-lite" — a VLM-style scene reader plus tabular RL.

Lineage
-------
Cradle (BAAI-Agents/Cradle) puts a vision-language model in a general computer
control loop: screenshot -> caption/reasoning -> keyboard and mouse. DreamerV3
(danijar/dreamerv3) learns a policy from pixels with a world model and RL.

Neither can run here: there is no network at scoring time, no downloadable
weights, and a forward pass would blow the 200 ms action grid. This file keeps
the *loop* and shrinks the backbone:

    scene descriptor  ~= the VLM's caption
    keyword brief     ~= the language prior
    tabular Q-learning ~= the RL update
    stalled-screen    ~= the deliberate "reasoning" intervention

The descriptor quantises a 4x3 luma grid into a 12-bit state and flags uniform
screens. Q-learning runs over those states with optimistic initialisation, so
every macro is tried at least once even though the harness never exposes a
reward. The reward is the one signal the agent can see immediately: screen change
plus a novelty bonus, with a small survival term.

Kept from the sample: Space -> Enter -> centre-click opener, dropped
reload/relaunch re-open, click bounds from the tool schema, no exceptions out of
step(). Mouse games get a held-left-button fire macro; accelerated games keep
ArrowUp held while steering.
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
THUMB = (16, 10)
FROZEN_TURNS = 15
ROTATE_EVERY = 10
ALPHA = 0.30
GAMMA = 0.90
EPS_START, EPS_FLOOR, EPS_DECAY = 0.35, 0.05, 0.985
MAX_STATES = 4096


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.game_id: str | None = None
        self.mouse = self.fast = False
        self.names: list[str] = list(DIRECTIONS)
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.recover = 0
        self.prev_thumb: bytes | None = None
        self.prev_state: str | None = None
        self.prev_a = 0
        self.q: dict[str, list[float]] = {}
        self.seen: set[str] = set()
        self.recent: list[float] = []
        self.streak = 0
        self.last_name: str | None = None
        self.since_confirm = 0
        self.rng = random.Random(0xB1A5E)

    # -- state -----------------------------------------------------------
    def _reset(self) -> None:
        self.turn = self.restarts = 0
        self.last_hash = None
        self.frozen = self.recover = 0
        self.prev_thumb = None
        self.prev_state = None
        self.prev_a = 0
        self.q = {}
        self.seen = set()
        self.recent = []
        self.streak = 0
        self.last_name = None
        self.since_confirm = 0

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

    # -- vision ----------------------------------------------------------
    @staticmethod
    def _thumb(jpeg: bytes) -> bytes:
        try:
            from PIL import Image
            return Image.open(BytesIO(jpeg)).convert("L").resize(THUMB).tobytes()
        except Exception:
            step = max(1, len(jpeg) // (THUMB[0] * THUMB[1]))
            out = jpeg[::step][: THUMB[0] * THUMB[1]]
            return out + bytes(THUMB[0] * THUMB[1] - len(out))

    @staticmethod
    def _describe(thumb: bytes) -> tuple[str, bool]:
        """Scene descriptor: 4x3 luma cells -> 12 bits + a uniform-screen flag."""
        w, h = THUMB
        cells = []
        for cy in range(3):
            for cx in range(4):
                xs = range(cx * w // 4, (cx + 1) * w // 4)
                ys = range(cy * h // 3, (cy + 1) * h // 3)
                vals = [thumb[y * w + x] for y in ys for x in xs]
                cells.append(sum(vals) // max(1, len(vals)))
        mean = sum(cells) / len(cells)
        bits = 0
        for cell in cells:
            bits = (bits << 1) | (1 if cell >= mean else 0)
        contrast = max(cells) - min(cells)
        uniform = contrast < 10
        return f"{bits:03x}{'u' if uniform else 'n'}", uniform

    # -- RL --------------------------------------------------------------
    def _row(self, state: str) -> list[float]:
        row = self.q.get(state)
        if row is None:
            row = [0.9] * len(self.names)       # optimistic: try every macro once
            self.q[state] = row
        return row

    def _learn(self, reward: float, state: str) -> None:
        if self.prev_state is None:
            return
        row = self._row(self.prev_state)
        target = reward + GAMMA * max(self._row(state))
        row[self.prev_a] += ALPHA * (target - row[self.prev_a])
        if len(self.q) > MAX_STATES:            # bound memory: drop the oldest half
            for key in list(self.q)[: MAX_STATES // 2]:
                self.q.pop(key, None)
                self.seen.discard(key)

    def _choose(self, state: str) -> int:
        if self.turn % ROTATE_EVERY == 0:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // ROTATE_EVERY) % 4])
        if self.streak >= 5:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // 5) % 4])
        # deliberate intervention: stalled screen -> confirm the UI, then resume
        if len(self.recent) >= 12 and sum(self.recent[-12:]) / 12 < 0.004 and self.since_confirm >= 3:
            self.since_confirm = 0
            return self.names.index("Space" if (self.turn // 3) % 2 else "click")
        eps = max(EPS_FLOOR, EPS_START * (EPS_DECAY ** self.turn))
        if self.rng.random() < eps:
            return self.rng.randrange(len(self.names))
        row = self._row(state)
        best = max(row)
        return self.rng.choice([i for i, v in enumerate(row) if v == best])

    # -- actions ---------------------------------------------------------
    def _hold(self, keys: list[str], x: int | None = None, y: int | None = None,
              button: bool = False) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}
        if x is not None and y is not None:
            step["x"], step["y"] = x, y
        if button:
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    def _install(self, idx: int, cx: int, cy: int, max_x: int, max_y: int) -> Action:
        name = self.names[idx % len(self.names)]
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
        state, uniform = self._describe(thumb)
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
        reward = min(1.0, delta * 4.0) + (0.08 if state not in self.seen else 0.0) + 0.01
        self.seen.add(state)
        self.recent.append(delta)
        self.recent = self.recent[-24:]
        self._learn(reward, state)
        self.prev_thumb = thumb
        self.since_confirm += 1

        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            self.last_name = None
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx, cy)
        self.recover = 0
        if uniform and self.turn % 7 == 0:       # title card that still re-renders
            self.last_name = None
            return self._opener(OPENING[(self.turn // 7) % len(OPENING)], cx, cy)

        idx = self._choose(state)
        name = self.names[idx % len(self.names)]
        self.streak = self.streak + 1 if name == self.last_name else 0
        self.prev_state, self.prev_a = state, idx
        return self._install(idx, cx, cy, max_x, max_y)
