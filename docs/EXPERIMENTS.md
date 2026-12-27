# Experiments

Record of the method comparison: the results, the seeds, and each task's runs with their commands. Why
it is designed this way: `docs/DECISIONS.md`. An earlier pilot is archived on the `pilot` branch; no
models or data from it are reused here.

## Results

Successes on the same 100 test scenes per task. Reproduce every number and interval from the logs in git:

```bash
python intervention/analyse.py place_burger_fries
python intervention/analyse.py click_bell
```

| Task, unit (level) | Base | Uniform | Disagreement | Risk | More demos |
|---|---|---|---|---|---|
| `place_burger_fries`, frames (4818) | 55 | 60 | 70 | 71 | 65 |
| `place_burger_fries`, takeovers (28) | 55 | 70 | 70 | 77 | n/a |
| `place_burger_fries`, rollouts (45) | 55 | 71 | 64 | 73 | n/a |
| `click_bell`, frames (1542) | 71 | 84 | 90 | 99 | 95 |

- **Does the unit matter?** The gap between disagreement and uniform changes by 17 points between equal
  frames (+10) and equal rollouts (-7): 95% interval 5 to 30, p = 0.008. It is the only one of nine such
  changes whose interval excludes zero, and p is about 0.07 after Bonferroni over the nine: evidence, not
  proof.
- Risk has the highest rate of the three under every unit, but most of its leads are within the intervals.
- **Limits:** one collection and one training run per model, so the intervals cover the choice of test
  scenes only. `click_bell` was run at the frame unit only.

## Seed ranges

The same on every task (`docs/DECISIONS.md#rollout-sets`, `#determinism`). Never mix ranges. The
eval argument `seed = k` starts episodes at 100000 x (1 + k).

| Seeds | `seed` arg | Use |
|---|---|---|
| below 100000 | n/a | base demos (downloaded, or recollected by the task owner) |
| 100000 and up | 0 | test list, frozen: `intervention/seed_lists/<task>_test.txt` |
| 200000 and up | 1 | task selection: screening rollouts and the expert takeover test |
| 300000 and up | 2 | set A (base ACT, expert check on) |
| 400000 and up | 3 | set T (base ACT, expert check on) |
| 500000 and up | 4 | collection list, frozen: `intervention/seed_lists/<task>_collection.txt` |

Each frozen list holds the candidate seeds the expert solved in two separate
checks, one seed per line, in run order; evals and collection run on them with the expert check off.

## Tasks

One section per task, `## <task>`, with each step's commands, machine, git commit and outcome, in the
order of `docs/ARCHITECTURE.md`, "Workflow per task". Steps whose command was not kept say so.

## click_bell

- **Owner / machine:** harry, meow1 (training on meow3)
- **Git commit:** `234c709` (`dev-harry`)
- **Step 1 screening** (seeds `200000-200049`, `demo_clean`,
  pilot ACT 18750 steps on 50 downloaded demos):
  - Command: `bash scripts/eval_policy.sh multitask
    --config /tmp/screen_click_bell.yml --policy-name ACT
    --ckpt-name demo_clean-click_bell-aloha_agilex-joint-0
    --env-cfg-type arx_x5 --policy-conda-env act
    --eval-env-conda-env RoboTwin --action-type joint
    --task-config demo_clean --seed 1 --test-num 50`
  - Outcome: **35/50 = 70.0%** (50/50 expert check pass,
    2404 s on meow1 GPU 5).
- **Step 2 stage-aware expert**
  (`intervention/experts/click_bell.py`):
  - Mid-episode takeover test (seeds `200000-200029`,
    random `t` in `[25, 120]`, meow1 GPU 4):
    30 episodes (`12` ACT success before `t`, `18` handovers,
    handover `xy` offset `1.0-5.1 cm`, `dz` `8.2-11.9 cm`):
    **plan_ok 18/18, recovery 18/18 (100%)**,
    including **6/6** for late handovers (`t >= 60`).
  - Base-demo check (seeds `0-9` from initial state, meow1
    GPU 3): **10/10** (`plan_ok=True, success=True`). Step-0
    moves match `play_once`, so we keep the 50 downloaded
    `demo_clean` demos (`L_demo = 77.1`, min `74`, max `86`,
    frame budget `F = 20 * L_demo = 1542`).
