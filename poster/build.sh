#!/usr/bin/env bash
# Rebuild the poster into poster/.build/. The submitted PDF, docs/RPL_group16.pdf, is not touched.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p .build/figures .build/tables

python3 src/scripts/verify_data.py data/results.json
python3 src/scripts/make_figures.py
python3 src/scripts/generate_tables.py
for _ in 1 2; do  # the second pass resolves the layout
  xelatex -interaction=nonstopmode -halt-on-error -output-directory=.build src/tex/poster.tex > .build/build.log
done

OUT=".build/$(python3 -c 'import json; print(json.load(open("data/results.json"))["meta"]["output_filename"])')"
cp .build/poster.pdf "$OUT"
echo "Built poster/$OUT"
