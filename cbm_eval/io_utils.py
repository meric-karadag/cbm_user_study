"""
I/O utilities for the CBM Evaluation Suite.

Provides load/join/save helpers that are used identically by
the LLJ runner and the user study web app.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from cbm_eval.schema import CBMOutput, CBMPairRecord, EvalRecord


# ---------------------------------------------------------------------------
# Loading CBM outputs
# ---------------------------------------------------------------------------

def load_cbm_outputs(filepath: str | Path, cbm_name: Optional[str] = None) -> List[CBMOutput]:
    """
    Load CBM output records from a JSONL file.

    Each line must contain the fields required by CBMOutput:
        dataset, img_path, gt_class, pred_class, top_concepts, concept_weights

    Parameters
    ----------
    filepath : str or Path
        Path to the CBM output JSONL file.
    cbm_name : str, optional
        Name of the CBM. If provided, overrides any existing name in the dataset.

    Returns
    -------
    list[CBMOutput]
        Parsed records in file order.
    """
    records: List[CBMOutput] = []
    filepath = Path(filepath)

    with open(filepath, "r") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
                if cbm_name is not None:
                    d["cbm_name"] = cbm_name
                records.append(CBMOutput.from_dict(d))
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                print(f"Warning: Skipping line {line_no} in {filepath}: {e}")

    return records


# ---------------------------------------------------------------------------
# Joining two CBM output lists
# ---------------------------------------------------------------------------

def join_cbm_outputs(
    cbm1_records: List[CBMOutput],
    cbm2_records: List[CBMOutput],
    *,
    top_k: Optional[int] = None,
) -> List[CBMPairRecord]:
    """
    Join CBM1 and CBM2 outputs on (dataset, img_path).

    Only images present in BOTH lists are included in the output.
    Within each CBMOutput, concepts are optionally truncated to ``top_k``
    before pairing (preserving the original list if top_k is None).

    Parameters
    ----------
    cbm1_records : list[CBMOutput]
        Records from CBM1.
    cbm2_records : list[CBMOutput]
        Records from CBM2.
    top_k : int, optional
        If provided, truncate concept lists to this length before pairing.

    Returns
    -------
    list[CBMPairRecord]
        Paired records, ordered by CBM1's file order.
    """
    def _truncate(record: CBMOutput, k: Optional[int]) -> CBMOutput:
        if k is None or k >= len(record.top_concepts):
            return record
        return CBMOutput(
            dataset=record.dataset,
            img_path=record.img_path,
            gt_class=record.gt_class,
            pred_class=record.pred_class,
            top_concepts=record.top_concepts[:k],
            concept_weights=record.concept_weights[:k],
        )

    # Build lookup map for CBM2
    cbm2_map: Dict[Tuple[str, str], CBMOutput] = {
        r.join_key: r for r in cbm2_records
    }

    pairs: List[CBMPairRecord] = []
    missing = 0

    for r1 in cbm1_records:
        r2 = cbm2_map.get(r1.join_key)
        if r2 is None:
            missing += 1
            continue
        pairs.append(
            CBMPairRecord.from_cbm_outputs(
                _truncate(r1, top_k),
                _truncate(r2, top_k),
            )
        )

    if missing:
        print(
            f"Warning: {missing} CBM1 record(s) had no matching CBM2 entry "
            f"and were skipped."
        )

    print(
        f"Joined {len(pairs)} image pair(s) "
        f"(CBM1={len(cbm1_records)}, CBM2={len(cbm2_records)})."
    )
    return pairs


# ---------------------------------------------------------------------------
# Saving / loading EvalRecords
# ---------------------------------------------------------------------------

def save_eval_record(filepath: str | Path, record: EvalRecord) -> None:
    """
    Append a single EvalRecord as a JSON line to a JSONL file.

    The file is created if it does not exist.
    A flush is performed after each write for safe incremental output.

    Parameters
    ----------
    filepath : str or Path
        Destination JSONL file.
    record : EvalRecord
        The evaluation result to persist.
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, "a") as f:
        f.write(json.dumps(record.to_dict()) + "\n")
        f.flush()


def load_eval_records(filepath: str | Path) -> List[EvalRecord]:
    """
    Load EvalRecord entries from a JSONL file.

    Parameters
    ----------
    filepath : str or Path
        Path to the evaluation output JSONL file.

    Returns
    -------
    list[EvalRecord]
        Parsed records in file order.
    """
    records: List[EvalRecord] = []
    filepath = Path(filepath)

    if not filepath.exists():
        return records

    with open(filepath, "r") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
                records.append(EvalRecord.from_dict(d))
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                print(f"Warning: Skipping line {line_no} in {filepath}: {e}")

    return records


# ---------------------------------------------------------------------------
# Resume helpers
# ---------------------------------------------------------------------------

def load_completed_keys(filepath: str | Path) -> set:
    """
    Return the set of (dataset, image) tuples already written to an output file.

    Used by the LLJ runner to skip already-processed pairs when resuming.

    Parameters
    ----------
    filepath : str or Path
        Path to an existing evaluation output JSONL file.

    Returns
    -------
    set of (str, str)
        (dataset, image) pairs that are already present in the file.
    """
    completed: set = set()
    filepath = Path(filepath)

    if not filepath.exists():
        return completed

    for record in load_eval_records(filepath):
        completed.add((record.dataset, record.image))

    return completed
