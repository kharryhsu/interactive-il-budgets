#!/usr/bin/env python3
"""Check on a small made-up clip that the label switches exactly at the handover. Needs ffmpeg and
Pillow, no simulator, torch or GPU: runs on the Mac.

    python3 intervention/tests/test_label_video.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from label_video import ACT, EXPERT, label  # noqa: E402

W, H, FRAMES = 320, 240, 10


def corner_colours(takeover_frame) -> list[tuple]:
    """The border pixel's colour in each frame of a labelled white clip."""
    with tempfile.TemporaryDirectory() as tmp:
        raw, out = Path(tmp, "clip.mp4"), Path(tmp, "out", "clip.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"color=white:s={W}x{H}:r=30",
                        "-frames:v", str(FRAMES), "-pix_fmt", "yuv420p", str(raw)], check=True)
        raw.with_suffix(".json").write_text(json.dumps({"takeover_frame": takeover_frame, "video_frames": FRAMES}))
        label(raw, out)
        data = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(out), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                              check=True, capture_output=True).stdout
        size = W * H * 3
        assert len(data) == FRAMES * size, "no frame is added or dropped"
        at = 3 * (W * (H // 2) + 1)
        return [tuple(data[i * size + at:i * size + at + 3]) for i in range(FRAMES)]


def near(a, b) -> bool:
    return max(abs(x - y) for x, y in zip(a, b)) < 40


def rgb(colour: str) -> tuple:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def test_border_starts_at_the_handover_frame() -> None:
    colours = corner_colours(takeover_frame=4)
    assert all(near(c, (255, 255, 255)) for c in colours[:4]), colours
    assert all(near(c, rgb(EXPERT[1])) for c in colours[4:]), colours


def test_no_takeover_never_shows_the_expert() -> None:
    assert all(near(c, (255, 255, 255)) for c in corner_colours(takeover_frame=None))
    assert ACT[0] != EXPERT[0]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print(f"ok {name}")