- **Step 3 base model** (trained on meow3 GPU 1, `act-rocm`):
  - Checkpoint id: `demo_clean-click_bell-aloha_agilex-joint-0`
  - Synced `policy_last.ckpt` + `dataset_stats.pkl` to meow1.

  ```bash
  # Data prep (meow3, act-rocm)
  cd XPolicyLab/policy/ACT
  bash process_data.sh demo_clean click_bell aloha_agilex joint

  # Train (meow3, act-rocm)
  cd /tmp2/b13902061/wt/harry
  CUDA_VISIBLE_DEVICES=1 python intervention/train_act.py demo_clean click_bell aloha_agilex joint --steps 18750
  ```

- **Step 4 frozen seed lists and sets A/T**
  (commit `dbaa763`, `demo_clean-click_bell-aloha_agilex-joint-0`):
  - Test list (meow1 GPU 5): **200/201** kept -> `intervention/seed_lists/click_bell_test.txt`.
  - Collection list (meow1 GPU 0): **400/400** kept -> `intervention/seed_lists/click_bell_collection.txt`.
  - Set A (meow1 GPU 5, seeds `300000+`): **81/100** succeeded, `0` skipped; synced `runs/click_bell/A` to meow3.
  - Set T (meow1 GPU 0, seeds `400000+`): **69/100** succeeded, `0` skipped, `L_ACT = 52.0`; synced `runs/click_bell/T` to meow3.

  ```bash
  CKPT=demo_clean-click_bell-aloha_agilex-joint-0

  # Frozen seed lists (meow1, RoboTwin env)
  CUDA_VISIBLE_DEVICES=5 python intervention/build_seed_lists.py click_bell test
  CUDA_VISIBLE_DEVICES=0 python intervention/build_seed_lists.py click_bell collection

  # Set A: server (meow1 GPU 5, act env), then client (RoboTwin env)
  CUDA_VISIBLE_DEVICES=5 python intervention/policy_server.py RoboTwin click_bell $CKPT arx_x5 joint 2 18091
  CUDA_VISIBLE_DEVICES=5 python intervention/run_rollouts.py click_bell A $CKPT --port 18091 --rollouts 100

  # Set T: server (meow1 GPU 0, act env), then client (RoboTwin env)
  CUDA_VISIBLE_DEVICES=0 python intervention/policy_server.py RoboTwin click_bell $CKPT arx_x5 joint 3 18092
  CUDA_VISIBLE_DEVICES=0 python intervention/run_rollouts.py click_bell T $CKPT --port 18092 --rollouts 100
  ```

- **Disagreement gate's threshold** (sweep on T, meow3, CPU only, commit `ffcaecc`;
  writes `runs/click_bell/sweep/`):
  - **$\theta = 1.05$, $K = 20$** (rounded from 1.04975; the same rollouts fire on T and A).
  - T: fires on 29/31 failures and 1/69 successes. A, not used to choose it: 16/19 and 0/81.

  ```bash
  python intervention/sweep_thresholds.py click_bell --l_demo 77.1
  ```

- **Risk gate's model and threshold** (trained on A, swept on T; meow3, CPU only, commit `720423e`;
  writes `runs/click_bell/risk_model/` and `runs/click_bell/sweep/`):
  - Model: L2 weight 0.3. Held-out on A, the AUC between rollouts at the same step is 0.88-0.91 from
    step 0 to 50. Timer check: mean $p$ on successes goes from 0.16 (step 0) to 0.22 (step 50), far
    below $\theta$.
  - **$\theta = 0.51$, $K = 19$** (rounded from 0.5057; the same rollouts fire on T).
  - T: fires on 30/31 failures and 3/69 successes, on 27 of the 30 at step 18, the earliest that
    $K = 19$ allows: the model mostly recognises hard starting scenes.

  ```bash
  python intervention/risk_model.py click_bell
  python intervention/sweep_thresholds.py click_bell --l_demo 77.1
  ```

