#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/run_evaluation_30.sh --call-api\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PYTHONPATH=src:.
export PYTHONUNBUFFERED=1
printf 'Starting the 30-question evaluation across four policies. Loading pinned local resources...\n'
exec uv run --offline --locked --no-project --env-file .env --python 3.11 \
    scripts/run_evaluation.py data/evaluation/dev/workflow_pilot30_v1.json --call-api
