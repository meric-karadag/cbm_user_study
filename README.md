# CBM User Study - Standalone Package

This repository is a self-contained web application for conducting human evaluation of Concept Bottleneck Model (CBM) explanations.

## Directory Structure
To run the study correctly, please ensure the following folder structure:

```text
cbm_user_study/
├── cbm_eval/             # Core logic and schemas (Copied for standalone use)
├── user_study/           # Flask application templates and logic
├── CBM_outputs/          # Place model .jsonl outputs here
│   ├── CUB_DNCBM_outputs.jsonl
│   └── CUB_LFCBM_outputs.jsonl
├── datasets/
│   └── test/             # Place CUB test images here (found in Google Drive)
│       ├── 001.Black_footed_Albatross/
│       └── ...
├── eval_outputs/         # User responses will be saved here
├── run_user_study.sh     # Execution script
├── requirements.txt      # Python dependencies
└── README.md             # Documentation
```

## Setup and Usage

### 1. Requirements
Install the necessary Python packages:
```bash
pip install -r requirements.txt
```

### 2. Prepare Data
- **Images**: Download the `test` folder for CUB from Google Drive and place it at `./datasets/test/`. The structure should be `datasets/test/001.Black_footed_Albatross/...`.
- **CBM Outputs**: Place your `.jsonl` files in the `CBM_outputs/` folder.

### 3. Launch the App
Run the following command:
```bash
bash run_user_study.sh
```

The application will be available at `http://127.0.0.1:5002`.

## Important Notes
- **Anonymous Evaluation**: Participants see "CBM A" and "CBM B" to ensure unbiased feedback.
- **Image Cache**: The app automatically creates a temporary folder at `user_study/static/_images/` to serve images. This folder is ignored by git and can be safely deleted; it will be recreated when the app runs.
- **Results Collection**: User preferences and comments are saved to `eval_outputs/user_study/cub_user_eval.jsonl`. Actual model names are stored in these records for your analysis.
