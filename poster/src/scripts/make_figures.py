#!/usr/bin/env python3
"""Generate 1:1 physical-scale vector PDF/SVG/PNG figures for the A0 portrait poster.

Strict color discipline:
- The 5 method colors are reserved exclusively for the 5 methods.
- Budget units use purple; everything else uses neutral navy/slate tones.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "results.json"
BUILD_FIG_DIR = ROOT / ".build" / "figures"
SVG_DIR = ROOT / "exports" / "svg"
PNG_DIR = ROOT / "exports" / "png"

MM_TO_IN = 1.0 / 25.4

# Exclusive method colors + neutral structural tones (zero cross-concept color reuse)
COLORS = {
    "navy": "#13294B",
    "slate": "#334155",
    "ink": "#111827",
    "muted": "#526071",
    "grid": "#E5EAF0",
    "spine": "#94A3B8",
    # 5 exclusive method colors
    "base": "#64748B",
    "moredemos": "#1F8A70",
    "uniform": "#D48806",
    "disagreement": "#2B5EA7",
    "risk": "#C0392B",
    "unit": "#5B4B8A",
}

METHODS = ["uniform", "disagreement", "risk"]
NAMES = {
    "base": "Base policy",
    "moredemos": "Additional demos",
    "uniform": "Random",
    "disagreement": "Disagreement",
    "risk": "Failure prediction",
}
TASKS = ["click_bell", "place_burger_fries"]


def setup_mpl() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Noto Sans", "DejaVu Sans", "Liberation Sans"],
            "mathtext.fontset": "dejavusans",
            "axes.edgecolor": COLORS["spine"],
            "axes.linewidth": 1.15,
            "xtick.color": COLORS["ink"],
            "ytick.color": COLORS["ink"],
            "text.color": COLORS["ink"],
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "path",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def save_figure(fig: plt.Figure, stem: str) -> None:
    """Save figure as PDF (LaTeX .build), outlined SVG (Figma/Canva), and 300 DPI PNG."""
    pdf_out = BUILD_FIG_DIR / f"{stem}.pdf"
    svg_out = SVG_DIR / f"{stem}.svg"
    png_out = PNG_DIR / f"{stem}.png"
    fig.savefig(pdf_out)
    fig.savefig(svg_out)
    fig.savefig(png_out, dpi=300)
    plt.close(fig)
    print(f"[OK] Wrote {stem} (.pdf, .svg, 300-DPI .png)")


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Return (lower_err, upper_err) in percentage points for 95% Wilson CI."""
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    lo = max(0.0, center - half) * 100.0
    hi = min(1.0, center + half) * 100.0
    pct = p * 100.0
    return pct - lo, hi - pct


def new_figure(width_mm: float, height_mm: float, ncols: int, **margins) -> tuple[plt.Figure, list]:
    fig, axes = plt.subplots(1, ncols, figsize=(width_mm * MM_TO_IN, height_mm * MM_TO_IN), squeeze=False)
    fig.subplots_adjust(**margins)
    return fig, list(axes[0])


def success_axis(ax: plt.Axes, show_labels: bool) -> None:
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "25", "50", "75", "100%"] if show_labels else [])
    ax.tick_params(axis="both", length=0, labelsize=26)
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, linewidth=1.4, color=COLORS["grid"])
    ax.spines[["top", "right", "left"]].set_visible(False)


def success_bar(ax: plt.Axes, x: float, rec: dict | None, method: str, fontsize: float) -> None:
    if rec is None:
        ax.bar(x, 50, width=0.76, facecolor="none", edgecolor=COLORS[method], linestyle="--", linewidth=2.5, zorder=3)
        ax.text(x, 25, "result\npending", ha="center", va="center", fontsize=fontsize * 0.55, color=COLORS["muted"])
        return
    val = rec["success"]
    lo, hi = wilson_ci(val, rec["n"])
    ax.bar(x, val, width=0.76, color=COLORS[method], zorder=3)
    ax.errorbar(x, val, yerr=[[lo], [hi]], fmt="none", ecolor=COLORS["ink"], elinewidth=3, capsize=9, capthick=3, zorder=4)
    ax.text(x, val / 2, str(val), ha="center", va="center", fontsize=fontsize, fontweight="bold", color="white", zorder=5)


