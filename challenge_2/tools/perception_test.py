"""Perception checks for the vision agents, without a game or the gateway.

The smoke test proves an agent obeys the tool contract. This script proves the
perceptual primitives actually work: that a known sprite is found at a known
place, that a known world shift is recovered with the right sign, and that a
decision fits comfortably inside the 200 ms action grid.

Usage:
    python challenge_2/tools/perception_test.py challenge_2/agents/v6_perceiver/agent.py
"""
from __future__ import annotations

import io
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import smoke_test as st  # noqa: E402  (reuses the gga.protocol stub)

W, H = 160, 100          # source resolution; the agent downsamples to 80x50
BLOB = 12                # sprite size in source pixels


def scene(dx: int = 0, dy: int = 0) -> bytes:
    """Dark arena, a light HUD strip, one saturated sprite at (20+dx, 40+dy)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), (10, 12, 28))
    d = ImageDraw.Draw(im)
    # HUD strip: low saturation, high value
    for i in range(6):
        d.rectangle([8 + i * 24, 4, 20 + i * 24, 8], fill=(190, 190, 190))
    # sprite: saturated and bright
    x, y = 20 + dx, 40 + dy
    d.rectangle([x, y, x + BLOB, y + BLOB], fill=(225, 35, 45))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def main(path: Path) -> None:
    st.make_stub()
    agent = st.load(path)

    if not hasattr(agent, "_blobs"):
        print(f"SKIP {path.name}: no perception primitives (not a vision agent)")
        return

    # ---- 1. blob localisation -------------------------------------------
    gray, rgb = agent._decode(scene())
    blobs = agent._blobs(rgb)
    assert blobs, "no blobs found in a frame with an obvious sprite"
    area, cx, cy, sat = max(blobs, key=lambda b: b[3])
    true_x, true_y = (20 + BLOB / 2) / 2, (40 + BLOB / 2) / 2   # 80x50 space
    assert abs(cx - true_x) <= 3 and abs(cy - true_y) <= 3, \
        f"blob at ({cx},{cy}), expected ~({true_x:.0f},{true_y:.0f})"
    assert sat > 60, f"sprite saturation {sat} too low"

    # ---- 2. scroll direction and magnitude (vision agents with a _scroll) ---
    if hasattr(agent, "_scroll"):
        g0, _ = agent._decode(scene())
        g1, _ = agent._decode(scene(dx=10))      # world moves +10 src px = +5 dst
        dx, dy = agent._scroll(g0, g1)
        assert dx == 5, f"column scroll {dx}, expected +5"
        assert dy == 0, f"row scroll {dy}, expected 0"
        dx2, dy2 = agent._scroll(g0, agent._decode(scene(dy=10))[0])
        assert dy2 == 5 and dx2 == 0, f"row scroll {dx2},{dy2}, expected 0,+5"

    # ---- 3. latency on a realistic step ---------------------------------
    specs = st.toolspecs()
    info = {"width": W * 10, "height": H * 10, "game_id": "synthetic",
            "controls": "arrows move", "description": "arena", "fps": 20, "grid_frames": 4}
    frames = [scene(dx=i % 6 * 2) for i in range(24)]
    t0 = time.perf_counter()
    for i in range(120):
        obs = st.obs(frames[i % len(frames)], i * 0.2, info,
                     last={"dropped": []} if i else None)
        st.check(agent.step(obs, specs), "perception")
    per = (time.perf_counter() - t0) / 120 * 1000

    assert per < 40, f"{per:.1f} ms per step is too slow for a 200 ms grid"
    checks = ["blob localised"]
    if hasattr(agent, "_scroll"):
        checks.append("scroll sign correct")
    print(f"OK  {path.name}: {', '.join(checks)}, {per:.1f} ms/step")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
