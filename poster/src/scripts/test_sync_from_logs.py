"""python3 poster/src/scripts/test_sync_from_logs.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SYNC = Path(__file__).with_name("sync_from_logs.py")
SUFFIX = "-toy-aloha_agilex-joint-0"
CUTS = """method,unit,level,rollouts,takeovers,frames,failed,failed_frames,dataset
uniform,frames,500,9,8,500,1,20,cut_uniform_frames
"""


class SyncTest(unittest.TestCase):
    def sync(self, evals: dict[str, list[bool]]) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name, wins in evals.items():
                (tmp / "eval" / name).mkdir(parents=True)
                rows = [{"seed": 100000 + i, "steps_act": 50, "outcome": "success" if w else "timeout"} for i, w in enumerate(wins)]
                (tmp / "eval" / name / "rollouts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
            (tmp / "cuts.csv").write_text(CUTS)
            results = tmp / "results.json"
            pending = {m: None for m in ("moredemos", "uniform", "disagreement", "risk")}
            results.write_text(json.dumps({"tasks": {"toy": {"eval": {"base": None, "frames": pending}, "cuts": {"frames": {}}}}}))
            subprocess.run(
                [sys.executable, SYNC, "--task", "toy", "--eval-dir", tmp / "eval", "--cuts-csv", tmp / "cuts.csv", "--results-json", results],
                check=True, capture_output=True,
            )
            return json.loads(results.read_text())["tasks"]["toy"]

    def test_reads_outcome_and_compares_on_the_same_scenes(self):
        toy = self.sync({
            "demo_clean" + SUFFIX: [True] * 50 + [False] * 50,
            "cut_uniform_frames" + SUFFIX: [False] * 5 + [True] * 65 + [False] * 30,
            "cut_risk_frames" + SUFFIX: [True] * 71 + [False] * 29,
            "cut_risk_frames" + SUFFIX + ".old_pre_fix": [True] * 73 + [False] * 27,
        })
        self.assertEqual(toy["eval"]["base"], {"success": 50, "n": 100})
        uniform = toy["eval"]["frames"]["uniform"]
        self.assertEqual((uniform["success"], uniform["fixed"], uniform["broke"]), (65, 20, 5))
        self.assertEqual(toy["eval"]["frames"]["risk"]["success"], 71)
        self.assertEqual(toy["pairwise"]["frames"]["uniform_vs_risk"]["diff"], 6)
        self.assertEqual(toy["cuts"]["frames"]["uniform"], {"level": 500, "rollouts": 9, "takeovers": 8, "frames": 500, "failed": 1})

    def test_unfinished_eval_stays_pending(self):
        toy = self.sync({"demo_clean" + SUFFIX: [True] * 100, "cut_uniform_frames" + SUFFIX: [True] * 42})
        self.assertIsNone(toy["eval"]["frames"]["uniform"])


if __name__ == "__main__":
    unittest.main()
