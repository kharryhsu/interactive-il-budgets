#!/usr/bin/env python3
"""Generate the poster's LaTeX macros from poster/data/results.json into poster/.build/tables/."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "results.json"
TAB_DIR = ROOT / ".build" / "tables"

def tex_escape(s: str) -> str:
    return (
        s.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("#", "\\#")
        .replace("_", "\\_")
    )


def write_poster_vars(data: dict) -> None:
    meta = data["meta"]
    logo_macro = (
        f"\\newcommand{{\\PosterLogoPath}}{{{meta['logo_path']}}}"
        if meta.get("logo_path")
        else "\\newcommand{\\PosterLogoPath}{}"
    )
    content = "\n".join(
        [
            "% Auto-generated from poster/data/results.json (do not edit manually)",
            f"\\newcommand{{\\PosterGroupId}}{{{tex_escape(meta['group_id'])}}}",
            f"\\newcommand{{\\PosterTitle}}{{{tex_escape(meta['title']).replace('? ', '?\\\\')}}}",
            f"\\newcommand{{\\PosterAuthors}}{{{tex_escape(meta['authors'])}}}",
            f"\\newcommand{{\\PosterAffiliation}}{{{tex_escape(meta['affiliation'])}}}",
            f"\\newcommand{{\\PosterCourse}}{{{tex_escape(meta['course'])}}}",
            f"\\newcommand{{\\PosterQrUrl}}{{{meta['qr_url']}}}",
            f"\\newcommand{{\\PosterQrLabel}}{{{tex_escape(meta['qr_label'])}}}",
            logo_macro,
        ]
    ) + "\n"
    (TAB_DIR / "poster_vars.tex").write_text(content, encoding="utf-8")


def main() -> None:
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    write_poster_vars(data)
    print(f"[OK] Generated LaTeX macros in {TAB_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
