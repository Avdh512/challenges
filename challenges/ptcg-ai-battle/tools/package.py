import os
import sys
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(src, out):
    src = os.path.join(ROOT, src) if not os.path.isabs(src) else src
    out = os.path.join(ROOT, out) if not os.path.isabs(out) else out
    deck = [int(x) for x in open(os.path.join(src, "deck.csv")).read().split() if x.strip()]
    assert len(deck) == 60, (src, len(deck))
    with tarfile.open(out, "w:gz") as t:
        for name in ("main.py", "deck.csv"):
            t.add(os.path.join(src, name), arcname=name)
        for dirpath, dirnames, filenames in os.walk(os.path.join(src, "cg")):
            if "__pycache__" in dirpath:
                continue
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                t.add(p, arcname=os.path.relpath(p, src))
    print(out, round(os.path.getsize(out) / 1048576, 2), "MB")


if __name__ == "__main__":
    for src, out in zip(sys.argv[1::2], sys.argv[2::2]):
        build(src, out)
