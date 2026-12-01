#!/usr/bin/env bash
cd "$(dirname "$0")/.."
export VOICES=mr_female
for k in 4 8; do ../../.venv/bin/python tools/mr_paragraphs.py data/mrpara-k$k 5 $k >> mrpara-k$k.log 2>&1; done
echo KDONE >> mrpara-k8.log
