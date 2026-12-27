#!/usr/bin/env python3
"""Verify internal consistency and exact McNemar p-values in poster/data/results.json."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    """Exact two-sided McNemar test via binomial tail sum."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * tail)


def verify(data_path: Path) -> None:
    data = json.loads(data_path.read_text(encoding="utf-8"))

    for task_name, task in data["tasks"].items():
        base_succ = task["eval"]["base"]["success"]
        for unit in ("frames", "takeovers", "rollouts"):
            unit_dict = task["eval"].get(unit)
            if not unit_dict:
                continue
            for method, rec in unit_dict.items():
                if rec is None:  # not evaluated yet
                    continue
                succ = rec["success"]
                fixed = rec["fixed"]
                broke = rec["broke"]
                assert fixed - broke == succ - base_succ, (
                    f"{task_name}/{unit}/{method}: fixed({fixed}) - broke({broke}) "
                    f"!= succ({succ}) - base({base_succ})"
                )
                exact_p = mcnemar_exact_two_sided(fixed, broke)
                recorded_p = rec["p_vs_base"]
                assert abs(exact_p - recorded_p) < 5e-4, (
                    f"{task_name}/{unit}/{method}: exact p={exact_p:.6f} vs recorded {recorded_p}"
                )

        for unit, pairs in task["pairwise"].items():
            for pair_name, rec in pairs.items():
                b, c = rec["discordant"]
                assert c - b == rec["diff"], f"{task_name}/{unit}/{pair_name}: diff mismatch"
                exact_p = mcnemar_exact_two_sided(b, c)
                assert abs(exact_p - rec["p"]) < 5e-4, (
                    f"{task_name}/{unit}/{pair_name}: exact p={exact_p:.6f} vs recorded {rec['p']}"
                )

        # Every cut must sit exactly on its unit's budget level
        for unit, cuts in task["cuts"].items():
            for method, cut in cuts.items():
                assert cut[unit] == cut["level"], f"{task_name}/{unit}/{method}: {cut[unit]} != {cut['level']}"

    print(f"[OK] Verified all data invariants and exact McNemar p-values in {data_path}")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "data" / "results.json"
    verify(path)
