"""Challenge 2 / GGA v7 "Drex" — the organisers' decision model, edited and optimised.

Where this comes from
---------------------
`martynaplomecka/gga-starter-drex-max-decision-model` is the organisers' starter
for the competition: a small 255-way decision model (`readout.safetensors`) that
scores a fixed menu of inputs from one screenshot. It is the only strong public
recipe whose weights are a public Kaggle model that the kernel can attach, so it
is the one we can adapt without a second model, a second dataset or an internet
call.

What is kept exactly
--------------------
The option table is the model's contract: 1 wait + 59 key holds + 195 click
cells = 255 outputs. Reordering it, adding an option or changing a click cell
would shift the readout and silently invalidate the weights, so `KEYS`, `GRID`,
`CELLS`, `OPTIONS` and `QUESTION` are byte-for-byte the starter's. The model
call is the starter's too: one RGB frame, one state string, one question.

What changed (and why)
----------------------
1. **0.2 s reply pacing, not 1.25 s.** The public latency study in the 0.429
   notebook measures a perfect scripted `off_line` player at 0.825 at 0 s,
   0.259 at 0.4 s and 0.118 at 1.25 s. The starter waits 1.25 s by design, which
   throws away six action-grid slots per decision. We reply on the next grid
   point instead and let the model's own thought time set the floor.
2. **Turn mode.** In grid/turn-based games a held key usually moves once; the
   held input then keeps the key down after the move. The brief is scanned for
   turn/grid/tile/dungeon/puzzle language and holds become single taps.
3. **Start step.** Three deterministic inputs (Space, Enter, centre click) before
   the model is asked. Title cards are the cheapest points in the benchmark and
   the model should not spend its first seconds guessing at one.
4. **Static-screen recovery.** A game that has not changed a pixel for ten turns
   is paused, dead or waiting for a specific input. Release everything, tap
   Space, then Enter, then click the brightest blob rather than repeating a hold.
5. **No-idle bias.** If the screen is moving, a second consecutive `wait` is
   overruled by the best non-wait option. Waiting is still allowed when the
   screen is genuinely still (it is how the agent releases a held key).
6. **Mouse-fire mapping.** The starter's click cells are single clicks. In a
   brief that says aim/fire/shoot, a click becomes "put the pointer there and
   hold the left button", and held movement keeps firing at the last point.
   That is the difference between one shot and a stream.
7. **Graceful fallback.** If the weights are missing or the model raises, a
   compact version of the v5 scheduler keeps the agent legal instead of killing
   the run. Every path returns a known tool with JSON-safe params.

No network, no second dataset, no GPU requirement. The model is found under
`/kaggle/input` at scoring time; locally the fallback is exercised by the smoke
and latency tests.
"""
from __future__ import annotations

import hashlib
import math
import random
import sys
import time
from io import BytesIO
from pathlib import Path

from gga.protocol import Action, Observation, ToolSpec

OPENING = ("Space", "Enter", "click")
RESTARTS = ("reload", "relaunch")
DIRECTIONS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")

# ---- the model's fixed 255-option contract (do not edit; see module doc) ----
KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'], ['d'],
        ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'], *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],
        *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],
        *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]
GRID = 15, 13
CELLS = [((c + 0.5) / GRID[0], (r + 0.5) / GRID[1]) for r in range(GRID[1]) for c in range(GRID[0])]
OPTIONS = {'wait': None,
           **{'hold ' + ' and '.join(keys): keys for keys in KEYS},
           **{f'click {x:.0%} {y:.0%}': (x, y) for x, y in CELLS}}