- **Step 5 collection**
  (meow1, commit `e167281`, `risk` at `47af971`, base checkpoint `demo_clean-click_bell-aloha_agilex-joint-0`, target $F = 1542$ frames; synced every `runs/click_bell/collect_*` to meow3):
  - `moredemos` (meow1 GPU 0, no server): `1595` frames, `26` takeovers, `26` rollouts, `0` failed corrections, `0` seeds skipped.
  - `uniform` (meow1 GPU 3, `L_ACT = 52`): `1552` frames, `35` takeovers, `38` rollouts, `0` failed corrections, `0` seeds skipped.
  - `disagreement` (meow1 GPU 3, $\theta = 1.05, K = 20$): `1566` frames, `42` takeovers, `200` rollouts, `0` failed corrections, `0` seeds skipped.
  - `risk` ($\theta = 0.51, K = 19$): `1548` frames, `41` takeovers, `126` rollouts, `0` failed corrections, `0` seeds skipped.
    A queue script ran it on whichever GPU was free and stopped at any renderer error, so that no seed was skipped.

  ```bash
  CKPT=demo_clean-click_bell-aloha_agilex-joint-0

  # moredemos (meow1 GPU 0, RoboTwin env, no policy server)
  CUDA_VISIBLE_DEVICES=0 python intervention/collect.py click_bell --method moredemos --frames 1542

  # uniform and disagreement: server (meow1 GPU 3, act env), then client (RoboTwin env)
  CUDA_VISIBLE_DEVICES=3 python intervention/policy_server.py RoboTwin click_bell $CKPT arx_x5 joint 4 18093
  CUDA_VISIBLE_DEVICES=3 python intervention/collect.py click_bell --method uniform --checkpoint $CKPT --port 18093 --l_act 52 --frames 1542
  CUDA_VISIBLE_DEVICES=3 python intervention/collect.py click_bell --method disagreement --checkpoint $CKPT --port 18093 --theta 1.05 --K 20 --frames 1542

  # risk: the server also runs the risk model
  python intervention/policy_server.py RoboTwin click_bell $CKPT arx_x5 joint 4 $PORT --risk_model runs/click_bell/risk_model/model.pt
  python intervention/collect.py click_bell --method risk --checkpoint $CKPT --port $PORT --theta 0.51 --K 19 --frames 1542
  ```

- **Step 6 cuts (`frames` unit)** (meow3, `act-rocm`, CPU only, commit `e167281`; writes `runs/click_bell/cuts.csv` and `data/cut_<method>_frames/click_bell/`):
  - `cut_moredemos_frames`: `26` rollouts, `26` takeovers (`0` failed), `1542` frames (`0` failed).
  - `cut_uniform_frames`: `38` rollouts, `35` takeovers (`0` failed), `1542` frames (`0` failed).
  - `cut_disagreement_frames`: `200` rollouts, `42` takeovers (`0` failed), `1542` frames (`0` failed).
  - `cut_risk_frames`: `126` rollouts, `41` takeovers (`0` failed), `1542` frames (`0` failed).

  ```bash
  python intervention/cut_budget.py click_bell frames --methods moredemos uniform disagreement  # then risk
  ```

- **Step 7 training (`frames` unit)** (meow3 GPU 1, `act-rocm`, commit `e167281`, shared recipe `18750` steps; synced `policy_last.ckpt` + `dataset_stats.pkl` to meow1):
  - `cut_moredemos_frames-click_bell-aloha_agilex-joint-0`: `76` episodes (`5397` frames), final loss `0.0519`.
  - `cut_uniform_frames-click_bell-aloha_agilex-joint-0`: `85` episodes (`5397` frames), final loss `0.0497`.
  - `cut_disagreement_frames-click_bell-aloha_agilex-joint-0`: `92` episodes (`5397` frames), final loss `0.0499`.
  - `cut_risk_frames-click_bell-aloha_agilex-joint-0`: `91` episodes (`5397` frames), last logged loss `0.0486`.

  ```bash
  for DS in cut_moredemos_frames cut_uniform_frames cut_disagreement_frames cut_risk_frames; do
    (cd XPolicyLab/policy/ACT && bash process_data.sh $DS click_bell aloha_agilex joint)
    CUDA_VISIBLE_DEVICES=1 python intervention/train_act.py $DS click_bell aloha_agilex joint --steps 18750
  done
  ```

