
import json
from pathlib import Path

from flask import (
    Blueprint,
    jsonify,
    render_template,
    send_from_directory
)

performance_bp = Blueprint(
    "performance",
    __name__
)

BASE_DIR = Path(__file__).resolve().parent.parent

RESULTS = BASE_DIR / "evaluation_results"

MODELS = {"urlbert", "content"}


@performance_bp.route("/model-performance")
def performance_page():

    return render_template("performance.html")


@performance_bp.route("/api/performance/<model>")
def get_performance(model):

    if model not in MODELS:

        return jsonify({
            "status": "error",
            "message": "Invalid model."
        }), 404

    folder = RESULTS / model

    metrics_file = folder / "metrics.json"

    if not metrics_file.exists():

        return jsonify({
            "status": "error",
            "message": "Evaluation results not available. "
                       "Run the evaluation first."
        }), 404

    try:

        metrics = json.loads(
            metrics_file.read_text(encoding="utf-8")
        )

        graphs = sorted(
            file.name
            for file in folder.glob("*.png")
        )

        threshold = None

        threshold_file = folder / "threshold_summary.json"

        if threshold_file.exists():

            threshold = json.loads(
                threshold_file.read_text(
                    encoding="utf-8"
                )
            )

        return jsonify({
            "status": "success",
            "result": {
                "metrics": metrics,
                "graphs": graphs,
                "threshold": threshold
            }
        })

    except (OSError, ValueError):

        return jsonify({
            "status": "error",
            "message": "Unable to read evaluation results."
        }), 500


@performance_bp.route(
    "/api/performance/<model>/graph/<filename>"
)
def performance_graph(model, filename):

    if (
        model not in MODELS
        or not filename.endswith(".png")
        or Path(filename).name != filename
    ):

        return jsonify({
            "status": "error",
            "message": "Invalid graph."
        }), 404

    return send_from_directory(
        RESULTS / model,
        filename,
        max_age=0
    )


@performance_bp.route(
    "/api/performance/<model>/download"
)
def download_metrics(model):

    if model not in MODELS:

        return jsonify({
            "status": "error",
            "message": "Invalid model."
        }), 404

    return send_from_directory(
        RESULTS / model,
        "metrics.json",
        as_attachment=True,
        download_name=f"{model}_metrics.json"
    )
