#!/usr/bin/env bash
# Diagnostic only: dose-response of voice spread vs sampling temperature.
cd "$(dirname "$0")/.."
for t in 0.5 0.3; do for v in hi_female en_male mr_female; do
  ../../.venv/bin/python tools/gen_voice.py data/t$t-$v 3 $t $v >> data-temp.log 2>&1
done; done; echo TEMPDONE >> data-temp.log
