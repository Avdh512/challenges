"""
tune_cem.py -- Cross-Entropy Method over layer R (linear residual weights/biases).
Adds a top-10 report on the search scores and a 100-game holdout.
"""
import argparse
import json
import time

import numpy as np

from evaluate import evaluate_population, load_agent, save_params


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="main_tunable.py")
    ap.add_argument("--baseline", default="main.py")
    ap.add_argument("--opp-extra", nargs="*", default=[])
    ap.add_argument("--init-params", default=None)
    ap.add_argument("--gens", type=int, default=60)
    ap.add_argument("--pop", type=int, default=24)
    ap.add_argument("--elite", type=float, default=0.25)
    ap.add_argument("--games", type=int, default=24)
    ap.add_argument("--init-sd", type=float, default=0.4)
    ap.add_argument("--sd-floor", type=float, default=0.03)
    ap.add_argument("--smooth", type=float, default=0.7)
    ap.add_argument("--confirm-every", type=int, default=5)
    ap.add_argument("--target", type=float, default=0.60)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="best_params_cem.json")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    keys = list(load_agent(a.main, {}, "probe").RESIDUAL_KEYS)
    n = len(keys)
    P_fixed = {}
    if a.init_params:
        with open(a.init_params) as f:
            P_fixed = json.load(f).get("P", {})
    opponents = [(a.baseline, None)] + [(p, None) for p in a.opp_extra]

    def to_params(w):
        return {"P": P_fixed, "R": {k: float(v) for k, v in zip(keys, w)}}

    mu, sd = np.zeros(n), np.full(n, a.init_sd)
    k_elite = max(2, int(a.pop * a.elite))
    big = a.games * 4
    confirm_seeds = [10**6 + i for i in range(big)]

    best = evaluate_population(a.main, [to_params(mu)], opponents, confirm_seeds, a.workers)[0]
    print(f"start: score {best:.3f}  ({n} weights, {len(opponents)} opponent(s))")
    save_params(a.out, to_params(mu))

    TRACK = []
    for gen in range(1, a.gens + 1):
        t0 = time.time()
        seeds = [gen * 1000 + i for i in range(a.games)]
        samples = mu + sd * rng.standard_normal((a.pop, n))
        cands = [to_params(s) for s in samples]
        fits = np.array(evaluate_population(a.main, cands, opponents, seeds, a.workers))
        for c, f in zip(cands, fits):
            TRACK.append((float(f), c))

        elite = samples[np.argsort(-fits)[:k_elite]]
        mu = a.smooth * elite.mean(axis=0) + (1 - a.smooth) * mu
        sd = np.maximum(a.smooth * elite.std(axis=0) + (1 - a.smooth) * sd, a.sd_floor)

        msg = (f"gen {gen:3d} | pop mean {fits.mean():.3f} elite mean {np.sort(fits)[-k_elite:].mean():.3f}"
               f" | mean|sd| {sd.mean():.3f} | {time.time()-t0:.0f}s")
        if gen % a.confirm_every == 0:
            score = evaluate_population(a.main, [to_params(mu)], opponents, confirm_seeds, a.workers)[0]
            msg += f" | CONFIRM {score:.3f} (best {best:.3f})"
            if score > best:
                best = score
                save_params(a.out, to_params(mu))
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
    print("\n=== TOP 10 CEM (search / 100-game holdout) ===")
    for i, ((f, c), h) in enumerate(zip(top, hold), 1):
        print(f"{i:2d} search={f:.3f} holdout={h:.3f} {json.dumps(c)}")


if __name__ == "__main__":
    main()