def make_main_result(data: dict) -> None:
    """Success per budget unit, with what each method actually used of all three units below."""
    task = data["tasks"]["place_burger_fries"]
    cuts = task["cuts"]
    base = task["eval"]["base"]["success"]
    units = [("frames", "Expert frames"), ("takeovers", "Takeovers"), ("rollouts", "Rollouts")]
    fig, axes = new_figure(784, 335, 3, left=0.128, right=0.93, top=0.918, bottom=0.285, wspace=0.07)
    for i, (ax, (unit, name)) in enumerate(zip(axes, units)):
        success_axis(ax, i == 0)
        ax.axhline(base, color=COLORS["base"], linestyle=(0, (5, 3)), linewidth=3.5, zorder=6)
        level = next(iter(cuts[unit].values()))["level"]
        ax.text(0.5, 1.115, f"Equal {name.lower()} ({level:,})", transform=ax.transAxes, ha="center", va="top", fontsize=38, fontweight="bold", color=COLORS["navy"])
        for x, m in enumerate(METHODS):
            success_bar(ax, x, task["eval"][unit][m], m, 50)
            ax.text(x, -4, NAMES[m].replace(" ", "\n"), ha="center", va="top", fontsize=30, fontweight="bold", color=COLORS[m], linespacing=1.0)
            for row, (used, _) in enumerate(units):
                cut = cuts[unit].get(m)
                fixed = used == unit
                ax.text(x, -26.5 - 8 * row, f"{cut[used]:,}" if cut else "\u2013", ha="center", va="center", fontsize=30,
                        fontweight="bold" if fixed else "normal", color=COLORS["unit"] if fixed else COLORS["ink"])
        ax.set_xlim(-0.55, 2.55)
        ax.set_xticks([])
    for row, (_, name) in enumerate(units):
        axes[0].text(-0.82, -26.5 - 8 * row, name, ha="right", va="center", fontsize=27, fontweight="bold", color=COLORS["unit"])
    axes[-1].text(2.62, base, f"Base\npolicy\n{base}", fontsize=27, fontweight="bold", color=COLORS["base"], va="center", ha="left", linespacing=1.1)
    axes[0].set_ylabel("Success rate", fontsize=31, fontweight="bold", labelpad=10)
    save_figure(fig, "fig_main_result")


def make_vs_demos(data: dict) -> None:
    """Base policy, additional demos and the takeover methods at equal expert frames, on both tasks."""
    fig, axes = new_figure(784, 168, 2, left=0.052, right=0.998, top=0.89, bottom=0.185, wspace=0.05)
    for ax, key in zip(axes, TASKS):
        ev = data["tasks"][key]["eval"]
        recs = {"base": ev["base"], **ev["frames"]}
        shown = ["base", "moredemos"] + METHODS
        success_axis(ax, ax is axes[0])
        for x, m in enumerate(shown):
            success_bar(ax, x, recs[m], m, 40)
            ax.text(x, -4, NAMES[m].replace(" ", "\n"), ha="center", va="top", fontsize=26, fontweight="bold", color=COLORS[m], linespacing=1.0)
        ax.set_xlim(-0.5, len(shown) - 0.5)
        ax.set_xticks([])
        level = next(iter(data["tasks"][key]["cuts"]["frames"].values()))["level"]
        ax.set_title(f"{key} ({level:,} expert frames)", fontsize=31, fontweight="bold", color=COLORS["navy"], pad=12, loc="left")
    save_figure(fig, "fig_vs_demos")


def main() -> None:
    for d in (BUILD_FIG_DIR, SVG_DIR, PNG_DIR):
        d.mkdir(parents=True, exist_ok=True)
    setup_mpl()
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    make_main_result(data)
    make_vs_demos(data)


if __name__ == "__main__":
    main()