- **Step 8 eval (`frames` unit + base)** (meow1, commit `e167281`, `risk` at `47af971`, first 100 seeds of `intervention/seed_lists/click_bell_test.txt`, `0` skipped):

  | Checkpoint | Success | vs base (`fixed` / `broke`) |
  |---|---|---|
  | `demo_clean-click_bell-aloha_agilex-joint-0` (base) | **71/100 (71.0%)** | - |
  | `cut_uniform_frames-click_bell-aloha_agilex-joint-0` | **84/100 (84.0%)** | +13 (`22` fixed, `9` broke) |
  | `cut_disagreement_frames-click_bell-aloha_agilex-joint-0` | **90/100 (90.0%)** | +19 (`26` fixed, `7` broke) |
  | `cut_risk_frames-click_bell-aloha_agilex-joint-0` | **99/100 (99.0%)** | +28 (`29` fixed, `1` broke) |
  | `cut_moredemos_frames-click_bell-aloha_agilex-joint-0` (ref) | **95/100 (95.0%)** | +24 (`24` fixed, `0` broke) |

  ```bash
  # Per DS in demo_clean cut_moredemos_frames cut_uniform_frames cut_disagreement_frames cut_risk_frames:
  CKPT=${DS}-click_bell-aloha_agilex-joint-0
  # Server (meow1 GPU 0, act env), then client (RoboTwin env)
  CUDA_VISIBLE_DEVICES=0 python intervention/policy_server.py RoboTwin click_bell $CKPT arx_x5 joint 0 18095
  CUDA_VISIBLE_DEVICES=0 python intervention/run_rollouts.py click_bell eval $CKPT --port 18095 --rollouts 100
  ```

## place_burger_fries

- **Owner / machine:** jimmy, meow2 (training on meow3, evals on a local RTX 4060)
- **Step 1 screening** (seeds `200000-200050`, `demo_clean`, a screening checkpoint trained for 18750 steps on
  the 50 downloaded demos): **31/50 = 62.0%**.

  ```bash
  # Train (meow3, act-rocm)
  CUDA_VISIBLE_DEVICES=1 python intervention/train_act.py demo_clean place_burger_fries aloha_agilex joint --steps 18750

  # Eval (meow2): server, then client
  bash setup_eval_policy_server.sh RoboTwin place_burger_fries demo_clean-place_burger_fries-aloha_agilex-joint-0 aloha_agilex joint 1 3 act 18765
  bash setup_eval_env_client.sh RoboTwin place_burger_fries demo_clean-place_burger_fries-aloha_agilex-joint-0 aloha_agilex joint 1 3 RoboTwin "ckpt_name=demo_clean-place_burger_fries-aloha_agilex-joint-0,action_type=joint,test_num=50" 18765 localhost
  ```

- **Step 2 stage-aware expert** (`intervention/experts/place_burger_fries.py`, before the grip fix below):
  - Mid-episode takeover test (meow2, handover at step 60, 120 or 200): 15 handovers, all planned,
    **recovery 14/15 (93.3%)**: 7/8 with nothing placed, 3/3 with one object placed, 4/4 with both. The test
    script and per-episode results are only on the `dev-jimmy` branch.
  - Base-demo check (meow2, seeds `0-9` from the initial state): **10/10**. Step-0 moves match `play_once`, so
    the 50 downloaded demos stay (`L_demo = 240.92`, min `238`, max `243`; $F = 20\,L_{\text{demo}}$, `4818`).
- **Step 3 base model** (meow3, 2026-12-24, after the screening checkpoint): checkpoint id
  `demo_clean-place_burger_fries-aloha_agilex-joint-0`. Its commit and training record were not saved.
- **Step 4 frozen seed lists and sets A/T** (meow2; the seed-list commands were not kept):
  - Test list: 200 of 207 candidates kept. Collection list: 381 of 400 kept.
  - Set A (seeds `300000+`, commits `9437bb9`, `f38ac3c`, `9a1a513`): **63/100** succeeded, 1 seed failed the
    expert check. The risk model trained on 99 of them (36 failures, 63 successes).
  - Set T (seeds `400000+`, commit `9437bb9`): **59/100** succeeded, 1 seed failed the expert check,
    `L_ACT = 226`.
