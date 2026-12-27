#!/usr/bin/env python3
"""Print a task's success rates, the gaps between methods, and how the gaps change with the budget unit.

From the repo root, any Python 3.10+, after the evals:
    python intervention/analyse.py <task> [--eval_dir eval_result]
Models without an eval log are left out. Writes nothing.

Intervals are 95%: Wilson for a success rate, paired bootstrap over the test scenes for a gap.
"""
from __future__ import annotations

import argparse
import json
import random
from itertools import combinations
from math import sqrt
from pathlib import Path
from typing import NamedTuple, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
NAMES = {"uniform": "Random", "disagreement": "Disagreement", "risk": "Failure prediction"}
UNITS = ("frames", "takeovers", "rollouts")
RESAMPLES = 5000


class Result(NamedTuple):
    points: float  # percentage points
    low: float
    high: float
    p: float  # two-sided, uncorrected


def load_wins(eval_dir: Path, task: str, dataset: str) -> dict[int, bool] | None:
    """Success per seed, or None without a log."""
    path = eval_dir / task / f"{dataset}-{task}-aloha_agilex-joint-0" / "rollouts.jsonl"
    if not path.exists():
        return None
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return {row["seed"]: row["outcome"] == "success" for row in rows}


def wilson(wins: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval of a success rate, in percent."""
    rate, scale = wins / n, 1 + z * z / n
    centre = (rate + z * z / 2 / n) / scale
    half = z * sqrt(rate * (1 - rate) / n + z * z / 4 / n / n) / scale
    return 100 * (centre - half), 100 * (centre + half)


def gap(a: dict[int, bool], b: dict[int, bool]) -> list[int]:
    """a's success minus b's on each scene, in seed order."""
    if a.keys() != b.keys():
        raise ValueError("the two models were evaluated on different scenes")
    return [a[seed] - b[seed] for seed in sorted(a)]


def bootstrap(per_scene: Sequence[int]) -> Result:
    """Mean over the scenes, with a percentile interval and p from resampling the scenes."""
    n = len(per_scene)
    rng = random.Random(0)  # every comparison sees the same resamples
    sums = sorted(sum(per_scene[i] for i in rng.choices(range(n), k=n)) for _ in range(RESAMPLES))
    tail = min(sum(s <= 0 for s in sums), sum(s >= 0 for s in sums))
    cut = RESAMPLES // 40  # 2.5% on each side
    scale = 100 / n
    return Result(sum(per_scene) * scale, sums[cut] * scale, sums[-cut - 1] * scale,
                  min(1.0, 2 * tail / RESAMPLES))


def show(label: str, result: Result) -> None:
    p = f"p = {result.p:.3f}" if result.p >= 0.001 else "p < 0.001"
    print(f"  {label:<62}{result.points:+4.0f}  ({result.low:+.0f} to {result.high:+.0f})  {p}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task")
    parser.add_argument("--eval_dir", type=Path, default=REPO_ROOT / "eval_result")
    args = parser.parse_args()

    datasets = ["demo_clean", "cut_moredemos_frames", *(f"cut_{m}_{u}" for u in UNITS for m in NAMES)]
    wins = {d: w for d in datasets if (w := load_wins(args.eval_dir, args.task, d)) is not None}
    if not wins:
        parser.error(f"no eval logs of {args.task} in {args.eval_dir}")
    print("Success rate, % (95% interval)")
    for dataset, won in wins.items():
        low, high = wilson(sum(won.values()), len(won))
        print(f"  {dataset:<28}{100 * sum(won.values()) / len(won):3.0f}  ({low:.0f} to {high:.0f})")

    gaps = {(a, b, u): gap(wins[f"cut_{b}_{u}"], wins[f"cut_{a}_{u}"])
            for a, b in combinations(NAMES, 2) for u in UNITS
            if f"cut_{a}_{u}" in wins and f"cut_{b}_{u}" in wins}
    print("\nGap between two methods, percentage points")
    for (a, b, unit), per_scene in gaps.items():
        show(f"{NAMES[b]} - {NAMES[a]}, equal {unit}", bootstrap(per_scene))
    changes = {(a, b, u, v): [x - y for x, y in zip(gaps[a, b, u], gaps[a, b, v])]
               for a, b in combinations(NAMES, 2) for u, v in combinations(UNITS, 2)
               if (a, b, u) in gaps and (a, b, v) in gaps}
    if changes:
        print(f"\nChange of the gap between units ({len(changes)} comparisons, p uncorrected)")
    for (a, b, u, v), per_scene in changes.items():
        show(f"{NAMES[b]} - {NAMES[a]}, {u} minus {v}", bootstrap(per_scene))


if __name__ == "__main__":
    main()
