
from flask import Blueprint, jsonify, request, render_template

from threading import Lock
from time import monotonic
from secrets import token_urlsafe

from detection import baseline_manager as bm
from detection import baseline_versions as bv

from detection.live_monitor import fetch_website
from detection.content_analyzer import analyze_content
from detection.scheduler import scheduler


baseline_bp = Blueprint("baseline_management", __name__)

pending_updates = {}

pending_lock = Lock()

SNAPSHOT_EXPIRY = 600


def success(result):

    return jsonify({
        "status": "success",
        "result": result
    })


def failure(message, code=400):

    return jsonify({
        "status": "error",
        "message": message
    }), code


def response_result(result):

    if result["status"] == "error":
        return failure(result["message"])

    return success(result)


def monitoring_stopped():

    return scheduler.get_status()["state"] == "Stopped"


def json_data():

    data = request.get_json(silent=True)

    return data if isinstance(data, dict) else {}


# ==========================================
# MANAGEMENT PAGE
# ==========================================

@baseline_bp.get("/baseline-management")
def baseline_management():

    return render_template("baselines.html")


# ==========================================
# BASELINE STATISTICS
# ==========================================

@baseline_bp.get("/api/baselines/statistics")
def baseline_statistics():

    return success(bv.get_baseline_statistics())


# ==========================================
# LIST ACTIVE BASELINES
# ==========================================

@baseline_bp.get("/api/baselines/list")
def list_baselines():

    records = bm.get_all_baselines()

    return success([

        {
            key: value

            for key, value in record.items()

            if key != "content"
        }

        for record in records

    ])


# ==========================================
# VIEW BASELINE CONTENT
# ==========================================

@baseline_bp.post("/api/baselines/view")
def view_baseline():

    data = json_data()

    try:

        baseline = bm.get_baseline(data.get("url"))

    except ValueError as error:

        return failure(str(error))

    if baseline is None:

        return failure("Baseline not found.", 404)

    return success(baseline)


# ==========================================
# PREVIEW UPDATED WEBSITE CONTENT
# ==========================================

@baseline_bp.post("/api/baselines/preview-update")
def preview_update():

    data = json_data()

    if data.get("authorized") is not True:

        return failure("Monitoring permission is required.")

    if not monitoring_stopped():

        return failure("Stop automatic monitoring first.", 409)

    try:

        url = bm.normalize_url(data.get("url"))

    except ValueError as error:

        return failure(str(error))

    baseline = bm.get_baseline(url)

    if baseline is None:

        return failure("Baseline not found.", 404)

    snapshot = fetch_website(url)

    if snapshot.get("status") != "success":

        return failure("Unable to retrieve website content.")

    if snapshot.get("final_url") != url:

        return failure(
            "Website redirected to a different URL. "
            "Update rejected."
        )

    content = snapshot.get("content")

    if not isinstance(content, str) or not content.strip():

        return failure("Retrieved content is empty.")

    if len(content) > 2000000:

        return failure("Website snapshot is too large.")

    comparison = analyze_content(
        baseline["content"],
        content
    )

    token = token_urlsafe(32)

    with pending_lock:

        now = monotonic()

        expired = [

            key for key, value in pending_updates.items()

            if now - value["created"] > SNAPSHOT_EXPIRY

        ]

        for key in expired:

            pending_updates.pop(key, None)

        if len(pending_updates) >= 20:

            return failure(
                "Too many pending snapshots. Try again later.",
                429
            )

        pending_updates[token] = {

            "url": url,

            "title": snapshot.get("title", ""),

            "content": content,

            "expected_hash": baseline["content_hash"],

            "created": now

        }

    return success({

        "token": token,

        "url": url,

        "original": baseline["content"],

        "current": content,

        "comparison": comparison

    })


# ==========================================
# APPROVE BASELINE UPDATE
# ==========================================

@baseline_bp.post("/api/baselines/update")
def approve_update():

    data = json_data()

    if data.get("approved") is not True:

        return failure("Explicit approval is required.")

    if not monitoring_stopped():

        return failure("Stop automatic monitoring first.", 409)

    token = data.get("token")

    if not isinstance(token, str):

        return failure("Invalid snapshot token.")

    with pending_lock:

        snapshot = pending_updates.pop(token, None)

    if snapshot is None:

        return failure("Snapshot expired. Preview again.")

    if monotonic() - snapshot["created"] > SNAPSHOT_EXPIRY:

        return failure("Snapshot expired. Preview again.")

    result = bv.update_trusted_baseline(

        snapshot["url"],

        snapshot["title"],

        snapshot["content"],

        approved=True,

        expected_hash=snapshot["expected_hash"]

    )

    return response_result(result)


# ==========================================
# DELETE BASELINE
# ==========================================

@baseline_bp.post("/api/baselines/delete")
def delete_baseline():

    data = json_data()

    if not monitoring_stopped():

        return failure("Stop automatic monitoring first.", 409)

    try:

        result = bv.delete_trusted_baseline(

            data.get("url"),

            approved=data.get("approved", False),

            expected_hash=data.get("expected_hash")

        )

    except ValueError as error:

        return failure(str(error))

    return response_result(result)


# ==========================================
# VERSION HISTORY
# ==========================================

@baseline_bp.get("/api/baselines/versions")
def version_history():

    try:

        versions = bv.get_version_history(
            request.args.get("url")
        )

    except ValueError as error:

        return failure(str(error))

    return success([

        {
            key: value

            for key, value in version.items()

            if key != "content"
        }

        for version in versions

    ])


# ==========================================
# VIEW ARCHIVED VERSION
# ==========================================

@baseline_bp.get("/api/baselines/version/<int:version_id>")
def view_version(version_id):

    version = bv.get_version(version_id)

    if version is None:

        return failure("Version not found.", 404)

    current = bm.get_baseline(version["url"])

    return success({

        "version": version,

        "current": current

    })


# ==========================================
# RESTORE ARCHIVED VERSION
# ==========================================

@baseline_bp.post("/api/baselines/restore")
def restore_version():

    data = json_data()

    if not monitoring_stopped():

        return failure("Stop automatic monitoring first.", 409)

    version_id = data.get("version_id")

    if type(version_id) is not int:

        return failure("Invalid version ID.")

    result = bv.restore_baseline_version(

        version_id,

        approved=data.get("approved", False),

        expected_hash=data.get("expected_hash"),

        expect_missing=data.get("expect_missing", False)

    )

    return response_result(result)
