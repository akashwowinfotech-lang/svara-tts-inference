#!/usr/bin/env bash
# One voice at a time, one request at a time, only while the service is idle.
cd "$(dirname "$0")/.."
PY=../../.venv/bin/python
until [[ -f data/default/sentences.json ]]; do sleep 5; done   # first run finished
for v in hi_female hi_male en_female en_male mr_male; do
  $PY tools/gen_voice.py data/sent-$v 6 default $v >> data-all.log 2>&1
done
echo ALLDONE >> data-all.log
