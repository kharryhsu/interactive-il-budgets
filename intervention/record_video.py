#!/usr/bin/env python3
"""Film one rollout: a policy alone, or with a method's gate and the expert's takeover.

Start intervention/policy_server.py for the checkpoint, then from the repo root in the RoboTwin env:
    python intervention/record_video.py <task> <seed> <checkpoint> <out.mp4> --port <port> \\
        [--method disagreement|risk --theta <theta> --K <K> | --method uniform --l_act <L_ACT>] [--after_success <steps>]

Writes <out.mp4> and <out.json> (outcome, and the video frame at which the expert took over).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from collect import make_trigger
from episodes import git_commit, open_sim
from film import film, film_past_success


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("task")
    parser.add_argument("seed", type=int)
    parser.add_argument("checkpoint", help="the folder the policy server loaded, for the record")
    parser.add_argument("out", type=Path)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--method", choices=("uniform", "disagreement", "risk"))
    parser.add_argument("--theta", type=float)
    parser.add_argument("--K", type=int)
    parser.add_argument("--l_act", type=float)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--after_success", type=int, default=0, help="steps the policy keeps acting after it succeeds")
    args = parser.parse_args()
    needed = {None: (), "uniform": ("l_act",)}.get(args.method, ("theta", "K"))
    if any(getattr(args, name) is None for name in needed):
        parser.error(f"--method {args.method} needs {' and '.join('--' + name for name in needed)}")

    settings = {"method": args.method, "theta": args.theta, "K": args.K, "L_ACT": args.l_act}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sim = open_sim(args.task, args.host, args.port)
    encoder = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
         "-video_size", f"{args.width}x{args.height}", "-framerate", str(args.fps), "-i", "-",
         "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.out)],
        stdin=subprocess.PIPE)
    frames = 0

    def write(picture) -> None:
        nonlocal frames
        encoder.stdin.write(picture.tobytes())
        frames += 1

    film(sim.env, write, args.width, args.height)
    success_step = film_past_success(sim.env, args.after_success)
    takeover_frame = None
    try:
        act = sim.run_act(args.seed, make_trigger(settings, args.seed) if args.method else None)
        steps, end = act.steps, act.end
        if success_step() is not None:
            steps, end = success_step(), "success"
        if end == "stopped":
            takeover_frame = frames
            with tempfile.TemporaryDirectory() as scratch:  # the correction itself is not kept
                end = sim.run_takeover(Path(scratch), 0).stop_cause
    finally:
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"ffmpeg failed on {args.out}")
    record = {"task": args.task, "seed": args.seed, "checkpoint": args.checkpoint, **settings,
              "outcome": "success" if end == "success" else "fail", "stop_cause": end, "steps_act": steps,
              "takeover_frame": takeover_frame, "video_frames": frames, "fps": args.fps,
              "after_success": args.after_success, "commit": git_commit()}
    args.out.with_suffix(".json").write_text(json.dumps(record, indent=1) + "\n")
    print(record)


if __name__ == "__main__":
    main()
