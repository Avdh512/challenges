"""Package a GGA agent as a submittable Kaggle kernel folder.

The competition is kernel-only (`onlyAllowKernelSubmissions: true`) and the
gateway reads the agent from /kaggle/working/agent.py, so every submission is a
notebook that (1) puts the competition dataset on sys.path, (2) writes the
agent file, and (3) runs GGAInferenceServer().run().

Usage
-----
    python challenge_2/tools/make_kernel.py \
        --agent challenge_2/agents/v1_generalist/agent.py \
        --slug gga-v1-generalist \
        --title "GGA v1 generalist" \
        --out build/gga-v1-generalist

Then push (this uploads and runs a Save & Run All, which writes the placeholder
submission.parquet that makes the version submittable):

    kaggle kernels push -p build/gga-v1-generalist

And submit the finished version (this spends one daily submission):

    kaggle competitions submit -c generalist-gaming-agent \
        -k demonislive/gga-v1-generalist -v 1 -f submission.parquet -m "..."
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PATH_CELL = """import sys
from pathlib import Path
root = next(p.parent for pat in ("*/kaggle_evaluation", "competitions/*/kaggle_evaluation")
            for p in Path("/kaggle/input").glob(pat))
sys.path.insert(0, str(root))
print("harness root:", root)"""

RUN_CELL = """from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

server = GGAInferenceServer()
server.run()"""

ENV_CELL = """# Perception needs an image decoder at scoring time. Print what is available so
# the kernel log proves whether the vision path is real or on its byte fallback.
for _mod in ("PIL", "numpy", "cv2", "torch"):
    try:
        _m = __import__(_mod)
        print(f"{_mod}: {getattr(_m, '__version__', 'present')}")
    except Exception as _exc:
        print(f"{_mod}: MISSING ({_exc})")

# A weights-backed agent can only be judged from the log: show whether the
# competition dataset actually shipped a readout to load.
from pathlib import Path as _Path
_weights = sorted(_Path("/kaggle/input").rglob("readout.safetensors"))
print("readout.safetensors:", [str(p) for p in _weights] or "MISSING")"""


def cell(source: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": source}


def build(agent_path: Path, slug: str, title: str, out: Path, user: str = "demonislive",
          gpu: bool = False, models: list[str] | None = None, machine: str = "") -> Path:
    agent = agent_path.read_text(encoding="utf-8")
    out.mkdir(parents=True, exist_ok=True)

    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": f"# {title}\n\nAgent source: `{agent_path.as_posix()}`. "
                          "The official GGA harness is the referee; this notebook only packages the policy.",
            },
            cell(PATH_CELL),
            cell(ENV_CELL),
            cell("%%writefile /kaggle/working/agent.py\n" + agent),
            cell(RUN_CELL),
        ],
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    (out / f"{slug}.ipynb").write_text(json.dumps(notebook, indent=1), encoding="utf-8")

    meta = {
        "id": f"{user}/{slug}",
        "title": title,
        "code_file": f"{slug}.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_internet": False,
        "machine_shape": machine,
        "competition_sources": ["generalist-gaming-agent"],
        "dataset_sources": [],
        "kernel_sources": [],
        "model_sources": models or [],
    }
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", type=Path, required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--user", default="demonislive")
    ap.add_argument("--gpu", action="store_true",
                    help="request a GPU for a weights-backed agent (Drex Max)")
    ap.add_argument("--model", action="append", default=[],
                    help="attach a Kaggle model, e.g. nace-ai/drex-max/transformers/v1/1")
    ap.add_argument("--machine", default="",
                    help="machine shape, e.g. NvidiaRtxPro6000 (needed for a 27B model)")
    args = ap.parse_args()
    print(build(args.agent, args.slug, args.title, args.out, args.user, args.gpu, args.model, args.machine))


if __name__ == "__main__":
    main()
