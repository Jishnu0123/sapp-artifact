#!/usr/bin/env bash
# Fetch the five DBC files used in RQ1 from OpenDBC at the pinned commit.
# The same files are already included in dbc/opendbc/; this script is only
# needed to check them against upstream.
set -euo pipefail
COMMIT=f95568e03cc5de650b7935c18ac56ee347caaae2
FILES="toyota_prius_2010_pt.dbc acura_ilx_2016_nidec.dbc hyundai_2015_ccan.dbc ford_fusion_2018_pt.dbc vw_mqb.dbc"
rm -rf opendbc && mkdir opendbc && cd opendbc
git init -q
git remote add origin https://github.com/commaai/opendbc.git
git fetch -q --depth 1 --filter=blob:none origin "$COMMIT"
for f in $FILES; do git checkout -q FETCH_HEAD -- "opendbc/dbc/$f"; done
cd ..
for f in $FILES; do
  if cmp -s "opendbc/opendbc/dbc/$f" "dbc/opendbc/$f"; then echo "same  $f"; else echo "DIFF  $f"; fi
done
echo "Run the analysis on the fetched copy with:"
echo "  PYTHONPATH=. python scripts/dbc_analysis.py --dbc-dir opendbc/opendbc/dbc --csv dbc_layouts.csv"
