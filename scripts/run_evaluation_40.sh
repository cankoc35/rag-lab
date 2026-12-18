#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/run_evaluation_40.sh --call-api\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PYTHONPATH=src:.
export PYTHONUNBUFFERED=1
questions=()
# Original 29 Router failure cases, followed by 11 regression and control cases.
for id in P04 P09 P21 P58 P67 P68 P69 P83 P84 P89 P94 P102 P106 P111 P115 P120 P121 P125 P127 \
          N004 N014 N023 N031 N038 N049 N058 N070 N071 N074 \
          N047 N068 N055 N034 N076 P01 P07 N009 N028 P19 P30; do
    questions+=(--question-id "$id")
done
printf 'Starting 40 questions across Simple, Enhanced, Agentic and Router v9 (160 attempts).\n'
exec uv run --offline --locked --no-project --env-file .env --python 3.11 \
    scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
    --compare-routers v9-all "${questions[@]}" --call-api
