#!/usr/bin/env bash
cd "$(dirname "$0")"
VOICES="hi_female" ./run_lock.sh 60
VOICES="en_male mr_female hi_male mr_male" ./run_lock.sh 36
echo MOREDONE >> ../data-more.log
