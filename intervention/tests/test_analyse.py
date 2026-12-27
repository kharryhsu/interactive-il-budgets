#!/usr/bin/env python3
"""Check the analysis on fake eval logs, and that the committed logs give the published numbers. Standard
library only.

    python intervention/tests/test_analyse.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyse import bootstrap, gap, load_wins, wilson  # noqa: E402


def write_log(root: Path, wins: list[bool], first_seed: int = 0) -> None:
    folder = root / "toy" / "cut_uniform_frames-toy-aloha_agilex-joint-0"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "rollouts.jsonl").write_text("".join(
        json.dumps({"seed": first_seed + i, "outcome": "success" if w else "timeout"}) + "\n"
        for i, w in enumerate(wins)))


def test_load_wins() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        write_log(Path(tmp), [True, False, True])
        assert load_wins(Path(tmp), "toy", "cut_uniform_frames") == {0: True, 1: False, 2: True}
        assert load_wins(Path(tmp), "toy", "cut_risk_frames") is None  # not evaluated


def test_wilson() -> None:
    low, high = wilson(50, 100)
    assert abs(low - 40.4) < 0.1 and abs(high - 59.6) < 0.1
    assert abs(wilson(100, 100)[1] - 100) < 1e-9


def test_gap_is_paired_by_seed() -> None:
    assert gap({1: True, 2: False}, {2: True, 1: False}) == [1, -1]
    try:
        gap({1: True}, {2: True})
    except ValueError:
        return
    raise AssertionError("models evaluated on different scenes were compared")


def test_bootstrap() -> None:
    same = bootstrap([1] * 100)
    assert (same.points, same.low, same.high, same.p) == (100, 100, 100, 0)
    none = bootstrap([1, -1] * 50)
    assert none.points == 0 and none.low < 0 < none.high and none.p > 0.5


def test_published_numbers() -> None:
    """The project page and the poster: Disagreement - Random, expert frames minus rollouts."""
    root = Path(__file__).resolve().parents[2] / "eval_result"
    task = "place_burger_fries"
    wins = {(m, u): load_wins(root, task, f"cut_{m}_{u}")
            for m in ("uniform", "disagreement") for u in ("frames", "rollouts")}
    change = [f - r for f, r in zip(gap(wins["disagreement", "frames"], wins["uniform", "frames"]),
                                    gap(wins["disagreement", "rollouts"], wins["uniform", "rollouts"]))]
    result = bootstrap(change)
    assert (result.points, result.low, result.high) == (17, 5, 30), result
    assert round(result.p, 3) == 0.008, result


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