- **Gates' thresholds** (sweep on T, meow3 and meow2, CPU only):
  - Disagreement: **$\theta = 0.5214294791221619$, $K = 20$**; fires on 40/41 failures and 7/59 successes.
  - Risk: **$\theta = 0.8124696612358093$, $K = 2$**; fires on 40/41 failures and 1/59 successes. Model: L2
    weight 0.01.
  - The risk model narrowly failed its timer check: mean $p$ on successes rises from 0.21 at step 0 to 0.35
    at step 6, against an allowed rise of 0.1. It was accepted, since 0.35 is far below $\theta$.

  ```bash
  python intervention/risk_model.py place_burger_fries
  python intervention/sweep_thresholds.py place_burger_fries --l_demo 240.92
  ```

- **Step 5 collection** (commit `9a1a513`; 10 rows redone at `47af971`, see the grip bug below). Every log
  runs past the largest level cut from it:

  | Method | Rollouts | Takeovers (failed) | Frames |
  |---|---|---|---|
  | `uniform` | 46 | 45 (2) | 7382 |
  | `disagreement` | 60 | 30 (2) | 4914 |
  | `risk` | 64 | 28 (2) | 6089 |
  | `moredemos` | 23 | 23 (0) | 5015 |

  Limit: `disagreement` skipped collection seeds 500001, 500003, 500005 and 500006 on a renderer error
  ("cannot create buffer") and used later ones, so its scenes differ slightly from the other methods'.

  ```bash
  # A queue script ran these on whichever GPU was free. risk's server also gets
  # --risk_model runs/place_burger_fries/risk_model/model.pt; moredemos needs no server.
  CKPT=demo_clean-place_burger_fries-aloha_agilex-joint-0
  python intervention/policy_server.py RoboTwin place_burger_fries $CKPT aloha_agilex joint 4 $PORT
  python intervention/collect.py place_burger_fries --method uniform --checkpoint $CKPT --port $PORT --l_act 226 --frames 4818
  python intervention/collect.py place_burger_fries --method disagreement --checkpoint $CKPT --port $PORT --theta 0.5214294791221619 --K 20 --frames 4818
  python intervention/collect.py place_burger_fries --method risk --checkpoint $CKPT --port $PORT --theta 0.8124696612358093 --K 2 --frames 4818
  python intervention/collect.py place_burger_fries --method moredemos --frames 4818
  # Rerun with --takeovers 28 or --rollouts 45 to extend a log to those levels.
  ```

- **Steps 6-8 cuts, training and eval.** Cut and trained on meow3 (training commit `b43bfc6`, shared recipe).
  Evaluated on one machine, a local RTX 4060, on the first 100 seeds of the test list, none skipped. The eval
  logs name commit `3c85519`, which is not on GitHub; the eval commands were not kept.

  | Dataset | Rollouts | Takeovers (failed) | Frames | Training episodes (frames) | Success | vs base (fixed / broke) |
  |---|---|---|---|---|---|---|
  | `demo_clean` (base) | - | - | - | 50 (12046) | **55** | - |
  | `cut_uniform_frames` | 32 | 31 (2) | 4818 | 79 (16631) | **60** | 17 / 12 |
  | `cut_disagreement_frames` | 60 | 30 (2) | 4818 | 78 (16864) | **70** | 18 / 3 |
  | `cut_risk_frames` | 55 | 23 (2) | 4818 | 71 (16807) | **71** | 21 / 5 |
  | `cut_moredemos_frames` | 23 | 23 (0) | 4818 | 73 (16864) | **65** | 20 / 10 |
  | `cut_uniform_takeovers` | 29 | 28 (1) | 4322 | 77 (16368) | **70** | 21 / 6 |
  | `cut_disagreement_takeovers` | 58 | 28 (2) | 4581 | 76 (16627) | **70** | 20 / 5 |
  | `cut_risk_takeovers` | 64 | 28 (2) | 6089 | 76 (18078) | **77** | 25 / 3 |
  | `cut_uniform_rollouts` | 45 | 44 (2) | 7037 | 92 (18850) | **71** | 24 / 8 |
  | `cut_disagreement_rollouts` | 45 | 21 (2) | 3439 | 69 (15485) | **64** | 14 / 5 |
  | `cut_risk_rollouts` | 45 | 20 (2) | 4264 | 68 (16253) | **73** | 24 / 6 |

  `cut_risk_frames` trained before the expert fix below, on 15673 frames, scored 73.

  ```bash
  for UNIT in frames takeovers rollouts; do python intervention/cut_budget.py place_burger_fries $UNIT; done
  # Then process_data.sh and train_act.py per dataset, as for click_bell.
  ```

