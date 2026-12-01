#!/usr/bin/env bash
# Diagnostic only: temperature 0 on every voice (NOT a production setting).
cd "$(dirname "$0")/.."
until grep -q HIDONE data-hi.log 2>/dev/null; do sleep 5; done
for v in mr_female hi_female en_female en_male mr_male hi_male; do
  ../../.venv/bin/python tools/gen_voice.py data/t0-$v 2 0 $v >> data-t0.log 2>&1
done; echo T0DONE >> data-t0.log
