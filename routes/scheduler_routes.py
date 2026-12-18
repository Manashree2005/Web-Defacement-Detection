
from flask import Blueprint, request, jsonify

from detection.scheduler import scheduler

from detection import baseline_manager as bm


scheduler_bp = Blueprint(
    "scheduler",
    __name__
)


# ==========================================
# START AUTOMATIC MONITORING
# ==========================================

@scheduler_bp.route(
    "/api/scheduler/start",
    methods=["POST"]
)
def start_monitoring():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "status": "error",
            "message": "Invalid request."
        }), 400

    if data.get("authorized") is not True:

        return jsonify({
            "status": "error",
            "message": "Monitoring authorization required."
        }), 400

    interval = data.get("interval", 5)

    if (
        type(interval) is not int
        or not 1 <= interval <= 1440
    ):

        return jsonify({
            "status": "error",
            "message": "Invalid monitoring interval."
        }), 400

    baselines = bm.get_all_baselines()

    if not baselines:

        return jsonify({
            "status": "error",
            "message": "Register a trusted website first."
        }), 400

    result = scheduler.start(interval)

    code = (
        200 if result["status"] == "success"
        else 409
    )

    return jsonify(result), code


# ==========================================
# STOP AUTOMATIC MONITORING
# ==========================================

@scheduler_bp.route(
    "/api/scheduler/stop",
    methods=["POST"]
)
def stop_monitoring():

    result = scheduler.stop()

    code = (
        200 if result["status"] == "success"
        else 409
    )

    return jsonify(result), code


# ==========================================
# GET LIVE SCHEDULER STATUS
# ==========================================

@scheduler_bp.route("/api/scheduler/status")
def scheduler_status():

    return jsonify({

        "status": "success",

        "result": scheduler.get_status()

    })
