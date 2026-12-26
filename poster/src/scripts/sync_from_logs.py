#!/usr/bin/env python3
"""Fill one task's results in poster/data/results.json from its eval logs and cuts.csv.

Usage:
    python3 poster/src/scripts/sync_from_logs.py \
        --task place_burger_fries \
        --eval-dir eval_result/place_burger_fries \
        --cuts-csv runs/place_burger_fries/cuts.csv

A model without all of its --rollouts evaluated is written as null, which the poster draws as "result pending".
"""

from __future__ import annotations

import argparse
import csv
import json
from itertools import combinations
from pathlib import Path

from verify_data import mcnemar_exact_two_sided


def load_wins(eval_dir: Path, dataset: str, task: str, rollouts: int) -> dict[int, bool] | None:
    """Success per seed, or None while the eval is missing or unfinished."""
    path = eval_dir / f"{dataset}-{task}-aloha_agilex-joint-0" / "rollouts.jsonl"
    if not path.exists():
        return None
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    wins = {r["seed"]: r["outcome"] == "success" for r in rows}
    if len(wins) != rollouts:
        print(f"  {dataset}: {len(wins)} of {rollouts} rollouts, left pending")
        return None
    return wins


def discordant(a: dict[int, bool], b: dict[int, bool]) -> tuple[int, int]:
    """Scenes only a solved, scenes only b solved."""
    assert a.keys() == b.keys(), "the two models were evaluated on different scenes"
    return sum(a[s] and not b[s] for s in a), sum(b[s] and not a[s] for s in a)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill poster results.json from eval logs and cuts.csv")
    parser.add_argument("--task", default="place_burger_fries")
    parser.add_argument("--eval-dir", type=Path, required=True)
    parser.add_argument("--cuts-csv", type=Path, required=True)
    parser.add_argument("--rollouts", type=int, default=100, help="evaluation rollouts per finished model")
    parser.add_argument("--results-json", type=Path, default=Path(__file__).resolve().parents[2] / "data" / "results.json")
    args = parser.parse_args()

    data = json.loads(args.results_json.read_text(encoding="utf-8"))
    task = data["tasks"][args.task]
    units = [u for u in ("frames", "takeovers", "rollouts") if u in task["eval"]]

    base = load_wins(args.eval_dir, "demo_clean", args.task, args.rollouts)
    if base is None:
        parser.error(f"no finished base eval in {args.eval_dir}")
    task["eval"]["base"] = {"success": sum(base.values()), "n": len(base)}
    print(f"  base: {sum(base.values())}/{len(base)}")

    task["pairwise"] = {}
    for unit in units:
        done = {}
        for method in task["eval"][unit]:
            wins = load_wins(args.eval_dir, f"cut_{method}_{unit}", args.task, args.rollouts)
            if wins is None:
                task["eval"][unit][method] = None
                continue
            done[method] = wins
            fixed, broke = discordant(wins, base)
            task["eval"][unit][method] = {
                "success": sum(wins.values()),
                "n": len(wins),
                "fixed": fixed,
                "broke": broke,
                "p_vs_base": mcnemar_exact_two_sided(fixed, broke),
            }
            print(f"  {unit}/{method}: {sum(wins.values())}/{len(wins)} (+{fixed}/-{broke})")
        task["pairwise"][unit] = {}
        for a, b in combinations(done, 2):
            only_a, only_b = discordant(done[a], done[b])
            task["pairwise"][unit][f"{a}_vs_{b}"] = {
                "diff": only_b - only_a,
                "discordant": [only_a, only_b],
                "p": mcnemar_exact_two_sided(only_a, only_b),
            }

    task["cuts"] = {unit: {} for unit in units}
    with args.cuts_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            task["cuts"][row["unit"]][row["method"]] = {k: int(row[k]) for k in ("level", "rollouts", "takeovers", "frames", "failed")}

    args.results_json.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