QUESTION = {'type': 'choice', 'criteria': dict.fromkeys(OPTIONS), 'instructions': (
    'You are playing the video game in the image. Choose the input that best makes progress in the game. '
    'hold X holds key X until your next choice, and choosing it again presses it again. '
    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')}
NAMES = list(OPTIONS)          # fixed order: the model's 255 outputs are positional

REPLY_SECONDS = 0.2       # one action-grid slot; see module doc, point 1
FROZEN_TURNS = 10
STALL_TURNS = 5
THUMB = (32, 20)
MAX_BLOBS = 16

TURN_WORDS = ("turn-based", "turn based", "grid", "tile", "one step", "each press", "per press",
              "press to move", "dungeon", "roguelike", "sokoban", "puzzle", "2048", "card game",
              "board game", "hex", "chess", "checkers")
FIRE_WORDS = ("aim", "fire", "shoot", "gun", "bullet", "asteroid", "turret", "cannon")


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.game_id: str | None = None
        self.last_hash: bytes | None = None
        self.prev_thumb: bytes | None = None
        self.frozen = 0
        self.recover = 0
        self.waits = 0
        self.last_choice: str | None = None
        self.last_action: str = "none"
        self.thought_s = 0.0

        # profile from the brief
        self.turn_based = self.mouse_fire = self.fast = False
        self.names: list[str] = list(DIRECTIONS)

        # model
        self.model = None
        self.model_path: str | None = None
        self.model_error: str | None = None
        self._load_model()

        # fallback policy
        self.dir_idx = 0
        self.dir_score = [0.0] * 4
        self.dir_tries = [0] * 4
        self.stall = 0
        self.aim = (0.5, 0.5)
        self.rng = random.Random(0x7D3E)

    # ------------------------------------------------------------------ setup
    def _reset(self) -> None:
        self.turn = self.restarts = 0
        self.last_hash = None
        self.prev_thumb = None
        self.frozen = self.recover = self.waits = 0
        self.last_choice = None
        self.dir_idx = 0
        self.dir_score = [0.0] * 4
        self.dir_tries = [0] * 4
        self.stall = 0
        self.aim = (0.5, 0.5)

    def _profile(self, info: dict) -> None:
        text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
        self.turn_based = any(w in text for w in TURN_WORDS)
        self.mouse_fire = any(w in text for w in FIRE_WORDS)
        self.fast = any(w in text for w in ("accelerate", "thrust", "speed up", "hold up"))
        self.names = list(DIRECTIONS)
        if self.fast and "ArrowUp" in self.names:
            self.names.remove("ArrowUp")

    def _load_model(self) -> None:
        """Find the competition's readout weights and import its loader.

        The starter reads `readout.safetensors` from `/kaggle/input` and puts the
        sibling `code/` directory on sys.path. We do the same, but tolerate a
        missing dataset, several matches and a loader that needs a moment.
        """
        try:
            root = Path("/kaggle/input")
            if not root.is_dir():
                self.model_error = "no /kaggle/input (local run; fallback policy)"
                return
            hits = sorted(root.rglob("readout.safetensors"))
            if not hits:
                self.model_error = "no readout.safetensors under /kaggle/input"
                return
            # Prefer a path that names the decision model, then the shallowest.
            hits.sort(key=lambda p: (0 if "drex" in str(p).lower() else 1, len(p.parts)))
            weights = hits[0].parent
            for code in (weights / "code", weights.parent / "code"):
                if code.is_dir():
                    sys.path.insert(0, str(code))
                    break
            for src in root.rglob("drex_max/model.py"):
                sys.path.insert(0, str(src.parent.parent))
                break
            self._prefetch(weights)
            from drex_max.model import DecisionModel

            self.model = DecisionModel(weights)
            self.model_path = str(weights)
            print(f"[v7] decision model loaded from {weights}", flush=True)
        except Exception as exc:                       # a missing model is a fallback, not a crash
            self.model = None
            self.model_error = f"{type(exc).__name__}: {exc}"
            print(f"[v7] model unavailable, using fallback: {self.model_error}", flush=True)

    @staticmethod
    def _prefetch(weights: Path) -> None:
        """Warm the page cache in parallel; the input mount is slow per stream."""
        try:
            from concurrent.futures import ThreadPoolExecutor
            piece = 64 << 20
            files = [p for p in weights.glob("*.safetensors") if p.is_file()]
            if not files:
                return
            chunks = [(path, off) for path in files
                      for off in range(0, path.stat().st_size, piece)]

            def read(chunk) -> None:
                path, off = chunk
                with open(path, "rb") as fh:
                    fh.seek(off)
                    fh.read(piece)

            with ThreadPoolExecutor(max_workers=16) as pool:
                list(pool.map(read, chunks))
        except Exception:
            pass

    # ------------------------------------------------------------------ helpers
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

    @staticmethod
    def _thumb(jpeg: bytes) -> bytes:
        try:
            from PIL import Image
            return Image.open(BytesIO(jpeg)).convert("L").resize(THUMB).tobytes()
        except Exception:
            return jpeg[:THUMB[0] * THUMB[1]].ljust(THUMB[0] * THUMB[1], b"\0")

    @staticmethod
    def _frame(jpeg: bytes):
        try:
            from PIL import Image
            return Image.open(BytesIO(jpeg)).convert("RGB")
        except Exception:
            return None

    @staticmethod
    def _diff(a: bytes | None, b: bytes) -> float:
        if not a or len(a) != len(b):
            return 255.0
        return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))

    @staticmethod
    def _tap(keys: list[str]) -> Action:
        if len(keys) == 1:
            return Action("press_key", {"key": keys[0]})
        steps = [{"keys": [k], "duration_ms": 40} for k in keys]
        steps.append({"keys": [], "duration_ms": 0})
        return Action("sequence", {"steps": steps})

    def _hold(self, keys: list[str], max_x: int, max_y: int, fire: bool) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}
        if fire:
            step["x"] = min(max(int(self.aim[0] * (max_x - 1)), 0), max_x)
            step["y"] = min(max(int(self.aim[1] * (max_y - 1)), 0), max_y)
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    def _brightest(self, jpeg: bytes) -> tuple[float, float]:
        """Coarse centroid of the brightest non-uniform area, normalised 0..1."""
        try:
            from PIL import Image
            im = Image.open(BytesIO(jpeg)).convert("L").resize((40, 25))
            px = list(im.getdata())
            mean = sum(px) / len(px)
            xs = ys = n = 0
            for i, v in enumerate(px):
                if v > mean + 24:
                    xs += i % 40
                    ys += i // 40
                    n += 1
            if n:
                return xs / n / 39.0, ys / n / 24.0
        except Exception:
            pass
        return 0.5, 0.5

    # ------------------------------------------------------------------ choice
    def _decide(self, probs, max_x: int, max_y: int, moving: bool) -> Action:
        """Turn a 255-way score vector into one legal action with the edits."""
        order = sorted(range(len(NAMES)), key=lambda i: probs[i], reverse=True)
        choice = order[0]

        # no-idle bias: two waits on a moving screen is a stall, not a policy
        if OPTIONS[NAMES[choice]] is None and moving and self.waits >= 1:
            choice = next((i for i in order if OPTIONS[NAMES[i]] is not None), choice)

        # repeat guard: the same hold on a frozen screen is the definition of stuck
        name = NAMES[choice]
        if name == self.last_choice and self.frozen >= 3:
            choice = next((i for i in order if NAMES[i] != name), choice)
            name = NAMES[choice]

        target = OPTIONS[name]
        self.last_choice = name
        self.last_action = name
        self.waits = self.waits + 1 if target is None else 0

        if target is None:
            return Action("wait", {"duration_ms": 1, "release_inputs": True})

        if isinstance(target[0], str):                       # a key hold
            if self.turn_based:
                return self._tap(list(target))
            return self._hold(list(target), max_x, max_y, fire=self.mouse_fire)

        x, y = target                                      # a click cell
        self.aim = (x, y)
        px = min(max(int(round(x * (max_x - 1))), 0), max_x)
        py = min(max(int(round(y * (max_y - 1))), 0), max_y)
        if self.mouse_fire:
            # a click in a shooter is an aim point: hold the trigger there
            return Action("sequence", {"steps": [{
                "keys": [], "duration_ms": 0, "x": px, "y": py, "buttons": ["left"]}]})
        return Action("click", {"x": px, "y": py})

    # ------------------------------------------------------------------ fallback
    def _fallback(self, obs: Observation, max_x: int, max_y: int, moving: bool) -> Action:
        """A legal v5-style policy for local runs and a missing model."""
        cx0, cy0 = max_x // 2, max_y // 2
        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            if self.recover % 3 == 0:
                x, y = self._brightest(obs.image)
                return Action("click", {"x": min(max(int(x * max_x), 0), max_x),
                                        "y": min(max(int(y * max_y), 0), max_y)})
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx0, cy0)

        if self.mouse_fire:
            self.aim = self._brightest(obs.image)
            keys = ["ArrowUp"] if self.fast else []
            return self._hold(keys, max_x, max_y, fire=True)

        # A fallback has no model to notice a wall, so it sweeps on a clock too.
        if self.turn % 8 == 0:
            self.dir_idx = (self.dir_idx + 1) % 4

        if self.turn_based and not self.fast:
            name = DIRECTIONS[self.dir_idx]
            if not moving:
                self.stall += 1
                if self.stall >= 2:
                    self.stall = 0
                    self.dir_idx = (self.dir_idx + 1) % 4
                    name = DIRECTIONS[self.dir_idx]
            return self._tap([name])

        name = DIRECTIONS[self.dir_idx]
        if not moving:
            self.stall += 1
            if self.stall >= STALL_TURNS:
                self.stall = 0
                self.dir_idx = (self.dir_idx + 1) % 4
                name = DIRECTIONS[self.dir_idx]
        else:
            self.stall = 0
        keys = ["ArrowUp", name] if self.fast and name != "ArrowUp" else [name]
        return self._hold(keys, max_x, max_y, fire=False)

    # ------------------------------------------------------------------ step
    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        start = time.time()
        try:
            result = self._step(obs, tools)
        except Exception as exc:                           # never raise through the harness
            print(f"[v7] step error, safe action: {type(exc).__name__}: {exc}", flush=True)
            result = Action("wait", {"duration_ms": 1, "release_inputs": True})
        self.thought_s = time.time() - start
        if self.model is not None:
            time.sleep(max(0.0, REPLY_SECONDS - self.thought_s))
        return result

    def _step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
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
            self.frozen = 0
            self.prev_thumb = None

        self.last_elapsed = obs.elapsed_s
        self.turn += 1
        max_x, max_y = self._bounds(tools)
        cx0, cy0 = max_x // 2, max_y // 2

        thumb = self._thumb(obs.image)
        moved = self._diff(self.prev_thumb, thumb)
        moving = moved > 2.0
        self.frozen = 0 if moving else self.frozen + 1
        self.prev_thumb = thumb
        digest = hashlib.blake2b(obs.image, digest_size=8).digest()
        if digest != self.last_hash:
            self.frozen = 0
        self.last_hash = digest

        # start step: title cards are cheap; do not let the model guess at one
        if self.turn <= len(OPENING):
            return self._opener(OPENING[self.turn - 1], cx0, cy0)

        # static-screen recovery: paused, dead, or waiting for one specific input
        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            if self.recover % 3 == 0:
                x, y = self._brightest(obs.image)
                return Action("click", {"x": min(max(int(x * max_x), 0), max_x),
                                        "y": min(max(int(y * max_y), 0), max_y)})
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx0, cy0)
        self.recover = 0

        if self.model is not None:
            try:
                frame = self._frame(obs.image)
                if frame is not None:
                    frame.thumbnail((768, 768))
                state = (f"Brief: {info.get('description', '')}\nControls: {info.get('controls', '')}\n"
                         f"Previous action: {self.last_action}")
                probs = self.model.predict([{'state': state, 'question': QUESTION,
                                             'images': [frame] if frame is not None else []}])[0]
                return self._decide(probs, max_x, max_y, moving)
            except Exception as exc:
                self.model = None
                self.model_error = f"predict failed: {type(exc).__name__}: {exc}"
                print(f"[v7] model switched off: {self.model_error}", flush=True)

        return self._fallback(obs, max_x, max_y, moving)
