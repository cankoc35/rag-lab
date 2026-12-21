#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || $1 != --call-api ]]; then
    printf 'Usage: bash scripts/run_evaluation_200_medium_repeats.sh --call-api\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."

for repeat in 1 2; do
    printf '\nStarting full medium repeat %s/2 (800 attempts).\n' "$repeat"
    bash scripts/run_evaluation_200_medium.sh --call-api
    printf 'Finished full medium repeat %s/2.\n' "$repeat"
done
