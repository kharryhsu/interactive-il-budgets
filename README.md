<h1 align="center">Does the Budget Unit Matter?</h1>

<p align="center">
Evaluating interactive imitation learning on ACT, in RoboTwin 2.0<br>
<a href="https://kharryhsu.github.io/interactive-il-budgets/">Project page, with videos</a> ·
<a href="docs/RPL_group16.pdf">Poster</a> ·
<a href="docs/EXPERIMENTS.md#results">Results</a>
</p>

A robot policy learned from demonstrations fails in states the demos never showed. In interactive
imitation learning an expert takes over and the policy is retrained on the corrections. Methods differ in
*when* they call the expert, and papers count the expert budget in different units.

We compare three methods under three budget units (expert frames, takeovers, rollouts), with ACT on two
RoboTwin 2.0 tasks, and ask whether the unit changes which method looks better. **We find evidence that it
can, on one task and short of proof:** the disagreement gate is ahead of random takeovers at equal expert
frames and behind at equal rollouts.

Course project of group 16, *Robot Perception and Learning*, National Taiwan University: Ratchanon Hsu,
Yu-An Li, Wen-Yen Chien, Jr-Shang Wang.

## Run it

Reproduce the reported numbers from the eval logs in this repo, with Python 3.10+ and nothing to install:

```bash
git clone https://github.com/kharryhsu/interactive-il-budgets.git
cd interactive-il-budgets
python3 intervention/analyse.py place_burger_fries
python3 intervention/analyse.py click_bell
```

To run the pipeline itself:

1. Get the pinned submodule: `git submodule update --init XPolicyLab`.
2. Install the simulator as in the
   [RoboTwin docs](https://robotwin-platform.github.io/doc/usage/robotwin-install.html). `scripts/_install.sh`
   moves the submodule to a newer commit, so repeat the first step afterwards.
3. Follow `docs/ARCHITECTURE.md`, "Workflow per task", with the commands in `docs/EXPERIMENTS.md`.

The simulator needs an NVIDIA GPU. The collected data and checkpoints are not in the repo.

## Docs

| Doc | Holds |
| --- | --- |
| `docs/ARCHITECTURE.md` | the study, its workflow and components, in plain terms; read first |
| `docs/DECISIONS.md` | why each design choice was made and which alternatives were rejected; cited as `#anchor` |
| `docs/EXPERIMENTS.md` | the results, seed ranges, and each task's commands and runs |
| `docs/index.html` | the project page, with its videos in `docs/media/` |
| `poster/README.md` | building the poster from source |

## Repo layout

Ours: this README, `docs/`, `intervention/`, `poster/` and `eval_result/`. Everything else is RoboTwin 2.0
(`ea8b211`), apart from a few lines in `.gitignore` and the pull request template, or the `XPolicyLab/` submodule (`6c6fb8e`), and is not
edited.

**Data.** Which machine runs what: `docs/ARCHITECTURE.md`, "Machines". Study data lives in each machine's main clone (`/tmp2/b13902061/ACT-learning-from-mistakes`), written
once and never edited; the other machine holds an rsync copy. Paths are from the repo root;
`<method>` is `disagreement`, `risk`, `uniform` or `moredemos`.

On the task's machine:

```
data/demo_clean/<task>/aloha_agilex/     base demos                                    made here
runs/<task>/A/, runs/<task>/T/           base-ACT rollout logs                         made here
runs/<task>/collect_<method>/            collection log + correction episodes          made here
runs/<task>/seed_list_<list>/            expert checks behind a frozen seed list       made here
runs/<task>/risk_model/                  risk model, used online in collection         from meow3
XPolicyLab/policy/ACT/checkpoints/<dataset>-<task>-aloha_agilex-joint-0/   policy_last.ckpt + dataset_stats.pkl only   from meow3
eval_result/<task>/<checkpoint>/         eval log, one row per episode; goes to git    made here
```

On meow3:

```
data/demo_clean/<task>/aloha_agilex/     base demos                                    from the task's machine
runs/<task>/A/, runs/<task>/T/           rollout logs                                  from the task's machine
runs/<task>/collect_<method>/            collection logs + corrections                 from the task's machine
runs/<task>/risk_model/                  risk model, trained on A                      made here
runs/<task>/sweep/                       both gates' threshold sweeps on T             made here
data/cut_<method>_<unit>/<task>/         training dataset + cut.json (moredemos: frames only)   made here
runs/<task>/cuts.csv                     frames, takeovers, rollouts and failures of every cut   made here
XPolicyLab/policy/ACT/processed_data/    converted datasets; deleted after training    made here
XPolicyLab/policy/ACT/checkpoints/<dataset>-<task>-aloha_agilex-joint-0/   every checkpoint + training records   made here
```

`<unit>` is `frames`, `takeovers` or `rollouts`. In git: the frozen seed lists
(`intervention/seed_lists/`), the eval logs (`eval_result/<task>/<checkpoint>/rollouts.jsonl`, added with
`git add -f`) and every value and result in `docs/EXPERIMENTS.md`.

## Credits and license

This is a fork of [RoboTwin 2.0](https://github.com/RoboTwin-Platform/RoboTwin) (Chen et al.,
[arXiv:2506.18088](https://arxiv.org/abs/2506.18088)); its own README, as of the version we build on, is
[here](https://github.com/RoboTwin-Platform/RoboTwin/blob/ea8b21121ebb3cd201ff5b3fe361944ac94eda3f/README.md).
The policy is ACT (Zhao et al., [arXiv:2304.13705](https://arxiv.org/abs/2304.13705)), run through
[XPolicyLab](https://github.com/XPolicyLab/XPolicyLab).

RoboTwin is under the MIT license, whose copyright notice stays in [LICENSE](LICENSE).
