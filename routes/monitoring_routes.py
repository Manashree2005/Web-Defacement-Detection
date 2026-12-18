
import secrets
import time

from threading import Lock

from flask import Blueprint, request, jsonify, render_template

from detection import baseline_manager as bm

from detection.live_monitor import (
    fetch_website,
    register_live_website,
    check_live_website
)

from detection.website_monitor import (
    get_monitoring_history,
    get_security_alerts,
    get_monitoring_statistics
)


monitor_bp = Blueprint(
    "monitoring",
    __name__
)


# Temporary reviewed website snapshots

snapshots = {}

snapshot_lock = Lock()

SNAPSHOT_EXPIRY = 600

MAX_SNAPSHOTS = 20


def success(data):

    return jsonify({
        "status": "success",
        "result": data
    })


def failure(message, code=400):

    return jsonify({
        "status": "error",
        "message": message
    }), code


# ==========================================
# MONITORING DASHBOARD
# ==========================================

@monitor_bp.route("/monitoring")

def monitoring_page():

    return render_template("monitoring.html")


# ==========================================
# PREVIEW WEBSITE CONTENT
# ==========================================

@monitor_bp.route(
    "/api/monitor/preview",
    methods=["POST"]
)

def preview_website():

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return failure("Invalid request.")

    if data.get("authorized") is not True:

        return failure(
            "Website monitoring authorization is required."
        )

    url = data.get("url", "")

    if not isinstance(url, str) or not url.strip():

        return failure("Enter a website URL.")

    snapshot = fetch_website(url)

    if snapshot.get("status") != "success":

        return failure(
            snapshot.get("message", "Crawling failed.")
        )

    if len(snapshot.get("content", "")) > 2000000:

        return failure("Website content exceeds limit.")

    token = secrets.token_urlsafe(32)

    now = time.monotonic()

    with snapshot_lock:

        expired = [
            key
            for key, value in snapshots.items()
            if now - value["created"] > SNAPSHOT_EXPIRY
        ]

        for key in expired:
            snapshots.pop(key, None)

        if len(snapshots) >= MAX_SNAPSHOTS:

            return failure(
                "Too many pending previews. Try again later.",
                429
            )

        snapshots[token] = {
            "snapshot": snapshot,
            "created": now
        }

    return success({

        "token": token,

        "url": snapshot["url"],

        "final_url": snapshot["final_url"],

        "title": snapshot["title"],

        "description": snapshot["description"],

        "text": snapshot["text"]

    })


# ==========================================
# REGISTER APPROVED BASELINE
# ==========================================

@monitor_bp.route(
    "/api/monitor/register",
    methods=["POST"]
)

def register_baseline():

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return failure("Invalid request.")

    if data.get("approved") is not True:

        return failure(
            "Manual approval is required."
        )

    token = data.get("token", "")

    if not isinstance(token, str):
        return failure("Invalid preview token.")

    with snapshot_lock:

        record = snapshots.pop(token, None)

    if record is None:

        return failure(
            "Preview expired. Fetch the website again."
        )

    if (
        time.monotonic() - record["created"]
        > SNAPSHOT_EXPIRY
    ):

        return failure(
            "Preview expired. Fetch the website again."
        )

    result = register_live_website(
        record["snapshot"],
        approved=True
    )

    if result["status"] != "success":

        return failure(result["message"])

    return success(result)


# ==========================================
# GET REGISTERED BASELINES
# ==========================================

@monitor_bp.route("/api/monitor/baselines")

def list_baselines():

    records = bm.get_all_baselines()

    return success([

        {
            "id": record["id"],
            "url": record["url"],
            "title": record["title"],
            "created_at": record["created_at"],
            "updated_at": record["updated_at"]
        }

        for record in records

    ])


# ==========================================
# PERFORM LIVE INTEGRITY CHECK
# ==========================================

@monitor_bp.route(
    "/api/monitor/check",
    methods=["POST"]
)

def check_website():

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return failure("Invalid request.")

    url = data.get("url", "")

    if not isinstance(url, str) or not url.strip():

        return failure("Select a registered website.")

    try:

        result = check_live_website(url)

        return success(result)

    except Exception:

        return failure(
            "Website integrity check failed.",
            500
        )


# ==========================================
# MONITORING HISTORY
# ==========================================

@monitor_bp.route("/api/monitor/history")

def monitoring_history():

    return success(
        get_monitoring_history()
    )


# ==========================================
# SECURITY ALERTS
# ==========================================

@monitor_bp.route("/api/monitor/alerts")

def monitoring_alerts():

    return success(
        get_security_alerts()
    )


# ==========================================
# MONITORING STATISTICS
# ==========================================

@monitor_bp.route("/api/monitor/statistics")

def monitoring_statistics():

    return success(
        get_monitoring_statistics()
    )
