"""Challenge 2 / GGA v5 "Gamer-lite" — memory, reasoning and streaming RL.

Lineage
-------
Gamer (RainBowLuoCS/Gamer, miHoYo) is a generalist vision-language-action model
for long-horizon real-time games: screen observations, short-term history,
long-term memory and reasoning, with continual pretraining, online RL and a
streaming inference engine that cuts request latency by about 20x.

This is the same recipe on a backbone that fits the harness. No weights, no
network, no GPU:

    observations   -> 4x3 luma descriptor (the "visual token")
    short-term     -> the last 12 states, used for loop detection
    long-term      -> Q(s,a), visit counts and first-seen turns
    reasoning      -> a planner that breaks loops and confirms stalled screens
    streaming      -> one descriptor per step, a bounded trace set, immediate
                      reply; the held program keeps playing while we think
    online RL      -> Watkins' Q(lambda): eligibility traces over recent
                      (state, action) pairs, updated from the frame-change
                      reward on every grid point

The result is a small, self-contained agent that remembers where it has been,
notices when it is going in circles, deliberately re-opens a stuck screen, and
improves its macro choice online. It is not the Gamer model; it is the training
and inference recipe, shrunk until it runs in a few milliseconds on CPU.

Kept from the sample: Space -> Enter -> centre-click opener, dropped
reload/relaunch re-open, click bounds from the tool schema, no exceptions out of
step(). Mouse games hold LMB and sweep the aim; accelerated games hold ArrowUp.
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
ROTATE_EVERY = 8
ALPHA = 0.25
GAMMA = 0.92
LAMBDA = 0.70
EPSILON = 0.12
MAX_STATES = 512
MAX_TRACES = 48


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
        # long-term memory
        self.q: dict[str, list[float]] = {}
        self.visits: dict[str, list[int]] = {}
        self.first_seen: dict[str, int] = {}
        # short-term memory
        self.hist: list[str] = []
        # streaming RL state
        self.traces: dict[tuple[str, int], float] = {}
        self.streak = 0
        self.last_name: str | None = None
        self.rng = random.Random(0x6A3E)

    # -- state -----------------------------------------------------------
    def _reset(self) -> None:
        self.turn = self.restarts = 0
        self.last_hash = None
        self.frozen = self.recover = 0
        self.prev_thumb = None
        self.prev_state = None
        self.prev_a = 0
        self.q = {}
        self.visits = {}
        self.first_seen = {}
        self.hist = []
        self.traces = {}
        self.streak = 0
        self.last_name = None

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

    # -- streaming encoder ----------------------------------------------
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
        uniform = (max(cells) - min(cells)) < 10
        return f"{bits:03x}{'u' if uniform else 'n'}", uniform

    # -- memory + RL -----------------------------------------------------
    def _row(self, state: str) -> list[float]:
        row = self.q.get(state)
        if row is None:
            row = [0.8] * len(self.names)        # optimistic for every macro
            self.q[state] = row
            self.visits[state] = [0] * len(self.names)
            self.first_seen.setdefault(state, self.turn)
            if len(self.q) > MAX_STATES:         # bounded long-term memory
                for key in list(self.q)[: MAX_STATES // 2]:
                    self.q.pop(key, None)
                    self.visits.pop(key, None)
                    self.first_seen.pop(key, None)
        return row

    def _learn(self, reward: float, state: str) -> None:
        """Watkins' Q(lambda) with a bounded eligibility trace."""
        if self.prev_state is None:
            return
        s, a = self.prev_state, self.prev_a
        row = self._row(s)
        td = reward + GAMMA * max(self._row(state)) - row[a]
        key = (s, a)
        self.traces[key] = self.traces.get(key, 0.0) + 1.0
        for k, e in list(self.traces.items()):
            ts, ta = k
            self._row(ts)[ta] += ALPHA * td * e
            ne = e * GAMMA * LAMBDA
            if ne < 0.01:
                self.traces.pop(k, None)
            else:
                self.traces[k] = ne
        if len(self.traces) > MAX_TRACES:        # keep the most recent traces
            for k in list(self.traces)[: MAX_TRACES // 2]:
                self.traces.pop(k, None)

    def _loop(self, state: str) -> bool:
        return self.hist.count(state) >= 4

    def _choose(self, state: str, uniform: bool) -> int:
        """Reasoning: coverage, loop-breaking, stall recovery, then exploit."""
        if self.turn % ROTATE_EVERY == 0:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // ROTATE_EVERY) % 4])
        if self.streak >= 6:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // 6) % 4])
        if self._loop(state):
            counts = self._row(state) and self.visits.setdefault(state, [0] * len(self.names))
            least = min(counts)
            pool = [i for i, c in enumerate(counts) if c == least]
            return self.rng.choice(pool)
        if uniform and self.turn % 6 == 0:       # stuck title card / pause screen
            return self.names.index("Space" if (self.turn // 6) % 2 else "click")
        if self.rng.random() < EPSILON:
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
            angle = self.turn * 0.5
            x = min(max(int(cx + (max_x / 3) * math.cos(angle)), 0), max_x)
            y = min(max(int(cy + (max_y / 3) * math.sin(1.6 * angle)), 0), max_y)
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
        novelty = 0.0 if state in self.q else 0.1
        reward = min(1.0, delta * 4.0) + novelty + 0.01
        self._learn(reward, state)
        self.prev_thumb = thumb
        self.hist.append(state)
        self.hist = self.hist[-12:]

        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            self.last_name = None
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx, cy)
        self.recover = 0

        idx = self._choose(state, uniform)
        name = self.names[idx % len(self.names)]
        self.streak = self.streak + 1 if name == self.last_name else 0
        self.prev_state, self.prev_a = state, idx
        self._row(state)[idx] += 0.0             # touch; also grows visit row
        self.visits[state][idx] += 1
        return self._install(idx, cx, cy, max_x, max_y)
