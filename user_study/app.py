"""
User study web application for CBM explanation comparison.

Serves a side-by-side comparison of two CBM explanations for the same image.
Participants select which CBM explanation they prefer, and responses are saved
as EvalRecord entries (with judge="User") to a shared JSONL output file.

Usage
-----
python -m cbm_eval.user_study.app \\
    --cbm1 cbm1_outputs.jsonl \\
    --cbm2 cbm2_outputs.jsonl \\
    --output_file eval_outputs/user_study/results.jsonl \\
    --image_root ./datasets \\
    --top_k 5 \\
    --port 5000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure project root is importable (so cbm_eval can be found)
sys.path.insert(0, str(Path(__file__).parent.parent))

from flask import Flask, render_template, request, redirect, url_for, session

from cbm_eval.io_utils import load_cbm_outputs, join_cbm_outputs, save_eval_record
from cbm_eval.schema import CBMPairRecord, EvalRecord
from cbm_eval.config import TOP_K, OUTPUTS_ROOT


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app(
    pairs: list,
    output_file: Path,
    image_root: Path | None,
    top_k: int = TOP_K,
) -> Flask:
    """
    Create and configure the Flask application.

    Parameters
    ----------
    pairs       : List of CBMPairRecord objects to display.
    output_file : JSONL file to append EvalRecord entries to.
    image_root  : Root directory for serving images (optional).
    top_k       : Number of top concepts to display.
    """
    templates_dir = Path(__file__).parent / "templates"
    static_dir = Path(__file__).parent / "static"

    app = Flask(
        __name__,
        template_folder=str(templates_dir),
        static_folder=str(static_dir),
    )
    app.secret_key = "cbm-eval-user-study-2026"

    # Store shared state in app config so templates can reach it
    app.config["PAIRS"] = pairs
    app.config["OUTPUT_FILE"] = output_file
    app.config["IMAGE_ROOT"] = image_root
    app.config["TOP_K"] = top_k

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------

    @app.route("/")
    def index():
        """Landing / instructions page."""
        session["current_index"] = 0
        n = len(pairs)
        return render_template("index.html", total=n)

    @app.route("/study")
    def study():
        """Display one CBM pair for evaluation."""
        idx = session.get("current_index", 0)
        pairs_list: list = app.config["PAIRS"]

        if idx >= len(pairs_list):
            return redirect(url_for("done"))

        pair: CBMPairRecord = pairs_list[idx]
        k = app.config["TOP_K"]

        # Build concept-weight lists for template
        cbm1_concepts = list(zip(pair.cbm1_top_concepts[:k], pair.cbm1_concept_weights[:k]))
        cbm2_concepts = list(zip(pair.cbm2_top_concepts[:k], pair.cbm2_concept_weights[:k]))

        # Resolve image URL
        img_url = None
        img_root: Path | None = app.config["IMAGE_ROOT"]
        if img_root:
            candidate = img_root / pair.img_path
            if candidate.exists():
                # Serve via static route
                img_url = url_for("static", filename=f"_images/{pair.img_path}")
                # Symlink trick: create symlink inside static/_images/ so Flask can serve it
                _ensure_static_image(candidate, pair.img_path, static_dir)

        return render_template(
            "study.html",
            pair=pair,
            current=idx + 1,
            total=len(pairs_list),
            cbm1_concepts=cbm1_concepts,
            cbm2_concepts=cbm2_concepts,
            img_url=img_url,
            progress_pct=int(100 * idx / max(len(pairs_list), 1)),
        )

    @app.route("/submit", methods=["POST"])
    def submit():
        """Receive user preference and write EvalRecord."""
        idx = session.get("current_index", 0)
        pairs_list: list = app.config["PAIRS"]

        if idx >= len(pairs_list):
            return redirect(url_for("done"))

        pair: CBMPairRecord = pairs_list[idx]
        preferred_cbm = request.form.get("preference", "tie")
        comment = request.form.get("comment", "").strip() or None

        record = EvalRecord.from_pair_record(
            pair=pair,
            preferred_cbm=preferred_cbm,
            judge="User",
            judge_reasoning=comment,
        )
        save_eval_record(app.config["OUTPUT_FILE"], record)

        session["current_index"] = idx + 1
        return redirect(url_for("study"))

    @app.route("/done")
    def done():
        """Thank-you page with basic summary."""
        from cbm_eval.io_utils import load_eval_records
        from collections import Counter

        records = load_eval_records(app.config["OUTPUT_FILE"])
        counts = Counter(r.preferred_cbm for r in records)
        total = len(records)
        return render_template("done.html", counts=counts, total=total)

    return app


# ---------------------------------------------------------------------------
# Image serving helper
# ---------------------------------------------------------------------------

def _ensure_static_image(src: Path, rel_path: str, static_dir: Path) -> None:
    """
    Make an image accessible via Flask's static file serving by creating
    a hard-link (or copy on failure) inside static/_images/.
    """
    dest = static_dir / "_images" / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        try:
            dest.hardlink_to(src)
        except Exception:
            import shutil
            shutil.copy2(src, dest)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="CBM User Study – side-by-side explanation comparison web app"
    )
    parser.add_argument("--cbm1", required=True, help="CBM1 output JSONL file")
    parser.add_argument("--cbm2", required=True, help="CBM2 output JSONL file")
    parser.add_argument(
        "--output_file", default=None,
        help="Output JSONL for user responses (default: eval_outputs/user_study/results.jsonl)"
    )
    parser.add_argument("--image_root", default="datasets/CUB_200_2011/test")
    parser.add_argument("--top_k", type=int, default=TOP_K)
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    # Extract model names from filenames if possible, for internal tracking
    def _get_name(p):
        stem = Path(p).stem
        if stem.startswith("CUB_"): stem = stem[4:]
        if stem.endswith("_outputs"): stem = stem[:-8]
        return stem

    cbm1_records = load_cbm_outputs(args.cbm1, cbm_name=_get_name(args.cbm1))
    cbm2_records = load_cbm_outputs(args.cbm2, cbm_name=_get_name(args.cbm2))
    pairs = join_cbm_outputs(cbm1_records, cbm2_records, top_k=args.top_k)

    if not pairs:
        print("Error: No matching pairs found. Check your JSONL files.")
        sys.exit(1)

    output_file = (
        Path(args.output_file)
        if args.output_file
        else OUTPUTS_ROOT / "user_study" / "results.jsonl"
    )
    output_file.parent.mkdir(parents=True, exist_ok=True)

    image_root = Path(args.image_root) if args.image_root else None

    app = create_app(pairs, output_file, image_root, args.top_k)

    print(f"\n{'='*60}")
    print("CBM EVALUATION SUITE – User Study (Anonymous)")
    print(f"{'='*60}")
    print(f"  Pairs to evaluate : {len(pairs)}")
    print(f"  Image Root         : {image_root}")
    print(f"  Output file        : {output_file}")
    print(f"  Open in browser    : http://{args.host}:{args.port}")
    print(f"{'='*60}\n")

    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
