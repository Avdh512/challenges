"""Measure decision latency per agent on synthetic frames.

The harness gives ~130 ms of transport budget and a 200 ms grid; a policy that
cannot answer in that window hands the game free turns. This script times one
`step()` per agent on realistic JPEG frames so the cost is a measured number
rather than a guess.

Usage:
    python challenge_2/tools/bench_latency.py
"""
from __future__ import annotations

import io
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import smoke_test as st  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ["sample_baseline", "v1_generalist", "v2_greedy",
          "v3_nitrogen", "v4_vlm_rl", "v5_gamer", "v6_perceiver", "v7_drex"]
STEPS = 60


def frames(n: int = 24) -> list[bytes]:
    from PIL import Image, ImageDraw
    out = []
    for i in range(n):
        im = Image.new("RGB", (160, 100), (12, 14, 30))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 160, 6], fill=(185, 185, 185))
        for k in range(3):                       # a few moving sprites
            x = (17 + k * 41 + i * 3) % 148
            y = 25 + (k * 19 + i * 2) % 55
            d.rectangle([x, y, x + 9, y + 9], fill=(230 - k * 60, 40 + k * 70, 60))
        d.rectangle([74, 88, 86, 98], fill=(90, 200, 255))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=90)
        out.append(buf.getvalue())
    return out


def main() -> None:
    st.make_stub()
    specs = st.toolspecs()
    imgs = frames()
    info = {"width": 1600, "height": 1000, "game_id": "bench",
            "controls": "arrow keys move, mouse to aim, click to select",
            "description": "arena", "fps": 20, "grid_frames": 4}

    result = {}
    for name in AGENTS:
        path = ROOT / "agents" / name / "agent.py"
        if not path.exists():
            continue
        agent = st.load(path)
        times = []
        for i in range(STEPS):
            obs = st.obs(imgs[i % len(imgs)], i * 0.2, info,
                         last={"dropped": []} if i else None)
            t0 = time.perf_counter()
            agent.step(obs, specs)
            times.append((time.perf_counter() - t0) * 1000)
        result[name] = {
            "mean_ms": round(statistics.mean(times), 2),
            "p95_ms": round(sorted(times)[int(len(times) * 0.95) - 1], 2),
        }
        print(f"{name:16s} mean {result[name]['mean_ms']:6.2f} ms   "
              f"p95 {result[name]['p95_ms']:6.2f} ms")

    out = ROOT / "paper" / "latency.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
