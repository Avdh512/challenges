"""Build and push a Kaggle kernel variant of the ultra900 notebook.

Usage: python tools/kaggle_variant.py <src.ipynb> <slug> <out_dir> [SELECTED]

Copies the notebook, replaces the SELECTED constant in the config cell, writes
kernel-metadata.json (competition + public baseline dataset) and pushes it.
"""

import json
import os
import subprocess
import sys

KAGGLE = os.path.join(os.environ["APPDATA"], "Python", "Python314", "Scripts", "kaggle.exe")


def main():
    src, slug, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    selected = sys.argv[4] if len(sys.argv) > 4 else None

    nb = json.load(open(src, encoding="utf-8"))
    if selected:
        hit = False
        for c in nb["cells"]:
            if c["cell_type"] != "code":
                continue
            s = "".join(c["source"])
            if "SELECTED = '" in s:
                lines = s.splitlines()
                for i, line in enumerate(lines):
                    if line.strip().startswith("SELECTED = '"):
                        lines[i] = "SELECTED = '%s'" % selected
                        hit = True
                c["source"] = "\n".join(lines)
        if not hit:
            raise SystemExit("SELECTED assignment not found")

    os.makedirs(out_dir, exist_ok=True)
    out_nb = os.path.join(out_dir, "kernel.ipynb")
    open(out_nb, "w", encoding="utf-8").write(json.dumps(nb))

    title = slug.split("/")[-1].replace("-", " ")
    meta = {
        "id": slug,
        "title": title,
        "code_file": "kernel.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": False,
        "enable_internet": False,
        "keywords": [],
        "dataset_sources": ["cristobaltudela/ptcg-playground-public-baseline"],
        "kernel_sources": [],
        "competition_sources": ["the-pokemon-company-ptcg-ai-battle-challenge-playground"],
    }
    open(os.path.join(out_dir, "kernel-metadata.json"), "w", encoding="utf-8").write(
        json.dumps(meta, indent=2)
    )
    print("pushing", slug, "selected=", selected)
    r = subprocess.run([KAGGLE, "kernels", "push", "-p", out_dir], capture_output=True, text=True)
    print(r.stdout.strip())
    print(r.stderr.strip())
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
