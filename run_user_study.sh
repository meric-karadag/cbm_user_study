#!/usr/bin/env bash
# run_user_study.sh – Run the user study app
# Usage: bash run_user_study.sh [path/to/cbm1_outputs.jsonl] [path/to/cbm2_outputs.jsonl]

set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
cd "$REPO"

# Default paths relative to the cbm_user_study directory
CBM1_OUTPUTS="${1:- ./CBM_outputs/CUB_DNCBM_outputs.jsonl}"
CBM2_OUTPUTS="${2:- ./CBM_outputs/CUB_LFCBM_outputs.jsonl}"

# Add current directory to PYTHONPATH so cbm_eval and user_study can be found
export PYTHONPATH="$PYTHONPATH:$(pwd)"

echo "Starting CBM User Study..."
echo "CBM 1: $CBM1_OUTPUTS"
echo "CBM 2: $CBM2_OUTPUTS"

python3 -m user_study.app \
    --cbm1 "$CBM1_OUTPUTS" \
    --cbm2 "$CBM2_OUTPUTS" \
    --image_root ./datasets/test \
    --output_file ./eval_outputs/user_study/cub_user_eval.jsonl \
    --port 5002