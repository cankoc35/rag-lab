#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/recover_evaluation_200_v10.sh --call-api [comparison.json]\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PYTHONPATH=src:.
export PYTHONUNBUFFERED=1
source_run=${2:-outputs/evaluation/evaluation-20261218T133017043069Z/comparison.json}
exec uv run --offline --locked --no-project --env-file .env --python 3.11 \
    scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
    --compare-routers v10-all --enhanced-reranker 0.6b --recover-from "$source_run" --call-api
