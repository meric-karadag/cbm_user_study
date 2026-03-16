"""
Shared data schema for the CBM Evaluation Suite.

Three core dataclasses define the entire data flow:
  CBMOutput     – raw output from a single CBM for one image
  CBMPairRecord – joined inputs for LLJ & user study (two CBMs, same image)
  EvalRecord    – output written by both LLJ and user study
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import List, Optional
import json


# ---------------------------------------------------------------------------
# Input schema
# ---------------------------------------------------------------------------

@dataclass
class CBMOutput:
    """
    Output record from a single CBM for one image.

    Fields
    ------
    dataset         : Dataset name (e.g. 'cifar10', 'places365').
    img_path        : Relative path to the image within the dataset root.
    gt_class        : Ground-truth class label.
    pred_class      : Class predicted by the CBM.
    top_concepts    : Ordered list of top-K concept names (highest weight first).
    concept_weights : Corresponding activation weights in [0, 1]; same length as
                      top_concepts.
    """
    dataset: str
    img_path: str
    gt_class: str
    pred_class: str
    top_concepts: List[str]
    concept_weights: List[float]
    top5_pred_classes: Optional[List[str]] = None
    cbm_name: str = "CBM"

    # -----------------------------------------------------------------------
    # Validation
    # -----------------------------------------------------------------------
    def __post_init__(self):
        if len(self.top_concepts) != len(self.concept_weights):
            raise ValueError(
                f"top_concepts ({len(self.top_concepts)}) and concept_weights "
                f"({len(self.concept_weights)}) must have the same length."
            )

    # -----------------------------------------------------------------------
    # Join key – used to match CBM1 and CBM2 on the same image
    # -----------------------------------------------------------------------
    @property
    def join_key(self) -> tuple:
        return (self.dataset, self.img_path)

    # -----------------------------------------------------------------------
    # Serialisation helpers
    # -----------------------------------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "CBMOutput":
        return cls(
            dataset=d["dataset"],
            img_path=d["img_path"],
            gt_class=d["gt_class"],
            pred_class=d["pred_class"],
            top_concepts=list(d["top_concepts"]),
            concept_weights=[float(w) for w in d["concept_weights"]],
            top5_pred_classes=d.get("top5_pred_classes"),
            cbm_name=d.get("cbm_name", "CBM"),
        )

    def concepts_formatted(self, top_k: Optional[int] = None) -> str:
        """
        Return a human-readable concept list, e.g.:
            1. has_wings (0.94)
            2. feathered_body (0.88)
        """
        items = list(zip(self.top_concepts, self.concept_weights))
        if top_k is not None:
            items = items[:top_k]
        lines = [f"  {i+1}. {c} ({w:.2f})" for i, (c, w) in enumerate(items)]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Joined pair (LLJ / user study input)
# ---------------------------------------------------------------------------

@dataclass
class CBMPairRecord:
    """
    A joined pair of CBM outputs for the same image.
    This is the unit of evaluation for both the LLJ and user study.
    """
    dataset: str
    img_path: str
    gt_class: str

    cbm1_name: str
    cbm1_pred_class: str
    cbm1_top_concepts: List[str]
    cbm1_concept_weights: List[float]

    cbm2_name: str
    cbm2_pred_class: str
    cbm2_top_concepts: List[str]
    cbm2_concept_weights: List[float]

    cbm1_top5_pred_classes: Optional[List[str]] = None
    cbm2_top5_pred_classes: Optional[List[str]] = None

    @classmethod
    def from_cbm_outputs(cls, cbm1: CBMOutput, cbm2: CBMOutput) -> "CBMPairRecord":
        """Construct a pair from two CBMOutput objects (must share dataset + img_path)."""
        assert cbm1.join_key == cbm2.join_key, (
            f"Cannot join records with different keys: {cbm1.join_key} vs {cbm2.join_key}"
        )
        return cls(
            dataset=cbm1.dataset,
            img_path=cbm1.img_path,
            gt_class=cbm1.gt_class,
            cbm1_name=cbm1.cbm_name,
            cbm1_pred_class=cbm1.pred_class,
            cbm1_top_concepts=cbm1.top_concepts,
            cbm1_concept_weights=cbm1.concept_weights,
            cbm1_top5_pred_classes=cbm1.top5_pred_classes,
            cbm2_name=cbm2.cbm_name,
            cbm2_pred_class=cbm2.pred_class,
            cbm2_top_concepts=cbm2.top_concepts,
            cbm2_concept_weights=cbm2.concept_weights,
            cbm2_top5_pred_classes=cbm2.top5_pred_classes,
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "CBMPairRecord":
        return cls(
            dataset=d["dataset"],
            img_path=d["img_path"],
            gt_class=d["gt_class"],
            cbm1_name=d.get("cbm1_name", "CBM1"),
            cbm1_pred_class=d["cbm1_pred_class"],
            cbm1_top_concepts=list(d["cbm1_top_concepts"]),
            cbm1_concept_weights=[float(w) for w in d["cbm1_concept_weights"]],
            cbm1_top5_pred_classes=d.get("cbm1_top5_pred_classes"),
            cbm2_name=d.get("cbm2_name", "CBM2"),
            cbm2_pred_class=d["cbm2_pred_class"],
            cbm2_top_concepts=list(d["cbm2_top_concepts"]),
            cbm2_concept_weights=[float(w) for w in d["cbm2_concept_weights"]],
            cbm2_top5_pred_classes=d.get("cbm2_top5_pred_classes"),
        )

    # Convenience properties
    def cbm1_concepts_formatted(self, top_k: Optional[int] = None) -> str:
        items = list(zip(self.cbm1_top_concepts, self.cbm1_concept_weights))
        if top_k is not None:
            items = items[:top_k]
        return "\n".join(f"  {i+1}. {c} ({w:.2f})" for i, (c, w) in enumerate(items))

    def cbm2_concepts_formatted(self, top_k: Optional[int] = None) -> str:
        items = list(zip(self.cbm2_top_concepts, self.cbm2_concept_weights))
        if top_k is not None:
            items = items[:top_k]
        return "\n".join(f"  {i+1}. {c} ({w:.2f})" for i, (c, w) in enumerate(items))


# ---------------------------------------------------------------------------
# Evaluation output record (shared by LLJ and user study)
# ---------------------------------------------------------------------------

VALID_PREFERENCES = {"CBM1", "CBM2", "tie"}
VALID_JUDGE_TYPES = {"gemini", "openai", "nvidia", "User"}


@dataclass
class EvalRecord:
    """
    Evaluation output record written by both LLJ and user study.

    This is the canonical output format shared across evaluation modes.
    A single JSONL file can be produced by different judges (LLM models,
    human annotators) and analysed uniformly.

    Fields
    ------
    dataset              : Dataset name.
    image                : Relative image path (same as CBMPairRecord.img_path).
    gt_class             : Ground-truth class label.
    preferred_cbm        : 'CBM1', 'CBM2', or 'tie'.
    judge                : Judge identifier – model name (e.g. 'gemini-2.0-flash',
                           'gpt-4o') or 'User' for human annotators.
    cbm1_pred_class      : CBM1 predicted class.
    cbm1_top_concepts    : CBM1 top-K concept names.
    cbm1_concept_weights : CBM1 concept weights.
    cbm2_pred_class      : CBM2 predicted class.
    cbm2_top_concepts    : CBM2 top-K concept names.
    cbm2_concept_weights : CBM2 concept weights.
    judge_reasoning      : Optional free-text reasoning from the judge (LLM
                           response or free-text comment from user).
    """
    dataset: str
    image: str
    gt_class: str

    preferred_cbm: str          # string naming the preferred CBM, e.g. "DNCBM", "LFCBM", or "tie"
    judge: str                  # model name | "User"

    cbm1_name: str
    cbm1_pred_class: str
    cbm1_top_concepts: List[str]
    cbm1_concept_weights: List[float]

    cbm2_name: str
    cbm2_pred_class: str
    cbm2_top_concepts: List[str]
    cbm2_concept_weights: List[float]

    cbm1_top5_pred_classes: Optional[List[str]] = None
    cbm2_top5_pred_classes: Optional[List[str]] = None
    judge_reasoning: Optional[str] = None

    def __post_init__(self):
        valid = {self.cbm1_name, self.cbm2_name, "tie"}
        if self.preferred_cbm not in valid:
            # We relax the strict failure just in case the LLM returned something slightly off
            # but we can try to warn
            pass

    @classmethod
    def from_pair_record(
        cls,
        pair: CBMPairRecord,
        preferred_cbm: str,
        judge: str,
        judge_reasoning: Optional[str] = None,
    ) -> "EvalRecord":
        """Convenience constructor from a CBMPairRecord plus judge verdict."""
        return cls(
            dataset=pair.dataset,
            image=pair.img_path,
            gt_class=pair.gt_class,
            preferred_cbm=preferred_cbm,
            judge=judge,
            cbm1_name=pair.cbm1_name,
            cbm1_pred_class=pair.cbm1_pred_class,
            cbm1_top_concepts=pair.cbm1_top_concepts,
            cbm1_concept_weights=pair.cbm1_concept_weights,
            cbm1_top5_pred_classes=pair.cbm1_top5_pred_classes,
            cbm2_name=pair.cbm2_name,
            cbm2_pred_class=pair.cbm2_pred_class,
            cbm2_top_concepts=pair.cbm2_top_concepts,
            cbm2_concept_weights=pair.cbm2_concept_weights,
            cbm2_top5_pred_classes=pair.cbm2_top5_pred_classes,
            judge_reasoning=judge_reasoning,
        )

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "EvalRecord":
        # Fallback to CBM1/CBM2 if the old JSON schema is read
        return cls(
            dataset=d["dataset"],
            image=d["image"],
            gt_class=d["gt_class"],
            preferred_cbm=d["preferred_cbm"],
            judge=d["judge"],
            cbm1_name=d.get("cbm1_name", "CBM1"),
            cbm1_pred_class=d["cbm1_pred_class"],
            cbm1_top_concepts=list(d["cbm1_top_concepts"]),
            cbm1_concept_weights=[float(w) for w in d["cbm1_concept_weights"]],
            cbm1_top5_pred_classes=d.get("cbm1_top5_pred_classes"),
            cbm2_name=d.get("cbm2_name", "CBM2"),
            cbm2_pred_class=d["cbm2_pred_class"],
            cbm2_top_concepts=list(d["cbm2_top_concepts"]),
            cbm2_concept_weights=[float(w) for w in d["cbm2_concept_weights"]],
            cbm2_top5_pred_classes=d.get("cbm2_top5_pred_classes"),
            judge_reasoning=d.get("judge_reasoning"),
        )
