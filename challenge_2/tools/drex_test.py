"""Checks the v7 Drex edits without the 255-way model or a Kaggle kernel.

`smoke_test.py` proves the fallback is a legal agent. This script proves the
parts that sit *around* the decision model: the option contract is still 255,
a hold becomes a tap in turn-based games, a click becomes held fire in a
shooter, and a repeated `wait` is overruled on a moving screen.

Usage:
    python challenge_2/tools/drex_test.py challenge_2/agents/v7_drex/agent.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import smoke_test as st  # noqa: E402  (reuses the gga.protocol stub)


def main(path: Path) -> None:
    st.make_stub()
    agent = st.load(path)

    # The model's readout is fixed: 1 wait + 59 holds + 195 clicks.
    import importlib.util
    spec = importlib.util.spec_from_file_location("v7", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert len(mod.OPTIONS) == 255, len(mod.OPTIONS)
    names = list(mod.OPTIONS)
    assert sum(1 for n in names if n == "wait") == 1
    assert sum(1 for n in names if n.startswith("hold ")) == 59
    assert sum(1 for n in names if n.startswith("click ")) == 195

    def act(name, **kw):
        probs = [0.0] * 255
        probs[names.index(name)] = 1.0
        return agent._decide(probs, 1600, 1000, kw.get("moving", True))

    # Real-time: a hold stays a held sequence.
    a = act("hold ArrowRight")
    assert a.tool == "sequence" and a.params["steps"][0]["keys"] == ["ArrowRight"]
    assert a.params["steps"][0]["duration_ms"] == 0

    # Turn mode: the same hold is one discrete press, never a held key.
    agent._profile({"controls": "grid; one step per press", "description": "turn-based dungeon"})
    a = act("hold ArrowRight")
    assert a.tool == "press_key" and a.params["key"] == "ArrowRight", a

    # Shooter: a click cell is an aim point with the trigger held.
    agent._profile({"controls": "mouse to aim, hold left button to fire", "description": "shooter"})
    click = next(n for n in names if n.startswith("click "))
    a = act(click)
    assert a.tool == "sequence", a
    step = a.params["steps"][0]
    assert step["buttons"] == ["left"] and "x" in step and "y" in step

    # No-idle: a second wait on a moving screen is overruled.
    agent.waits = 1
    a = act("wait", moving=True)
    assert a.tool != "wait", a

    # A wait is still legal on a genuinely still screen.
    agent.waits = 1
    a = act("wait", moving=False)
    assert a.tool == "wait", a

    print(f"OK  {path.name}: 255 options, turn tap, mouse fire, no-idle, quiet wait")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
