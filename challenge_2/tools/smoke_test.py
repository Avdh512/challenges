"""Drive an agent through synthetic observations, without Chromium or the gateway.

The real harness is `gga` inside the competition dataset. This script injects a
faithful stub of `gga.protocol` (Action / Observation / ToolSpec) and exercises
the policies that matter for correctness:

  * opening sequence (Space -> Enter -> centre click),
  * keyboard policy rotates held direction,
  * mouse policy holds the left button and moves the pointer,
  * frozen frames trigger the opener again,
  * a dropped reload restarts the opener,
  * a new game (clock reset) restarts state,
  * every reply is a known tool with JSON-serializable params.

Usage:
    python challenge_2/tools/smoke_test.py challenge_2/agents/v1_generalist/agent.py
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
import sys
import types
from pathlib import Path

TOOLS = ("click", "move", "drag", "scroll", "press_key", "hold_keys",
         "key_down", "key_up", "wait", "sequence", "skip")


def make_stub():
    pkg = types.ModuleType("gga")
    proto = types.ModuleType("gga.protocol")

    @dataclasses.dataclass
    class Action:
        tool: str
        params: dict
        meta: dict | None = None

    @dataclasses.dataclass
    class Observation:
        image: bytes
        elapsed_s: float
        info: dict
        last_action: dict = dataclasses.field(default_factory=dict)
        frame: int = 0
        frames: tuple = ()
        history: tuple = ()
        held: dict = dataclasses.field(default_factory=dict)
        program: list = dataclasses.field(default_factory=list)
        program_left_s: float = 0.0

    @dataclasses.dataclass
    class ToolSpec:
        name: str
        description: str
        parameters: dict

    proto.Action, proto.Observation, proto.ToolSpec = Action, Observation, ToolSpec
    pkg.protocol = proto
    sys.modules["gga"] = pkg
    sys.modules["gga.protocol"] = proto
    return Action, Observation, ToolSpec


def toolspecs():
    ToolSpec = __import__("gga.protocol", fromlist=["ToolSpec"]).ToolSpec
    return [
        ToolSpec("click", "click", {"type": "object",
                                    "properties": {"x": {"maximum": 1600}, "y": {"maximum": 1000}}}),
        ToolSpec("sequence", "sequence", {"type": "object"}),
        ToolSpec("press_key", "press", {"type": "object"}),
    ]


def load(path: Path):
    spec = importlib.util.spec_from_file_location("candidate", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Agent()


def obs(image: bytes, t: float, info: dict, last=None):
    Observation = __import__("gga.protocol", fromlist=["Observation"]).Observation
    return Observation(image=image, elapsed_s=t, info=info, last_action=last or {})


def check(action, where: str):
    assert action.tool in TOOLS, f"{where}: unknown tool {action.tool!r}"
    json.dumps(action.params)
    if action.tool == "sequence":
        steps = action.params["steps"]
        assert 1 <= len(steps) <= 200
        for s in steps:
            assert ("duration_ms" in s) ^ ("duration_frames" in s), f"{where}: duration"
            assert ("x" in s) == ("y" in s), f"{where}: x/y must travel together"
            assert len(s.get("keys", [])) <= 8
    return action


KEYBOARD = {"width": 1600, "height": 1000, "game_id": "blarglike",
            "controls": "use the arrow keys for one grid step per press",
            "description": "turn-based dungeon", "fps": 20, "grid_frames": 4}
MOUSE = {"width": 1600, "height": 1000, "game_id": "asteroid_capitalist",
         "controls": "Use WASD to fly, move the mouse to aim, hold the left mouse button to fire",
         "description": "action shooter", "fps": 20, "grid_frames": 4}
FAST = {"width": 1600, "height": 1000, "controls": "hold arrow up to accelerate, left and right to steer",
        "description": "racing", "fps": 20, "grid_frames": 4}


def main(path: Path) -> None:
    make_stub()
    specs = toolspecs()
    a = load(path)

    # opening
    seq = []
    for i, t in enumerate((0.0, 0.2, 0.4)):
        seq.append(check(a.step(obs(b"frame%d" % i, t, KEYBOARD), specs), "open"))
    assert [(x.tool, x.params) for x in seq] == [
        ("press_key", {"key": "Space"}), ("press_key", {"key": "Enter"}), ("click", {"x": 800, "y": 500})
    ], seq

    # keyboard policy: directions rotate (held program or discrete press)
    seen = set()
    for i in range(60):
        act = check(a.step(obs(b"k%d" % i, 0.6 + 0.2 * i, KEYBOARD), specs), "keyboard")
        if act.tool == "sequence":
            seen.add(tuple(act.params["steps"][0]["keys"]))
        elif act.tool == "press_key":
            seen.add((act.params["key"],))
    assert len(seen) >= 3, seen

    # mouse policy holds fire and moves the pointer (greedy agents try it via optimism)
    m = load(path)
    for i, t in enumerate((0.0, 0.2, 0.4)):
        m.step(obs(b"m%d" % i, t, MOUSE), specs)
    fire = []
    for i in range(40):
        act = check(m.step(obs(b"m%d" % (i + 3), 0.6 + 0.2 * i, MOUSE), specs), "mouse")
        if act.tool == "sequence" and act.params["steps"][0].get("buttons") == ["left"]:
            fire.append(act)
    assert fire, "mouse game never held the left button"
    assert "x" in fire[0].params["steps"][0] and "y" in fire[0].params["steps"][0]

    # accelerated control keeps ArrowUp
    f = load(path)
    for i, t in enumerate((0.0, 0.2, 0.4)):
        f.step(obs(b"f%d" % i, t, FAST), specs)
    held = []
    for i in range(40):
        act = f.step(obs(b"f%d" % (i + 3), 0.6 + 0.2 * i, FAST), specs)
        held += list(act.params.get("steps", [{}])[0].get("keys", []))
    assert "ArrowUp" in held, held

    # frozen screen: opener cycles again
    fr = load(path)
    for i, t in enumerate((0.0, 0.2, 0.4)):
        fr.step(obs(b"z%d" % i, t, KEYBOARD), specs)
    recover = []
    for i in range(30):
        recover.append(fr.step(obs(b"same", 0.6 + 0.2 * i, KEYBOARD), specs))
    assert any(x.tool in ("press_key", "click") for x in recover), [x.tool for x in recover]

    # dropped reload: opener restarts at turn 0
    r = load(path)
    for i, t in enumerate((0.0, 0.2, 0.4, 0.6)):
        r.step(obs(b"r%d" % i, t, KEYBOARD), specs)
    act = r.step(obs(b"r4", 0.8, KEYBOARD, {"dropped": [{"code": "reload"}]}), specs)
    assert (act.tool, act.params) == ("press_key", {"key": "Space"}), act

    # new game: clock reset restarts the opener
    act = r.step(obs(b"n0", 0.0, KEYBOARD), specs)
    assert (act.tool, act.params) == ("press_key", {"key": "Space"}), act

    print(f"OK  {path.name}: opening, keyboard, mouse, fast, freeze, reload, new-game")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
