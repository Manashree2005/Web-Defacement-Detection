
from flask import Flask, render_template, request, jsonify, Response, stream_with_context, send_file
from urllib.parse import urlsplit
from threading import Lock, Thread
from queue import Queue
import json
from detection.defacement_detector import detect_defacement
from reports.report_generator import make_pdf
from routes.monitoring_routes import monitor_bp
from routes.scheduler_routes import scheduler_bp
from routes.report_routes import report_bp
from routes.analytics_routes import analytics_bp
from routes.baseline_routes import baseline_bp
from routes.performance_routes import performance_bp

from scanner import scan_website

from database.db_manager import (
    init_db,
    save_scan,
    get_scan_history,
    get_scan_by_id,
    get_statistics,
    delete_scan
)


# Initialize Flask application
app = Flask(__name__)

app.register_blueprint(monitor_bp)
app.register_blueprint(scheduler_bp)
app.register_blueprint(report_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(baseline_bp)
app.register_blueprint(performance_bp)

app.config["MAX_CONTENT_LENGTH"] = 512 * 1024

# Allow only one scan at a time
scan_lock = Lock()

# Initialize database
init_db()


# Validate URL format
def validate_input_url(url):

    if not isinstance(url, str):
        return None

    url = url.strip()

    if not url or len(url) > 2048:
        return None

    if any(char.isspace() for char in url):
        return None

    if "://" not in url:
        url = "https://" + url

    try:

        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        if parsed.username or parsed.password:
            return None

        if parsed.port not in (None, 80, 443):
            return None

        return url

    except ValueError:

        return None


# Home page
@app.route("/")
def home():

    return render_template("index.html")


# Check backend status
@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "message": "WEB GUARD AI backend is running",
        "model": "URLBERT",
        "database": "SQLite"
    })


# Scan website
@app.route("/api/scan", methods=["POST"])
def scan():

    try:

        data = request.get_json(silent=True)

        if not isinstance(data, dict):

            return jsonify({
                "status": "error",
                "message": "Invalid request data."
            }), 400

        url = validate_input_url(data.get("url"))

        if url is None:

            return jsonify({
                "status": "error",
                "message": "Please enter a valid HTTP or HTTPS URL."
            }), 400

        # Prevent simultaneous scans
        if not scan_lock.acquire(blocking=False):

            return jsonify({
                "status": "error",
                "message": "Another scan is currently running."
            }), 429

        try:

            print("\nScanning website:", url)

            # Perform security scan
            result = scan_website(url)

            # Save result in SQLite
            scan_id = save_scan(result)

            result["id"] = scan_id

            return jsonify({
                "status": "success",
                "message": "Scan completed successfully.",
                "result": result
            })

        finally:

            scan_lock.release()

    except Exception:

        app.logger.exception("Website scan failed")

        return jsonify({
            "status": "error",
            "message": "An internal scanning error occurred."
        }), 500


# Retrieve scan history
@app.route("/api/history", methods=["GET"])
def history():

    try:

        records = get_scan_history()

        return jsonify({
            "status": "success",
            "total": len(records),
            "history": records
        })

    except Exception:

        app.logger.exception("History retrieval failed")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve scan history."
        }), 500


# Retrieve dashboard statistics
@app.route("/api/statistics", methods=["GET"])
def statistics():

    try:

        stats = get_statistics()

        return jsonify({
            "status": "success",
            "statistics": stats
        })

    except Exception:

        app.logger.exception("Statistics retrieval failed")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve statistics."
        }), 500


# Retrieve individual scan
@app.route("/api/scan/<int:scan_id>", methods=["GET"])
def individual_scan(scan_id):

    result = get_scan_by_id(scan_id)

    if result is None:

        return jsonify({
            "status": "error",
            "message": "Scan not found."
        }), 404

    return jsonify({
        "status": "success",
        "result": result
    })


# Delete scan
@app.route("/api/scan/<int:scan_id>", methods=["DELETE"])
def remove_scan(scan_id):

    deleted = delete_scan(scan_id)

    if not deleted:

        return jsonify({
            "status": "error",
            "message": "Scan not found."
        }), 404

    return jsonify({
        "status": "success",
        "message": "Scan deleted successfully."
    })



@app.post("/api/scan/live")
def live_scan():
    data = request.get_json(silent=True)
    url = validate_input_url(data.get("url")) if isinstance(data, dict) else None
    if not url:
        return jsonify(status="error", message="Invalid URL"), 400
    if not scan_lock.acquire(blocking=False):
        return jsonify(status="error", message="Another scan is running"), 429
    events = Queue()
    def emit(message):
        events.put({"event": "log", "message": message})
    def worker():
        try:
            result = scan_website(url, emit)
            emit("Saving scan to SQLite")
            result["id"] = save_scan(result)
            events.put({"event": "result", "result": result})
        except Exception:
            app.logger.exception("Scan failed")
            events.put({"event": "error", "message": "Scan failed"})
        finally:
            scan_lock.release()
            events.put(None)
    Thread(target=worker, daemon=True).start()
    def stream():
        while True:
            item = events.get()
            if item is None:
                break
            yield json.dumps(item) + "\n"
    return Response(stream_with_context(stream()), mimetype="application/x-ndjson")

@app.post("/api/simulation")
def simulation():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and len(data[k]) <= 50000 for k in ("original", "current")):
        return jsonify(status="error", message="Invalid sample content"), 400
    return jsonify(status="success", result=detect_defacement(data["original"], data["current"]))

@app.get("/api/report/<int:scan_id>/pdf")
def pdf_report(scan_id):
    result = get_scan_by_id(scan_id)
    if result is None:
        return jsonify(status="error", message="Scan not found"), 404
    return send_file(make_pdf(result), mimetype="application/pdf", as_attachment=True, download_name=f"WEB_GUARD_{scan_id}.pdf")

# Start Flask server
if __name__ == "__main__":

    print("\n========================================")
    print("       WEB GUARD AI BACKEND SERVER")
    print("========================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
