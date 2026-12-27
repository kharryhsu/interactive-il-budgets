#!/usr/bin/env python3
"""Check that the recorder films every observation without changing what the policy sees. No simulator,
torch, GPU or ffmpeg: runs on the Mac.

    python3 intervention/tests/test_record_video.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film import film, film_past_success  # noqa: E402


class FakeCamera:
    def __init__(self, **kw):
        self.__dict__.update(kw)
        self.entity = SimpleNamespace(pose=None)
        self.entity.set_pose = lambda pose: setattr(self.entity, "pose", pose)
        self.entity.get_pose = lambda: self.entity.pose
        self.taken = 0

    def take_picture(self):
        self.taken += 1

    def get_picture(self, name):
        assert name == "Color"
        return np.full((self.height, self.width, 4), self.taken / 10)


class FakeEnv:
    def __init__(self):
        head = FakeCamera(width=320, height=240, fovy=0.6, near=0.1, far=100)
        head.entity.set_pose("head pose")
        self.cameras = SimpleNamespace(static_camera_name=["front", "head_camera"], static_camera_list=[None, head])
        self.added, self.renders = [], 0
        self.scene = SimpleNamespace(add_camera=self._add)

    def _add(self, **kw):
        self.added.append(FakeCamera(**kw))
        return self.added[-1]

    def _update_render(self):
        self.renders += 1

    def get_obs(self):
        self._update_render()
        return {"obs": self.renders}


def test_films_each_observation_from_the_head_view() -> None:
    env, frames = FakeEnv(), []
    film(env, frames.append, width=8, height=6)
    assert not env.added, "the scene does not exist before the first observation"
    observations = [env.get_obs() for _ in range(3)]
    assert len(env.added) == 1 and len(frames) == 3
    camera = env.added[0]
    assert (camera.width, camera.height, camera.fovy, camera.near, camera.far) == (8, 6, 0.6, 0.1, 100)
    assert camera.entity.pose == "head pose"
    assert frames[0].shape == (6, 8, 3) and frames[0].dtype == np.uint8
    assert [int(f[0, 0, 0]) for f in frames] == [25, 51, 76]
    assert all(set(o) == {"obs"} for o in observations), "the policy's observation is unchanged"


class FakeRollout:
    """Upstream's take_action: it stops acting, and latches eval_success, once check_success() holds."""

    def __init__(self, solved_at):
        self.eval_success, self.take_action_cnt, self.solved_at, self.full_actions = False, 0, solved_at, 0

    def check_success(self):
        return self.take_action_cnt >= self.solved_at

    def take_action(self, action, action_type="qpos"):
        if self.eval_success:
            return
        self.take_action_cnt += 1
        if self.check_success():
            self.eval_success = True
            return
        self.full_actions += 1

    def run(self, limit=10):
        while not (self.eval_success or self.take_action_cnt >= limit):
            self.take_action(None)


def test_keeps_acting_after_success() -> None:
    env = FakeRollout(solved_at=3)
    success_step = film_past_success(env, 4)
    env.run()
    assert success_step() == 3
    assert env.take_action_cnt == 7 and env.eval_success
    assert env.full_actions == 6, "the actions after success run in full, not cut off by the latched success"


def test_success_counts_when_the_step_limit_ends_the_tail() -> None:
    env = FakeRollout(solved_at=9)
    success_step = film_past_success(env, 4)
    env.run()
    assert env.take_action_cnt == 10 and success_step() == 9


def test_no_tail_and_no_success_change_nothing() -> None:
    env = FakeRollout(solved_at=3)
    success_step = film_past_success(env, 0)
    env.run()
    assert env.take_action_cnt == 3 and success_step() == 3
    env = FakeRollout(solved_at=99)
    success_step = film_past_success(env, 4)
    env.run()
    assert env.take_action_cnt == 10 and success_step() is None and not env.eval_success


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"ok {name}")
