#!/usr/bin/env python3
"""Label record_video.py's clips with who is in control: "ACT policy", then "Expert" and a border.

Needs ffmpeg and Pillow, no GPU:
    python3 intervention/label_video.py <clip.mp4> ... --out <folder> [--font <file.ttf>]
Each clip needs its .json next to it. Writes <folder>/<clip>.mp4; the originals stay as they are.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ACT, EXPERT = ("ACT policy", "#13294B"), ("Expert", "#B45309")


def draw(path: Path, size: tuple[int, int], text: str, colour: str, border: bool, font_file: str | None) -> None:
    """A transparent picture with the tag, sized for a clip of `size`."""
    width, height = size
    unit = height / 720
    font = (ImageFont.truetype(font_file, round(40 * unit)) if font_file
            else ImageFont.load_default(round(40 * unit)))
    image = Image.new("RGBA", size)
    pen = ImageDraw.Draw(image)
    if border:
        pen.rectangle((0, 0, width - 1, height - 1), outline=colour, width=max(3, round(12 * unit)))
    left, top, pad = 28 * unit, 28 * unit, 20 * unit
    pen.rounded_rectangle((left, top, left + 2 * pad + pen.textlength(text, font=font), top + 68 * unit),
                          12 * unit, fill=colour)
    pen.text((left + pad, top + 34 * unit), text, font=font, fill="white", anchor="lm")
    image.save(path)


def label(clip: Path, out: Path, font_file: str | None = None) -> None:
    record = json.loads(clip.with_suffix(".json").read_text())
    handover = record["takeover_frame"]
    if handover is None:
        handover = record["video_frames"]
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                           "-of", "csv=p=0", str(clip)], check=True, capture_output=True, text=True).stdout
    width, height = map(int, size.strip().split(","))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        act, expert = Path(tmp, "act.png"), Path(tmp, "expert.png")
        draw(act, (width, height), *ACT, False, font_file)
        draw(expert, (width, height), *EXPERT, True, font_file)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-i", str(act), "-i", str(expert),
             "-filter_complex", f"[0][1]overlay=enable='lt(n,{handover})'[a];[a][2]overlay=enable='gte(n,{handover})'",
             "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("clips", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", help="a font file; default: Pillow's own font")
    args = parser.parse_args()
    for clip in args.clips:
        out = args.out / clip.name
        if out.resolve() == clip.resolve():
            parser.error("--out is the clips' own folder: the originals would be overwritten")
        label(clip, out, args.font)
        print(out)


if __name__ == "__main__":
    main()
