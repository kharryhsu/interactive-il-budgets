"""Film a rollout from a high-resolution copy of the head camera, for videos people watch. Import only."""
from __future__ import annotations

from typing import Any, Callable

import numpy as np


def film(env: Any, write: Callable[[np.ndarray], None], width: int, height: int) -> None:
    """Pass one RGB picture to write() per env.get_obs(). Good for one rollout: the camera belongs to
    its scene.

    ACT reads one observation per action and the expert takes one per recorded frame, so the
    video runs at one rate through a takeover. The policy's own cameras are untouched.
    """
    get_obs, camera = env.get_obs, None

    def filmed():
        nonlocal camera
        obs = get_obs()
        if camera is None:
            head = env.cameras.static_camera_list[env.cameras.static_camera_name.index("head_camera")]
            camera = env.scene.add_camera(name="film_camera", width=width, height=height, fovy=head.fovy,
                                          near=head.near, far=head.far)
            camera.entity.set_pose(head.entity.get_pose())
            env._update_render()  # the new camera is not in the render scene yet
        camera.take_picture()
        write((camera.get_picture("Color")[..., :3] * 255).clip(0, 255).astype(np.uint8))
        return obs

    env.get_obs = filmed


def film_past_success(env: Any, steps: int) -> Callable[[], int | None]:
    """Let the policy act `steps` more times after the task succeeds. Good for one rollout.

    The simulator counts a success at first contact, so a clip that stops there can look unfinished.
    Returns a function that gives the step of the success, or None.
    """
    take_action, solved_at = env.take_action, None

    def acted(*args, **kwargs):
        nonlocal solved_at
        take_action(*args, **kwargs)
        if solved_at is None and env.eval_success:
            solved_at = env.take_action_cnt
            env.check_success = lambda: False  # a latched success would cut every later action short
        if solved_at is not None:
            env.eval_success = env.take_action_cnt - solved_at >= steps

    env.take_action = acted
    return lambda: solved_at
