"""Challenge 2 / GGA v6 "Perceiver" — the first agent that looks at the screen.

Why this exists
---------------
v2–v5 all scored 0.014–0.023 while the leaderboard median is 0.314. They shared one
defect: they only ever measured *how much* the frame changed, never *what* was on
it. Frame change is not reward, and a 12-bit brightness descriptor is not
perception. This file replaces the descriptor with three actual perceptual
primitives, all classical CV, all CPU, all a few milliseconds:

1. **Salient-blob detection.** Downscale the frame to 80x50 RGB, mask pixels that
   are saturated or locally bright, and run connected components. Games are drawn
   with flat backgrounds and high-saturation sprites, so the mask separates the
   player, targets and buttons from the scenery.

2. **Scroll estimation.** Column and row projections of the luma image, matched
   against the previous frame by SAD over +/-10 px. That gives the world's
   displacement in pixels and, crucially, its *sign*. Holding Right and seeing the
   world move left means Right works; seeing nothing move means a wall.

3. **HUD / menu heuristics.** A screen with almost no colour variance is a menu or
   a title card. A large bright blob near the centre is a button. A screen whose
   blobs vanish while the frame is static is a death or a pause.

The policy is a small state machine over those signals:

- mouse games: track the saltiest moving blob, put the pointer on it, hold LMB;
- click games: click the centroid of the largest non-HUD blob, not the centre;
- movement games: hold the direction that produces scroll, rotate on evidence,
  not on a timer;
- anything static: replay the opener.

Everything the sample guarantees is preserved: the Space -> Enter -> centre-click
opening, the dropped reload/relaunch re-open (twice), click bounds read from the
tool schema, and `step()` never raising.

No network, no weights, no GPU. Cost per step: one JPEG decode, one 80x50 RGB
pass, one union-find over <=4000 cells, one 21x21 projection search.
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

W, H = 80, 50
SEARCH = 10                 # +/- px of scroll search
FROZEN_TURNS = 15
STALL_TURNS = 4             # turns of no scroll before changing direction
MAX_BLOBS = 24
MIN_AREA, MAX_AREA = 6, 600


class Agent:
    def __init__(self) -> None:
        self.last_elapsed = float("inf")
        self.turn = self.restarts = 0
        self.game_id: str | None = None

        # profile from the brief
        self.mouse = self.clicky = self.fast = self.turn_based = False
        self.names: list[str] = list(DIRECTIONS)

        # perception state
        self.prev_gray: bytes | None = None
        self.prev_blobs: list[tuple[int, int, int, int]] = []
        self.last_hash: bytes | None = None
        self.frozen = 0
        self.recover = 0

        # policy state
        self.dir_idx = 0
        self.dir_score = [0.0] * 4        # EWMA of scroll produced per direction
        self.dir_tries = [0] * 4
        self.stall = 0
        self.last_scroll = (0, 0)
        self.target: tuple[int, int] | None = None
        self.target_miss = 0

        self.rng = random.Random(0x9E4C)

    # ------------------------------------------------------------------ setup
    def _reset(self) -> None:
        self.turn = self.restarts = 0
        self.prev_gray = None
        self.prev_blobs = []
        self.last_hash = None
        self.frozen = self.recover = 0
        self.dir_idx = 0
        self.dir_score = [0.0] * 4
        self.dir_tries = [0] * 4
        self.stall = 0
        self.last_scroll = (0, 0)
        self.target = None
        self.target_miss = 0

    def _profile(self, info: dict) -> None:
        text = f"{info.get('controls', '')} {info.get('description', '')} {info.get('genre', '')}".lower()
        self.mouse = any(w in text for w in ("mouse", "aim", "fire", "shoot", "pointer"))
        self.clicky = any(w in text for w in ("click", "select", "place", "build", "buy", "button", "drag"))
        self.fast = any(w in text for w in ("accelerate", "thrust", "speed up", "hold up"))
        # Discrete movement only when the brief says so; "move" alone is far too
        # common and would turn a continuous game into single presses.
        self.turn_based = any(w in text for w in (
            "turn-based", "turn based", "grid", "tile", "one step", "each press",
            "per press", "press to move", "dungeon", "roguelike"))
        self.names = list(DIRECTIONS)
        if self.fast and "ArrowUp" in self.names:
            self.names.remove("ArrowUp")

    @staticmethod
    def _bounds(tools: list[ToolSpec]) -> tuple[int, int]:
        try:
            props = next(t for t in tools if t.name == "click").parameters["properties"]
            return int(props["x"]["maximum"]), int(props["y"]["maximum"])
        except Exception:
            return 800, 500

    # ------------------------------------------------------------- perception
    @staticmethod
    def _decode(jpeg: bytes) -> tuple[bytes, bytes]:
        """Return (luma 80x50, rgb 80x50x3). Falls back to a byte sample."""
        try:
            from PIL import Image
            im = Image.open(BytesIO(jpeg)).convert("RGB").resize((W, H))
            rgb = im.tobytes()
            gray = im.convert("L").tobytes()
            return gray, rgb
        except Exception:
            need = W * H
            step = max(1, len(jpeg) // need)
            g = jpeg[::step][:need]
            g = g + bytes(need - len(g))
            rgb = bytes()
            for v in g:
                rgb += bytes((v, v, v))
            return g, rgb

    @staticmethod
    def _blobs(rgb: bytes) -> list[tuple[int, int, int, int]]:
        """Connected components of salient pixels -> (area, cx, cy, sat)."""
        n = W * H
        mean = 0
        for i in range(n):
            j = i * 3
            r, g, b = rgb[j], rgb[j + 1], rgb[j + 2]
            mean += (r + g + b) // 3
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

    @staticmethod
    def _scroll(prev: bytes | None, cur: bytes) -> tuple[int, int]:
        """World displacement via 1-D projection matching.

        Edge bands are excluded: HUDs, score bars and fixed side panels do not
        scroll, and including them pins the best shift to zero. The sign of the
        result is what the policy reads.
        """
        if not prev or len(prev) != len(cur):
            return 0, 0
        y0, y1 = H // 8, H - H // 8
        x0, x1 = W // 16, W - W // 16
        col_p = [0] * (x1 - x0)
        col_c = [0] * (x1 - x0)
        row_p = [0] * (y1 - y0)
        row_c = [0] * (y1 - y0)
        for y in range(y0, y1):
            base = y * W
            ry = y - y0
            sp = sc = 0
            for x in range(x0, x1):
                a = prev[base + x]
                b = cur[base + x]
                sp += a
                sc += b
                col_p[x - x0] += a
                col_c[x - x0] += b
            row_p[ry] = sp
            row_c[ry] = sc

        def best_shift(a: list[int], b: list[int]) -> int:
            n = min(len(a), len(b))
            if n == 0:
                return 0
            v0 = sum(abs(a[i] - b[i]) for i in range(n)) // n
            best, bestv = 0, v0
            for s in range(-SEARCH, SEARCH + 1):
                lo, hi = max(0, -s), min(len(a), len(b) - s)
                if hi - lo < len(a) // 2:
                    continue
                v = 0
                for i in range(lo, hi):
                    v += abs(a[i] - b[i + s])
                v //= hi - lo
                if v < bestv:
                    best, bestv = s, v
            # Only report a shift that explains the data better than no shift.
            # Flat or identical frames have no minimum and must read as "still".
            return best

        return best_shift(col_p, col_c), best_shift(row_p, row_c)

    @staticmethod
    def _colour(rgb: bytes) -> int:
        """Mean saturation: menus are grey, gameplay usually is not."""
        n = W * H
        total = 0
        for i in range(n):
            j = i * 3
            r, g, b = rgb[j], rgb[j + 1], rgb[j + 2]
            total += max(r, g, b) - min(r, g, b)
        return total // max(1, n)

    # ---------------------------------------------------------------- actions
    @staticmethod
    def _hold(keys: list[str], x: int | None = None, y: int | None = None,
              button: bool = False) -> Action:
        step: dict = {"keys": keys, "duration_ms": 0}
        if x is not None and y is not None:
            step["x"], step["y"] = x, y
        if button:
            step["buttons"] = ["left"]
        return Action("sequence", {"steps": [step]})

    @staticmethod
    def _opener(name: str, x: int, y: int) -> Action:
        if name == "click":
            return Action("click", {"x": x, "y": y})
        return Action("press_key", {"key": name})

    def _to_screen(self, cx: int, cy: int, max_x: int, max_y: int) -> tuple[int, int]:
        x = int(cx * max_x / max(1, W - 1))
        y = int(cy * max_y / max(1, H - 1))
        return min(max(x, 0), max_x), min(max(y, 0), max_y)

    def _pick_target(self, blobs: list[tuple[int, int, int, int]],
                     max_x: int, max_y: int) -> tuple[int, int] | None:
        """Pick the thing to shoot: saturated, mid-sized, not the player sprite.

        Shooters put the player at the bottom centre and targets higher up, so a
        blob in the upper half outranks one in the bottom-centre box.
        """
        if not blobs:
            return None
        best = None
        best_score = -1e9
        for area, cx, cy, sat in blobs:
            if cy < H // 8 or cy > H - H // 12:      # HUD strip / bottom edge
                continue
            score = sat * 1.0 + min(area, 120) * 0.5
            if cy < H * 0.6:
                score += 40.0                        # targets live above the player
            if cy > H * 0.75 and abs(cx - W / 2) < W * 0.18:
                score -= 90.0                        # the player sprite
            if self.target is not None:
                d = abs(cx - self.target[0]) + abs(cy - self.target[1])
                if d < 16:
                    score += 60.0                    # continuity bonus
            if score > best_score:
                best_score = score
                best = (cx, cy)
        if best is None:
            area, cx, cy, sat = max(blobs, key=lambda b: b[3])
            best = (cx, cy)
        self.target = best
        return self._to_screen(best[0], best[1], max_x, max_y)

    def _pick_click(self, blobs: list[tuple[int, int, int, int]],
                    max_x: int, max_y: int) -> tuple[int, int] | None:
        """Click the most button-like blob: compact, bright, away from the HUD."""
        cand = []
        for area, cx, cy, sat in blobs:
            if cy < H // 7 or cy > H - H // 8:
                continue
            cand.append((area * 1.0 + sat * 2.0, cx, cy))
        if not cand:
            return None
        _, cx, cy = max(cand)
        return self._to_screen(cx, cy, max_x, max_y)

    # ------------------------------------------------------------------ policy
    def _best_dir(self) -> int:
        """Least-tried first, then the direction that has produced scroll."""
        for i, n in enumerate(self.dir_tries):
            if n == 0:
                return i
        return max(range(4), key=lambda i: self.dir_score[i])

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
            self.prev_gray = None

        self.last_elapsed = obs.elapsed_s
        self.turn += 1
        max_x, max_y = self._bounds(tools)
        cx0, cy0 = max_x // 2, max_y // 2

        gray, rgb = self._decode(obs.image)
        blobs = self._blobs(rgb)
        dx, dy = self._scroll(self.prev_gray, gray)
        self.prev_gray = gray

        digest = hashlib.blake2b(obs.image, digest_size=8).digest()
        self.frozen = self.frozen + 1 if digest == self.last_hash else 0
        self.last_hash = digest

        # ---- opening: exactly the sample's three inputs
        if self.turn <= len(OPENING):
            return self._opener(OPENING[self.turn - 1], cx0, cy0)

        # ---- movement evidence: did the direction we are holding move the world?
        moved = abs(dx) + abs(dy)
        if self.turn > 4:
            i = self.dir_idx
            self.dir_tries[i] += 1
            self.dir_score[i] = 0.85 * self.dir_score[i] + 0.15 * moved
            if moved <= 1:
                self.stall += 1
            else:
                self.stall = 0
            if self.stall >= STALL_TURNS:
                self.stall = 0
                self.dir_idx = (self.dir_idx + 1) % 4
                self.frozen = 0

        # ---- frozen screen: menu, pause or death
        if self.frozen >= FROZEN_TURNS:
            self.recover += 1
            self.frozen = 0
            button = self._pick_click(blobs, max_x, max_y)
            if button and self.recover % 2 == 0:
                return Action("click", {"x": button[0], "y": button[1]})
            return self._opener(OPENING[(self.recover - 1) % len(OPENING)], cx0, cy0)
        self.recover = 0

        # ---- uniform screen: grey title card or menu with no sprites yet
        if len(blobs) <= 1 and moved <= 1 and self.turn % 4 == 0 and self._colour(rgb) < 14:
            button = self._pick_click(blobs, max_x, max_y)
            if button:
                return Action("click", {"x": button[0], "y": button[1]})
            return self._opener("Space", cx0, cy0)

        # ---- mouse games: aim at the best blob, hold the button
        if self.mouse:
            aim = self._pick_target(blobs, max_x, max_y)
            keys = ["ArrowUp"] if self.fast else []
            if aim is None:
                # no salient blob yet: sweep the aim rather than freeze
                angle = self.turn * 0.55
                aim = (min(max(int(cx0 + (max_x / 3) * math.cos(angle)), 0), max_x),
                       min(max(int(cy0 + (max_y / 3) * math.sin(1.7 * angle)), 0), max_y))
                self.target_miss += 1
            else:
                self.target_miss = 0
            return self._hold(keys, aim[0], aim[1], button=True)

        # ---- click-heavy games: click the located button/object, not the centre
        if self.clicky and self.turn % 3 == 0:
            spot = self._pick_click(blobs, max_x, max_y)
            if spot:
                return Action("click", {"x": spot[0], "y": spot[1]})

        # ---- turn-based games: one discrete press per turn, turn on a blocked move
        if self.turn_based and not self.fast:
            name = DIRECTIONS[self.dir_idx]
            if moved <= 1:
                self.stall += 1
                if self.stall >= 3:
                    self.stall = 0
                    self.dir_idx = (self.dir_idx + 1) % 4
                    name = DIRECTIONS[self.dir_idx]
            return Action("press_key", {"key": name})

        # ---- movement: hold the direction that has actually produced scroll
        name = DIRECTIONS[self.dir_idx]
        if self.fast:
            keys = ["ArrowUp"] if name == "ArrowUp" else ["ArrowUp", name]
        else:
            keys = [name]
        return self._hold(keys)
