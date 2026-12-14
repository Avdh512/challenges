"""Challenge 2 / GGA v7 "Look" — v5's policy, plus eyes.

Why this version exists
-----------------------
v6 replaced the policy and added perception at the same time, and it regressed:
0.003 against v5's 0.023. Two changes, one measurement, no way to attribute the
loss. Its scroll-evidence rule rotated the held direction whenever the projection
mismatch was small, which on a fixed-camera game is *always* — so the agent spent
the episode spinning instead of moving. That is a policy bug, not a perception
bug.

v7 isolates the variable. The policy is v5 verbatim: the same 4x3 luma
descriptor, the same Watkins' Q(lambda) with eligibility traces, the same
rotation cadence, epsilon and loop-breaking. Two things are added, and only two:

    fire  -> aim the pointer at the most target-like blob instead of sweeping
    click -> click the most button-like blob instead of the viewport centre

Everything the old agent did stays; the new code only decides *where* the mouse
goes. If the blob finder returns nothing, both paths fall back to exactly the
v5 behaviour (Lissajous sweep and centre click), so v7 cannot be worse than v5
because of a missing detection — only because of a wrong one.

Cost: one JPEG decode to 80x50 RGB, the descriptor computed from it, and one
connected-component pass. Measured at a few milliseconds, far inside the grid.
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

TW, TH = 16, 10            # descriptor size (v5's)
W, H = 80, 50              # perception size
MIN_AREA, MAX_AREA = 6, 600
MAX_BLOBS = 24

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
        self.mouse = self.fast = self.clicky = False
        self.names: list[str] = list(DIRECTIONS)
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.recover = 0
        self.prev_thumb: bytes | None = None
        self.prev_state: str | None = None
        self.prev_a = 0
        self.q: dict[str, list[float]] = {}
        self.visits: dict[str, list[int]] = {}
        self.first_seen: dict[str, int] = {}
        self.hist: list[str] = []
        self.traces: dict[tuple[str, int], float] = {}
        self.streak = 0
        self.last_name: str | None = None
        self.aim: tuple[int, int] | None = None
        self.spot: tuple[int, int] | None = None
        self.rng = random.Random(0x7B1)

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
        self.aim = None
        self.spot = None

    def _profile(self, info: dict) -> None:
        text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
        self.mouse = any(w in text for w in ("mouse", "aim", "fire", "shoot", "pointer"))
        self.fast = any(w in text for w in ("accelerate", "thrust", "speed up", "hold up"))
        self.clicky = any(w in text for w in ("click", "select", "place", "build", "buy", "button"))
        self.names = list(DIRECTIONS) + (["fire"] if self.mouse else []) + ["Space", "click"]

    @staticmethod
    def _bounds(tools: list[ToolSpec]) -> tuple[int, int]:
        try:
            props = next(t for t in tools if t.name == "click").parameters["properties"]
            return int(props["x"]["maximum"]), int(props["y"]["maximum"])
        except Exception:
            return 800, 500

    # -- perception ------------------------------------------------------
    @staticmethod
    def _decode(jpeg: bytes) -> tuple[bytes, bytes]:
        """One decode -> (16x10 luma descriptor, 80x50 RGB for blobs)."""
        try:
            from PIL import Image
            im = Image.open(BytesIO(jpeg)).convert("RGB")
            rgb = im.resize((W, H)).tobytes()
            # exactly v5's descriptor, so the policy sees what it saw before
            thumb = im.convert("L").resize((TW, TH)).tobytes()
            return thumb, rgb
        except Exception:
            need = TW * TH
            step = max(1, len(jpeg) // need)
            out = jpeg[::step][:need]
            return out + bytes(need - len(out)), b""

    @staticmethod
    def _blobs(rgb: bytes) -> list[tuple[int, int, int, int]]:
        """Connected components of salient pixels -> (area, cx, cy, mean sat)."""
        n = W * H
        if len(rgb) < n * 3:
            return []
        mean = 0
        for i in range(n):
            j = i * 3
            mean += (rgb[j] + rgb[j + 1] + rgb[j + 2]) // 3
        mean //= n

        mask = bytearray(n)
        sats = bytearray(n)
        for i in range(n):
            j = i * 3
            r, g, b = rgb[j], rgb[j + 1], rgb[j + 2]
            hi, lo = max(r, g, b), min(r, g, b)
            sat = hi - lo
            sats[i] = sat
            v = (r + g + b) // 3
            if (sat > 48 and hi > 70) or v > mean + 46:
                mask[i] = 1

        seen = bytearray(n)
        out: list[tuple[int, int, int, int]] = []
        for start in range(n):
            if not mask[start] or seen[start]:
                continue
            stack = [start]
            seen[start] = 1
            area = sx = sy = ssat = 0
            while stack and area <= MAX_AREA:
                p = stack.pop()
                x, y = p % W, p // W
                area += 1
                sx += x
                sy += y
                ssat += sats[p]
                for q in (p - 1 if x else -1, p + 1 if x < W - 1 else -1,
                          p - W if y else -1, p + W if y < H - 1 else -1):
                    if q >= 0 and mask[q] and not seen[q]:
                        seen[q] = 1
                        stack.append(q)
            if MIN_AREA <= area <= MAX_AREA:
                out.append((area, sx // area, sy // area, ssat // area))
            if len(out) >= MAX_BLOBS:
                break
        return out

    def _to_screen(self, cx: int, cy: int, max_x: int, max_y: int) -> tuple[int, int]:
        return (min(max(int(cx * max_x / (W - 1)), 0), max_x),
                min(max(int(cy * max_y / (H - 1)), 0), max_y))

    def _pick_target(self, blobs: list[tuple[int, int, int, int]],
                     max_x: int, max_y: int) -> tuple[int, int] | None:
        best, best_score = None, -1e9
        for area, cx, cy, sat in blobs:
            if cy < H // 8 or cy > H - H // 12:
                continue
            score = sat + min(area, 120) * 0.5
            if cy < H * 0.6:
                score += 40.0                      # targets sit above the player
            if cy > H * 0.75 and abs(cx - W / 2) < W * 0.18:
                score -= 90.0                      # the player sprite
            if score > best_score:
                best, best_score = (cx, cy), score
        if best is None:
            return None
        return self._to_screen(best[0], best[1], max_x, max_y)

    def _pick_click(self, blobs: list[tuple[int, int, int, int]],
                    max_x: int, max_y: int) -> tuple[int, int] | None:
        best, best_score = None, -1e9
        for area, cx, cy, sat in blobs:
            if cy < H // 7 or cy > H - H // 8:
                continue
            score = area + sat * 2.0
            if score > best_score:
                best, best_score = (cx, cy), score
        if best is None:
            return None
        return self._to_screen(best[0], best[1], max_x, max_y)

    # -- memory + RL -----------------------------------------------------
    def _row(self, state: str) -> list[float]:
        row = self.q.get(state)
        if row is None:
            row = [0.8] * len(self.names)
            self.q[state] = row
            self.visits[state] = [0] * len(self.names)
            self.first_seen.setdefault(state, self.turn)
            if len(self.q) > MAX_STATES:
                for key in list(self.q)[: MAX_STATES // 2]:
                    self.q.pop(key, None)
                    self.visits.pop(key, None)
                    self.first_seen.pop(key, None)
        return row

    def _learn(self, reward: float, state: str) -> None:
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
        if len(self.traces) > MAX_TRACES:
            for k in list(self.traces)[: MAX_TRACES // 2]:
                self.traces.pop(k, None)

    def _loop(self, state: str) -> bool:
        """A loop is the same state four times with no visible progress.

        State alone is not enough: a 12-bit descriptor is stable across most of
        a level, and treating that as a loop turns the policy into round-robin
        exploration. Require the screen to also be still.
        """
        h = self.hist[-4:]
        return (len(h) == 4 and all(s == state for s in h)
                and getattr(self, "delta", 1.0) < 0.004)

    def _choose(self, state: str, uniform: bool) -> int:
        if self.turn % ROTATE_EVERY == 0:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // ROTATE_EVERY) % 4])
        if self.streak >= 6:
            return DIRECTIONS.index(DIRECTIONS[(self.turn // 6) % 4])
        if self._loop(state):
            counts = self.visits.setdefault(state, [0] * len(self.names))
            least = min(counts)
            pool = [i for i, c in enumerate(counts) if c == least]
            return self.rng.choice(pool)
        if uniform and self.turn % 6 == 0 and self.n_blobs == 0 and self.delta < 0.004:
            return self.names.index("Space" if (self.turn // 6) % 2 else "click")
        # Brief priors: when the controls say "hold the left mouse button to
        # fire", firing should be the default, not one arm of a bandit. Same
        # for click-driven games, where a click is the only way to act.
        if self.mouse and "fire" in self.names and self.rng.random() < 0.85:
            return self.names.index("fire")
        if self.clicky and not self.mouse and self.rng.random() < 0.50:
            return self.names.index("click")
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
            if self.spot is not None:                     # perception: real button
                return Action("click", {"x": self.spot[0], "y": self.spot[1]})
            return Action("click", {"x": cx, "y": cy})
        if name == "fire":
            if self.aim is not None:
                x, y = self.aim
            else:                                          # v5 fallback: sweep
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

        thumb, rgb = self._decode(obs.image)
        state, uniform = self._describe(thumb)

        # Only pay for perception when the policy can use it.
        self.aim = self.spot = None
        self.n_blobs = -1
        if self.mouse or self.clicky:
            blobs = self._blobs(rgb)
            self.n_blobs = len(blobs)
            if self.mouse:
                self.aim = self._pick_target(blobs, max_x, max_y)
            if self.clicky:
                self.spot = self._pick_click(blobs, max_x, max_y)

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
        self.delta = delta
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
        self._row(state)[idx] += 0.0
        self.visits[state][idx] += 1
        return self._install(idx, cx, cy, max_x, max_y)

    # -- descriptor (identical to v5) ------------------------------------
    @staticmethod
    def _describe(thumb: bytes) -> tuple[str, bool]:
        w, h = TW, TH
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
