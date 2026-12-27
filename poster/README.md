# Poster source

Source of the A0 poster. The submitted PDF is `docs/RPL_group16.pdf`.

| Path | Holds |
|---|---|
| `data/results.json` | the numbers and the header (title, authors, QR link) |
| `assets/` | camera frames from our own episodes |
| `src/tex/` | the poster and its diagrams |
| `src/scripts/` | figure, tables, data sync and checks |

**Build.** Needs XeLaTeX, the Noto Sans and DejaVu fonts, and Python with matplotlib. Writes
`poster/.build/RPL_group16.pdf`, not the submitted PDF:

```bash
bash poster/build.sh
```

**Refresh the numbers** of one task from its eval logs and the budget cutter's counts table. That table
(`runs/<task>/cuts.csv`) is not in git, so run this where the study data is:

```bash
python3 poster/src/scripts/sync_from_logs.py --task place_burger_fries \
  --eval-dir eval_result/place_burger_fries --cuts-csv runs/place_burger_fries/cuts.csv
```
