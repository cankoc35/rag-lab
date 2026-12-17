#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/run_router_v7_200.sh --call-api\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PYTHONPATH=src:.
export PYTHONUNBUFFERED=1
printf 'Starting 200 questions with evidence-aware Router v7, Enhanced 0.6B and Agentic 4B.\n'
exec uv run --offline --locked --no-project --env-file .env --python 3.11 \
    scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
    --compare-routers v7-evidence-aware --enhanced-reranker 0.6b --call-api
