from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from core.params import ACTIONS, CONCEPTS, DAYS, PROFILES

COLORS = {"intense": "#257de0", "light": "#f47230", "rest": "#00b894"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
})


def decision_map(grid: list, path: Path):
    fig, axes = plt.subplots(1, len(PROFILES), figsize=(12, 3.6), sharey=True)
    hard = range(len(CONCEPTS) + 1)
    for ax, name in zip(axes, PROFILES):
        cells = {(r["n_hard"], r["days"]): r for r in grid if r["profile"] == name}
        for i, k in enumerate(hard):
            for j, d in enumerate(DAYS):
                r = cells[(k, d)]
                ax.add_patch(plt.Rectangle((j + 0.04, i + 0.04), 0.92, 0.92, color=COLORS[r["best"]], lw=0))
                ax.text(j + 0.5, i + 0.5, r["best"], ha="center", va="center", color="white", fontsize=9, weight="bold")
        ax.set_xlim(0, len(DAYS))
        ax.set_ylim(0, len(hard))
        ax.set_xticks([j + 0.5 for j in range(len(DAYS))], DAYS)
        ax.set_yticks([i + 0.5 for i in hard], [str(k) for k in hard])
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(name.replace("_", "-"), color=TEXT, fontsize=11)
        ax.set_xlabel("days left")
    axes[0].set_ylabel("number of hard concepts")
    fig.legend(handles=[Patch(color=COLORS[a], label=a) for a in ACTIONS], loc="lower center", ncol=3, frameon=False)
    fig.suptitle("Recommended action by student type, difficulty and days left", color=TEXT, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def weight_curve(rows: list, path: Path, n_hard: int = 1, days: str = "some"):
    pts = sorted((r for r in rows if r["n_hard"] == n_hard and r["days"] == days), key=lambda r: r["w"])
    ws = [r["w"] for r in pts]
    fig, ax = plt.subplots(figsize=(7, 4))
    for a in ACTIONS:
        ys = [r[f"eu_{a}"] for r in pts]
        ax.plot(ws, ys, color=COLORS[a], lw=2)
        ax.annotate(a, (ws[-1], ys[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=TEXT)
    ax.axvline(0.7, color=MUTED, lw=1, ls="--")
    ax.annotate("default w = 0.7", (0.7, ax.get_ylim()[1]), xytext=(4, -12), textcoords="offset points", color=MUTED, fontsize=9)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_xlabel("w (weight on exam success; 1 - w on low stress)")
    ax.set_ylabel("expected utility")
    ax.set_title(f"Average student, {n_hard} hard concept, '{days}' days left: EU vs w", color=TEXT, loc="left")
    ax.set_xlim(0, 1.08)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def render_all(grid: list, out: Path, w_rows: list = None):
    from experiments import weight_sweep
    decision_map(grid, out / "decision_map.png")
    weight_curve(w_rows or weight_sweep(step=0.01), out / "eu_vs_weight.png")