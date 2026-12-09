"""Challenge 2 / GGA v1 generalist agent.

Derived from the competition's official sample (`agents/sample_baseline/agent.py`,
shipped as `submission/agent.py`). The contract is unchanged:

    class Agent:
        def step(self, obs: Observation, tools: list[ToolSpec]) -> Action: ...

What changed, one change at a time (see ../PLAN.md):

1. Control-aware profile. The sample holds ArrowRight for the whole episode.
   v1 reads obs.info["controls"] / ["description"] once per game and decides
   whether the game is mouse-first (aim / fire / click) or keyboard-first.

2. Moving baseline instead of one key. The held direction rotates through
   Right -> Down -> Left -> Up every ~2.4 s, so the agent explores instead of
   pinning itself to one edge. Games that mention accelerate / thrust also keep
   ArrowUp held while steering.

3. Mouse games keep the left button held and sweep the pointer, which is the
   sample brief for the Action game (fly, aim, fire continuously).

4. Menu recovery. A matching blake2b frame hash over several consecutive turns
   means the screen froze (title card, pause, game over). v1 then replays the
   sample opener (Space -> Enter -> centre click) instead of holding a key at a
   dead screen. This is deliberately conservative: turn-based games change a
   pixel on every accepted key press, so they do not trip it.

5. Kept from the sample: dropped reload/relaunch re-opens the game (twice at
   most), the centre click is read from the click tool's schema, and every
   path returns a valid Action. No exception can escape step().

CPU only, no network, no model. One decision is a couple of microseconds plus
one image hash, far inside the 200 ms grid point and the 90 s deadline.
"""
from __future__ import annotations

import hashlib
import math

from gga.protocol import Action, Observation, ToolSpec

OPENING = ("Space", "Enter", "click")      # what most start screens accept
RESTARTS = ("reload", "relaunch")          # dropped codes: the game restarted
DIRECTIONS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")

HOLD_TURNS = 12          # ~2.4 s at a 200 ms grid: one direction per phase
FROZEN_TURNS = 15        # ~3 s of identical frames before we assume a menu
CONFIRM_EVERY = 40       # ~8 s: a cheap Space in case a modal wants one
MOUSE_WORDS = ("mouse", "aim", "fire", "shoot", "pointer", "click")
FAST_WORDS = ("accelerate", "thrust", "speed up", "hold up")


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.game_id: str | None = None
        self.controls = ""
        self.mouse = False
        self.fast = False
        self.recover = 0

    # -- helpers ---------------------------------------------------------
    def _reset(self) -> None:
        self.turn = 0
        self.restarts = 0
        self.last_hash = None
        self.frozen = 0
        self.recover = 0

    @staticmethod
    def _bounds(tools: list[ToolSpec]) -> tuple[int, int]:
        """The click tool's viewport bounds, with a safe fallback."""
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

    def _hold(self, keys: list[str], x: int | None = None, y: int | None = None,
              button: bool = False) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}   # 0 ms = keep held
        if x is not None and y is not None:
            step["x"], step["y"] = x, y
        if button:
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    # -- the contract ----------------------------------------------------
    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        info = obs.info or {}
        gid = info.get("game_id")

        # A new game, or a clock equal to the last game's when nothing was
        # played yet (the sample's rule). A different published game id also
        # starts a fresh policy, even if the clock happens to line up.
        new_game = obs.elapsed_s < self.last_elapsed or (
            obs.elapsed_s == self.last_elapsed and not obs.last_action)
        if new_game or (gid is not None and gid != self.game_id):
            self._reset()
            self.game_id = gid
            text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
            self.controls = text
            self.mouse = any(w in text for w in MOUSE_WORDS)
            self.fast = any(w in text for w in FAST_WORDS)
        elif self.restarts < 2 and any(
                d.get("code") in RESTARTS for d in (obs.last_action or {}).get("dropped", [])):
            # the game was reloaded or relaunched: open again, twice at most
            self.turn, self.restarts = 0, self.restarts + 1
            self.recover = 0

        self.last_elapsed = obs.elapsed_s
        self.turn += 1

        max_x, max_y = self._bounds(tools)
        cx, cy = max_x // 2, max_y // 2

        # -- freeze detector --------------------------------------------
        digest = hashlib.blake2b(obs.image, digest_size=8).digest()
        if digest == self.last_hash:
            self.frozen += 1
        else:
            self.frozen = 0
            self.last_hash = digest

        # -- opening -----------------------------------------------------
        if self.turn <= len(OPENING):
            return self._opener(OPENING[self.turn - 1], cx, cy)

        # -- recovery from a dead screen ---------------------------------
        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            # Space -> Enter -> centre click, then resume the normal policy
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx, cy)
        self.recover = 0

        # -- normal policy -----------------------------------------------
        phase = (self.turn // HOLD_TURNS) % len(DIRECTIONS)
        keys = [DIRECTIONS[phase]]
        if self.fast:
            keys.append("ArrowUp")

        if self.mouse:
            # hold fire and sweep the aim in a slow Lissajous around centre
            angle = self.turn * 0.55
            x = int(cx + (max_x / 3) * math.cos(angle))
            y = int(cy + (max_y / 3) * math.sin(2 * angle))
            x = min(max(x, 0), max_x)
            y = min(max(y, 0), max_y)
            return self._hold(keys, x, y, button=True)

        if self.turn % CONFIRM_EVERY == 0:
            return Action("press_key", {"key": "Space"})

        return self._hold(keys)
