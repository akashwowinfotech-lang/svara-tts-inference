#!/usr/bin/env bash
cd "$(dirname "$0")/.."
for v in hi_female hi_male; do ../../.venv/bin/python tools/gen_voice.py data/sent-$v 6 default $v >> data-hi.log 2>&1; done; echo HIDONE >> data-hi.log
