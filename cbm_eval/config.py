"""
Configuration for the CBM Evaluation Suite.

Edit DATASET_IMAGE_ROOTS to point to your local image folders once
datasets are downloaded. Dataset-specific image handlers are defined in
cbm_eval/data_handlers.py and will be fleshed out per dataset.
"""

from pathlib import Path
import os

# ---------------------------------------------------------------------------
# Root paths
# ---------------------------------------------------------------------------

# Root of the CBM_evals repository
PROJECT_ROOT = Path(__file__).parent.parent

# Where raw dataset images live (override per dataset below)
DATASETS_ROOT = PROJECT_ROOT / "datasets"

# Where evaluation outputs are written
OUTPUTS_ROOT = PROJECT_ROOT / "eval_outputs"

# Create output sub-directories for each evaluation mode
for _sub in ["llj", "user_study"]:
    (OUTPUTS_ROOT / _sub).mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Default evaluation settings
# ---------------------------------------------------------------------------

# Number of top concepts to include in prompts and display
TOP_K: int = 5

# ---------------------------------------------------------------------------
# Dataset image root paths (placeholder – update when datasets are available)
# ---------------------------------------------------------------------------

DATASET_IMAGE_ROOTS: dict = {
    # CIFAR-10: 10-class natural image classification
    "cifar10": DATASETS_ROOT / "cifar10",

    # CIFAR-100: 100-class natural image classification
    "cifar100": DATASETS_ROOT / "cifar100",

    # ImageNet: Large-scale 1000-class classification
    "imagenet": DATASETS_ROOT / "imagenet",

    # Places365: Scene recognition with 365 place categories
    "places365": DATASETS_ROOT / "places365",
}

# Human-readable dataset descriptions (used in prompts)
DATASET_DESCRIPTIONS: dict = {
    "cifar10":   "CIFAR-10 natural image (10 classes: airplane, automobile, bird, cat, deer, dog, frog, horse, ship, truck)",
    "cifar100":  "CIFAR-100 natural image (100 fine-grained classes across 20 superclasses)",
    "imagenet":  "ImageNet natural image (1000 object categories)",
    "places365": "Places365 scene image (365 indoor and outdoor scene categories)",
}

# ---------------------------------------------------------------------------
# Supported LLM judge models (re-uses llm_judge/models.py ModelFactory)
# ---------------------------------------------------------------------------

SUPPORTED_JUDGE_MODELS: dict = {
    "gemini": [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
    ],
    "openai": [
        "gpt-4o",
        "gpt-4o-mini",
        "gpt-4-turbo",
    ],
    "nvidia": [
        "meta/llama-3.2-90b-vision-instruct",
    ],
}

# Flat list for argparse choices
ALL_JUDGE_MODELS: list = [
    m for models in SUPPORTED_JUDGE_MODELS.values() for m in models
]

# Default judge model
DEFAULT_JUDGE_MODEL: str = "gemini-2.0-flash"

# ---------------------------------------------------------------------------
# API key helpers (thin wrapper so callers don't import llm_judge directly)
# ---------------------------------------------------------------------------

def get_api_key(provider: str):
    """Return the API key for a given provider from environment variables."""
    key_map = {
        "gemini": "GEMINI_API_KEY",
        "openai": "OPENAI_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
    }
    return os.environ.get(key_map.get(provider, ""), None)
