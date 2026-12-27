"""The tasks' stage-aware experts, one module per task, loaded by task name.

Each defines `takeover(env) -> None`: finish the task from env's current state. The takeover hook
(intervention/takeover.py) calls it when a gate fires, and the episode core from the initial state (expert
check, frozen lists, more demos). It runs only the stages the state has not met yet, from the earliest
unmet one, through `env.move(...)`, and leaves `env.plan_success` as the planner set it.

It must not:
- move unrecorded (`save_freq=None`, resets, a gripper release first): every expert frame counts in the
  budget (docs/DECISIONS.md#control-units);
- write files, count frames or stop itself: the hook does that;
- catch the hook's `ExpertStop` with `except:` or `except BaseException`: it would run past `step_lim`.
"""
