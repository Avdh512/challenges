"""Download replay JSONs for a submission's episodes (parallel, resumable)."""
import concurrent.futures as cf
import os
import subprocess
import sys

KAGGLE = os.path.join(os.environ["APPDATA"], "Python", "Python314", "Scripts", "kaggle.exe")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def episodes(sub_id):
    out = subprocess.run(
        [KAGGLE, "competitions", "episodes", str(sub_id), "--format", "csv"],
        capture_output=True, text=True, cwd=ROOT,
    ).stdout
    ids = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if line and line.split(",")[0].isdigit():
            ids.append(int(line.split(",")[0]))
    return ids


def main():
    sub_id = sys.argv[1]
    dest = os.path.join(ROOT, sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, "replays")
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    os.makedirs(dest, exist_ok=True)
    ids = episodes(sub_id)[:limit]
    print(f"sub {sub_id}: {len(ids)} episodes, dest {dest}")

    def fetch(eid):
        f = os.path.join(dest, f"episode-{eid}-replay.json")
        if os.path.exists(f) and os.path.getsize(f) > 1000:
            return eid, "cached"
        subprocess.run([KAGGLE, "competitions", "replay", str(eid), "-p", dest, "-q"],
                       capture_output=True, text=True, cwd=ROOT)
        return eid, "ok" if os.path.exists(f) else "fail"

    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        for eid, st in ex.map(fetch, ids):
            print(eid, st)


if __name__ == "__main__":
    main()
