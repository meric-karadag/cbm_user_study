"""
cbm_eval – CBM Explanation Evaluation Suite
============================================
Shared package for both the LLM-as-a-Judge (LLJ) and user study suites.

Public API
----------
from cbm_eval.schema   import CBMOutput, CBMPairRecord, EvalRecord
from cbm_eval.io_utils import load_cbm_outputs, join_cbm_outputs, save_eval_record, load_eval_records
from cbm_eval.config   import DATASET_IMAGE_ROOTS, OUTPUTS_ROOT, TOP_K
"""

from cbm_eval.schema import CBMOutput, CBMPairRecord, EvalRecord
from cbm_eval.io_utils import (
    load_cbm_outputs,
    join_cbm_outputs,
    save_eval_record,
    load_eval_records,
)
from cbm_eval.config import DATASET_IMAGE_ROOTS, OUTPUTS_ROOT, TOP_K

__all__ = [
    # Schema
    "CBMOutput",
    "CBMPairRecord",
    "EvalRecord",
    # I/O
    "load_cbm_outputs",
    "join_cbm_outputs",
    "save_eval_record",
    "load_eval_records",
    # Config
    "DATASET_IMAGE_ROOTS",
    "OUTPUTS_ROOT",
    "TOP_K",
]
