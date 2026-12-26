# Research Poster (`RPL_group16.pdf`)

Data-driven **A0 portrait (`841 x 1189 mm`)** poster pipeline for NTU CSIE 115-1 *Robot Perception and Learning* (Group 16).

## Directory Layout
```
poster/
├── RPL_group16.pdf    # Final compiled A0 portrait submission PDF
├── preview.png         # Full-page 100 DPI PNG preview
├── build.sh            # One-command rebuild script
├── data/
│   └── results.json    # Single source of truth for numbers and header metadata
├── assets/             # Head-camera frames from our own logged episodes
├── exports/            # Drag-and-drop standalone assets (for Figma, Canva, PowerPoint)
│   ├── svg/            # Outlined vector SVGs (no missing font issues)
│   └── png/            # 300 DPI PNGs
├── src/
│   ├── tex/            # poster.tex & fig_pipeline.tex
│   └── scripts/        # Data sync, figure plotting, table generation, asset export
└── .build/             # Hidden intermediate build cache (aux, log, intermediate PDFs/TeX)
```

## Quick Rebuild
```bash
bash poster/build.sh
```

## Updating Before Submission (Dec 28)

1. **Set Authors (and Optional Logo):** Edit `meta` in `poster/data/results.json`:
   - `"authors"` (Group 16 / `RPL_group16.pdf` is already set).
   - Optional `"logo_path"` (relative to `poster/`, e.g., `"assets/ntu_logo.png"`).
2. **Results:** `data/results.json` is filled from the raw logs (`rollouts.jsonl`, `cuts.csv`); a result
   not there yet is `null` and is drawn as "result pending". Don't run `sync_from_logs.py`: it reads
   field names our logs don't have and would write 0/100.
