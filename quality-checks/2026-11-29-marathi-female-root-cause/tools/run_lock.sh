#!/usr/bin/env bash
# usage: run_lock.sh FRAMES   one voice at a time, one request at a time, only while idle
cd "$(dirname "$0")/.."
for v in ${VOICES:-hi_female en_male mr_female hi_male mr_male en_female}; do
  ../../.venv/bin/python tools/gen_voice.py data/lock$1-$v 6 default $v $1 >> data-lock$1.log 2>&1
done; echo LOCKDONE >> data-lock$1.log
