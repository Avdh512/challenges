"""
tune_es.py -- Evolution Strategy over layer P (the heuristic constants).
Adds a top-10 report on the search scores and a 100-game holdout.
"""
import argparse
import json
import math
import time

import numpy as np

from evaluate import evaluate_population, load_agent, save_params


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="main_tunable.py")
    ap.add_argument("--baseline", default="main.py")
    ap.add_argument("--opp-extra", nargs="*", default=[])
    ap.add_argument("--gens", type=int, default=60)
    ap.add_argument("--pop", type=int, default=16)
    ap.add_argument("--games", type=int, default=24)
    ap.add_argument("--sigma", type=float, default=0.25)
    ap.add_argument("--lr", type=float, default=0.3)
    ap.add_argument("--clip", type=float, default=1.5)
    ap.add_argument("--confirm-every", type=int, default=5)
    ap.add_argument("--target", type=float, default=0.60)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="best_params_es.json")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    defaults = dict(load_agent(a.main, {}, "probe").P)
    names = sorted(defaults)
    n = len(names)
    opponents = [(a.baseline, None)] + [(p, None) for p in a.opp_extra]

    def to_params(x):
        P = {}
        for name, xi in zip(names, x):
            v = defaults[name] * math.exp(float(np.clip(xi, -a.clip, a.clip)))
            P[name] = int(round(v)) if isinstance(defaults[name], int) else v
        return {"P": P}

    theta = np.zeros(n)
    big = a.games * 4
    best = evaluate_population(a.main, [to_params(theta)], opponents,
                               [10**6 + i for i in range(big)], a.workers)[0]
    print(f"start: defaults score = {best:.3f} (should be ~0.5 vs identical baseline)")
    save_params(a.out, to_params(theta))

    TRACK = []
    for gen in range(1, a.gens + 1):
        t0 = time.time()
        seeds = [gen * 1000 + i for i in range(a.games)]
        half = rng.standard_normal((a.pop // 2, n))
        eps = np.concatenate([half, -half])
        cands = [to_params(theta + a.sigma * e) for e in eps]
        fits = np.array(evaluate_population(a.main, cands, opponents, seeds, a.workers))
        for c, f in zip(cands, fits):
            TRACK.append((float(f), c))

        ranks = fits.argsort().argsort().astype(float)
        F = ranks / (len(ranks) - 1) - 0.5
        theta += a.lr / (len(eps) * a.sigma) * (F[:, None] * eps).sum(axis=0)

        msg = f"gen {gen:3d} | pop mean {fits.mean():.3f} max {fits.max():.3f} | {time.time()-t0:.0f}s"
        if gen % a.confirm_every == 0:
            score = evaluate_population(a.main, [to_params(theta)], opponents,
                                        [10**6 + i for i in range(big)], a.workers)[0]
            msg += f" | CONFIRM {score:.3f} (best {best:.3f})"
            if score > best:
                best = score
                save_params(a.out, to_params(theta))
                msg += "  <- saved"
            if best >= a.target:
                print(msg)
                print(f"target {a.target} reached, stopping")
                break
        print(msg)

    print(f"done. best confirmed score {best:.3f} -> {a.out}")
    top = sorted(TRACK, key=lambda x: -x[0])[:10]
    hold = evaluate_population(a.main, [c for _, c in top], opponents,
                               [2 * 10**6 + i for i in range(100)], a.workers)
    print("\n=== TOP 10 ES (search / 100-game holdout) ===")
    for i, ((f, c), h) in enumerate(zip(top, hold), 1):
        print(f"{i:2d} search={f:.3f} holdout={h:.3f} {json.dumps(c)}")


if __name__ == "__main__":
    main()
