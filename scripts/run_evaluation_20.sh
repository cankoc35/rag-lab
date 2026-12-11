#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/run_evaluation_20.sh --call-api\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
dataset=data/evaluation/dev/expanded_questions_v1_8.json
questions=(
    P81 P84 P87 P90 P92 P93 P96 P100  # PostgreSQL
    P102 P105 P106 P110 P113          # Atlas
    P37 P47 P78                     # PostgreSQL and Atlas
    P123 P126 P127 P129              # Insufficient evidence
)

question_args=()
for question_id in "${questions[@]}"; do
    question_args+=(--question-id "$question_id")
done

export PYTHONPATH=src:.
export PYTHONUNBUFFERED=1
exec uv run --offline --locked --no-project --env-file .env --python 3.11 \
    scripts/run_evaluation.py "$dataset" "${question_args[@]}" --call-api
