import argparse
import csv
import warnings
from dataclasses import replace
from itertools import product
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning, module="pgmpy")

from core.decision import recommend
from core.network import build_model
from core.params import ACTIONS, CONCEPTS, DAYS, DIFFICULTY, PROFILES, AVERAGE, _shift

SCENARIOS = [dict(zip(CONCEPTS, combo)) for combo in product(DIFFICULTY, repeat=len(CONCEPTS))]


def n_hard(difficulties: dict) -> int:
    return sum(d == "hard" for d in difficulties.values())


def decision_grid() -> list:
    rows = []
    for name, profile in PROFILES.items():
        model = build_model(profile)
        for diffs, days in product(SCENARIOS, DAYS):
            rec = recommend(profile, diffs, days, model=model)
            ranked = sorted(rec.expected_utilities.values(), reverse=True)
            rows.append({
                "profile": name,
                **diffs,
                "n_hard": n_hard(diffs),
                "days": days,
                **{f"eu_{a}": round(rec.expected_utilities[a], 4) for a in ACTIONS},
                "best": rec.action,
                "margin": round(ranked[0] - ranked[1], 4),
            })
    return rows


def sweep(make_profile, values, label) -> list:
    rows = []
    for v in values:
        profile = make_profile(v)
        model = build_model(profile)
        for k, days in product(range(len(CONCEPTS) + 1), DAYS):
            diffs = SCENARIOS[[n_hard(s) for s in SCENARIOS].index(k)]
            rec = recommend(profile, diffs, days, model=model)
            rows.append({label: round(v, 3), "n_hard": k, "days": days,
                         **{f"eu_{a}": round(rec.expected_utilities[a], 4) for a in ACTIONS},
                         "best": rec.action})
    return rows


def weight_sweep(step=0.05) -> list:
    n = round(1 / step)
    return sweep(lambda w: replace(AVERAGE, name=f"w={w:.2f}", success_weight=w),
                 [i * step for i in range(n + 1)], "w")


def mastery_sweep(step=0.05, low=-0.30, high=0.20) -> list:
    n = round((high - low) / step)
    return sweep(lambda s: replace(AVERAGE, name=f"shift={s:+.2f}", p_mastery_high=_shift(AVERAGE.p_mastery_high, s)),
                 [low + i * step for i in range(n + 1)], "shift")


def flip_points(rows: list, label: str) -> list:
    out = []
    keyed = {}
    for r in rows:
        keyed.setdefault((r["n_hard"], r["days"]), []).append(r)
    for (k, days), series in sorted(keyed.items()):
        series.sort(key=lambda r: r[label])
        for prev, cur in zip(series, series[1:]):
            if prev["best"] != cur["best"]:
                out.append({"n_hard": k, "days": days, "from": prev["best"], "to": cur["best"],
                            f"{label}_between": f"{prev[label]:.2f}-{cur[label]:.2f}"})
    return out


def write_csv(path: Path, rows: list):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(grid: list) -> str:
    lines = ["profile        n_hard  few      some     many"]
    for name in PROFILES:
        for k in range(len(CONCEPTS) + 1):
            cells = {r["days"]: r["best"] for r in grid if r["profile"] == name and r["n_hard"] == k}
            lines.append(f"{name:<14} {k:<7} " + " ".join(f"{cells[d]:<8}" for d in DAYS))
    counts = {name: {a: sum(r["best"] == a for r in grid if r["profile"] == name) for a in ACTIONS} for name in PROFILES}
    lines.append("")
    lines += [f"{name:<14} " + "  ".join(f"{a}={c}" for a, c in cnt.items()) for name, cnt in counts.items()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Simulate student types and run sensitivity analyses.")
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--plots", action="store_true", help="also render figures (needs matplotlib)")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)

    grid = decision_grid()
    w_rows, s_rows = weight_sweep(), mastery_sweep()
    write_csv(args.out / "decisions.csv", grid)
    write_csv(args.out / "sweep_weight.csv", w_rows)
    write_csv(args.out / "sweep_mastery.csv", s_rows)
    write_csv(args.out / "flips_weight.csv", flip_points(w_rows, "w"))
    write_csv(args.out / "flips_mastery.csv", flip_points(s_rows, "shift"))
    summary = summarize(grid)
    (args.out / "summary.txt").write_text(summary + "\n")
    print(summary)

    if args.plots:
        from plots import render_all
        render_all(grid, args.out)


if __name__ == "__main__":
    main()