- **Expert grip bug and the redone rollouts** (2026-12-26):
  - **The bug:** the expert took a gripper closed beside an object for one holding it, skipped the grasp and
    carried nothing to the tray. 10 of the 15 failed takeovers in the original collections hit it, 8 of them the
    risk gate's.
  - **The fix** (`47af971`): after the 8 cm lift, grasp again if the object rose less than 4 cm. A missed grasp
    costs about 14 frames of empty lift, and these frames are in the corrections.
  - **Tested** by replaying 16 logged takeovers on collection seeds, not on the task-selection block as
    `docs/DECISIONS.md#expert-quality` asks: held or missed was told apart correctly in all 16.
  - **Every failed takeover in the original collections** (commit `9a1a513`, meow2). More demos had none:

    | Seed | Method | Trigger step | Cause of the failure | Redone |
    |---|---|---|---|---|
    | 500002 | risk | 79 | grip bug | success, 259 frames |
    | 500005 | risk | 78 | grip bug | success, 261 frames |
    | 500007 | risk | 77 | grip bug; ACT had also tipped the burger on its side | failed again: no plan, 36 frames |
    | 500019 | risk | 73 | grip bug | success, 249 frames |
    | 500027 | risk | 78 | grip bug | success, 251 frames |
    | 500044 | risk | 72 | grip bug | success, 262 frames |
    | 500051 | risk | 85 | grip bug | success, 251 frames |
    | 500062 | risk | 79 | grip bug | success, 258 frames |
    | 500047 | uniform | 57 | grip bug | success, 302 frames |
    | 500048 | uniform | 55 | grip bug | success, 345 frames |
    | 500007 | uniform | 225 | ACT had turned the burger upside down: no plan | no |
    | 500007 | disagreement | 181 | ACT had turned the burger upside down: no plan | no |
    | 500011 | risk | 81 | ACT had knocked the burger off the table: no plan | no |
    | 500011 | disagreement | 195 | ACT had knocked the burger off the table: no plan | no |
    | 500032 | uniform | 174 | burger thrown on release (below) | no |

  - **Not fixed, burger off the table or upside down:** the expert has no plan from these states. They are
    real failures of the takeover, so they stay in the logs.
  - **Not fixed, burger thrown on release:** as the fingers let go, the burger sometimes shoots up. The likely
    cause is a contact error in the physics engine: in a CPU-only replay of the release, it reported a finger
    13-15 mm inside the burger one 4 ms step after the two were just touching. Contacts were not logged in the
    real runs, which show the same timing. In the uniform and risk recordings and the replays it happened only
    with burger model 2 (6 of 17 releases), on meow1 and meow2. Changing the physics or the release would make
    new data differ from the old.
  - **Redone** on meow1, once per row, with the original settings, and each result stands. Only these 10 rows
    changed: their `commit` is `47af971`. The original logs are in
    `runs/place_burger_fries/before_expert_fix_2026-12-26/` on meow1, meow2 and meow3.
  - **Outcome:** 9 of the 10 succeeded. Seeds, trigger steps and ACT's own steps equal the original runs. Failed
    takeovers: risk 9 -> 2, uniform 4 -> 2.
  - **Effect on the cuts:** the takeover level stays 28; the rollout level goes from 46 to 45. The risk frame cut
    now has 4761 correction frames to train on, was 3627, so its model was retrained and evaluated again. The uniform cuts
    at 4818 frames and at 28 takeovers and every disagreement cut at those levels are unchanged.
