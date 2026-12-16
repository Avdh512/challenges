"""Generate the paper's figures from the real measurements.

Every number here comes from either the Kaggle public leaderboard (aggregates
only, no team rows) or `tools/bench_latency.py` run locally. Nothing is drawn
from imagination; edit the constants below only when the underlying data changes.

Usage:
    python challenge_2/paper/make_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
FIGS = HERE / "figures"
PAPER, INK, MUTED, ACCENT = "#fbfaf7", "#1a1a1a", "#8a8a8a", "#b5432b"

plt.rcParams.update({
    "pdf.fonttype": 42,
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})

# --- measured public scores (competition leaderboard, 2026-12-10) -----------
SCORES = [
    ("sample baseline", 0.001),
    ("v6 Perceiver", 0.003),
    ("v3 NitroGen-lite", 0.014),
    ("v2 greedy", 0.018),
    ("v4 Cradle-lite", 0.019),
    ("v5 Gamer-lite", 0.023),
    ("v7 Look", 0.010),
]
PENDING = None
MEDIAN, LEADER = 0.324, 0.588
Q1, Q3, P90 = 0.094, 0.374, 0.396
TEAMS, OUR_RANK = 2795, 2637


def save(fig, name: str) -> None:
    """Vector PDF for the paper, PNG for previews and the repo."""
    fig.savefig(FIGS / f"{name}.pdf")
    fig.savefig(FIGS / f"{name}.png", dpi=200)


def fig_ladder() -> None:
    rows = sorted(SCORES, key=lambda r: r[1]) + ([PENDING] if PENDING else [])
    labels = [r[0] for r in rows]
    vals = [r[1] if r[1] is not None else 0 for r in rows]

    fig, ax = plt.subplots(figsize=(6.4, 2.7))
    y = range(len(rows))
    for i, (label, v) in enumerate(rows):
        if v is None:
            ax.barh(i, 0.032, color="none", edgecolor=MUTED, hatch="///", linewidth=0.8)
            ax.text(0.034, i, "pending", va="center", fontsize=8, color=MUTED)
        else:
            ax.barh(i, v, color=ACCENT, height=0.55)

    ax.axvline(MEDIAN, color=INK, linestyle="--", linewidth=0.8)
    ax.text(MEDIAN + 0.005, len(rows) - 0.35, f"leaderboard median {MEDIAN:.3f}",
            fontsize=7.5, color=INK)
    ax.axvline(LEADER, color=MUTED, linestyle=":", linewidth=0.8)
    ax.text(LEADER - 0.005, 0.05, f"leader {LEADER:.3f}", fontsize=7.5,
            color=MUTED, ha="right")

    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.62)
    ax.set_xlabel("public leaderboard score (mean normalised, 0–1)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("Seven agents, one harness: a 0.022 spread", fontsize=9.5, loc="left")
    fig.tight_layout()
    save(fig, "ladder")
    plt.close(fig)


def fig_position() -> None:
    fig, ax = plt.subplots(figsize=(6.4, 1.55))
    ax.set_xlim(-0.01, 0.62)
    ax.set_ylim(-1, 1)

    # quartile band
    ax.add_patch(plt.Rectangle((Q1, -0.16), Q3 - Q1, 0.32, color=MUTED, alpha=0.18,
                               linewidth=0))
    ax.plot([MEDIAN, MEDIAN], [-0.24, 0.24], color=INK, linewidth=1.4)
    ax.plot([P90, P90], [-0.12, 0.12], color=INK, linewidth=0.7, linestyle=":")
    ax.plot([LEADER, LEADER], [-0.2, 0.2], color=MUTED, linewidth=0.9)

    ax.plot([0.023], [0], marker="o", markersize=7, color=ACCENT, zorder=5)
    ax.annotate("this work\n0.023", (0.023, 0), xytext=(0.06, 0.55),
                fontsize=8, color=ACCENT,
                arrowprops=dict(arrowstyle="-", color=ACCENT, linewidth=0.8))
    ax.text(MEDIAN, -0.55, "median", ha="center", fontsize=7.5)
    ax.text(Q1, 0.34, "p25", ha="center", fontsize=7, color=MUTED)
    ax.text(Q3, 0.34, "p75", ha="center", fontsize=7, color=MUTED)
    ax.text(P90, -0.42, "p90", ha="center", fontsize=7, color=MUTED)
    ax.text(LEADER, 0.3, "leader", ha="center", fontsize=7.5, color=MUTED)

    ax.set_yticks([])
    ax.set_xlabel(f"public score distribution, {TEAMS:,} teams (rank {OUR_RANK:,})")
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    save(fig, "position")
    plt.close(fig)


def fig_latency() -> None:
    data = json.loads((HERE / "latency.json").read_text(encoding="utf-8"))
    order = ["sample_baseline", "v1_generalist", "v2_greedy", "v3_nitrogen",
             "v4_vlm_rl", "v5_gamer", "v6_perceiver", "v7_look"]
    names = [n.replace("_", " ") for n in order if n in data]
    mean = [data[n]["mean_ms"] for n in order if n in data]
    p95 = [data[n]["p95_ms"] for n in order if n in data]

    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    x = range(len(names))
    ax.bar(x, mean, color=MUTED, width=0.6, label="mean")
    ax.bar(x, [p - m for p, m in zip(p95, mean)], bottom=mean, color=ACCENT,
           width=0.6, label="p95 − mean")
    ax.set_yscale("log")
    ax.set_ylim(0.005, 600)
    ax.axhline(130, color=INK, linestyle="--", linewidth=0.8)
    ax.text(-0.4, 60, "transport budget ~130 ms", fontsize=7.5, ha="left")
    ax.axhline(200, color=INK, linestyle=":", linewidth=0.8)
    ax.text(-0.4, 300, "action grid 200 ms", fontsize=7.5, ha="left")

    ax.set_xticks(list(x))
    ax.set_xticklabels(names, rotation=18, ha="right")
    ax.set_ylabel("ms per decision (log)")
    ax.legend(frameon=False, fontsize=7.5, ncol=2, loc="lower center",
              bbox_to_anchor=(0.5, 1.0))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "latency")
    plt.close(fig)


def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig_ladder()
    fig_position()
    fig_latency()
    for p in sorted(FIGS.glob("*.pdf")):
        print(p.name, p.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
