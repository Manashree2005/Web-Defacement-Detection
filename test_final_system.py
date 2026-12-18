
import json
import sys
from pathlib import Path

from app import app


BASE_DIR = Path(__file__).resolve().parent

passed = 0
failed = 0
skipped = 0


# ==========================================
# TEST RESULT HANDLER
# ==========================================

def check(name, condition, details=""):

    global passed, failed

    if condition:

        passed += 1
        print(f"[PASS] {name}")

    else:

        failed += 1
        print(f"[FAIL] {name}")

        if details:
            print(f"       {details}")


def skip(name, reason):

    global skipped

    skipped += 1

    print(f"[SKIP] {name}: {reason}")


# ==========================================
# INITIALIZE FLASK TEST CLIENT
# ==========================================

app.config["TESTING"] = True

client = app.test_client()


print("=" * 65)
print("WEB GUARD AI")
print("FINAL SYSTEM INTEGRATION TEST")
print("=" * 65)


# ==========================================
# TEST WEBSITE PAGES
# ==========================================

print("\n1. WEBSITE PAGE TESTING")
print("-" * 65)

pages = {

    "Main Dashboard": "/",

    "Website Monitoring": "/monitoring",

    "Security Analytics": "/security-analytics",

    "Baseline Management": "/baseline-management",

    "Model Performance": "/model-performance"

}

for name, route in pages.items():

    try:

        response = client.get(route)

        check(
            name,
            response.status_code == 200
            and len(response.data) > 0,
            f"HTTP status: {response.status_code}"
        )

    except Exception as error:

        check(name, False, str(error))


# ==========================================
# TEST API ENDPOINTS
# ==========================================

print("\n2. BACKEND API TESTING")
print("-" * 65)

apis = {

    "Monitoring Statistics":
        "/api/monitor/statistics",

    "Monitoring History":
        "/api/monitor/history",

    "Security Alerts":
        "/api/monitor/alerts",

    "Registered Baselines":
        "/api/monitor/baselines",

    "Scheduler Status":
        "/api/scheduler/status",

    "Baseline Statistics":
        "/api/baselines/statistics",

    "Baseline List":
        "/api/baselines/list",

    "Baseline Version History":
        "/api/baselines/versions"

}

for name, route in apis.items():

    try:

        response = client.get(route)

        data = response.get_json(silent=True)

        condition = (
            response.status_code == 200
            and isinstance(data, dict)
            and data.get("status") == "success"
        )

        check(
            name,
            condition,
            f"HTTP status: {response.status_code}"
        )

    except Exception as error:

        check(name, False, str(error))


# ==========================================
# TEST DATABASE
# ==========================================

print("\n3. DATABASE TESTING")
print("-" * 65)

database_path = (
    BASE_DIR / "database" / "webguard.db"
)

check(
    "SQLite database exists",
    database_path.exists()
    and database_path.stat().st_size > 0
)

try:

    import sqlite3

    with sqlite3.connect(
        database_path.as_uri() + "?mode=ro",
        uri=True
    ) as connection:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    check(
        "SQLite database integrity",
        integrity == "ok",
        str(integrity)
    )

except Exception as error:

    check(
        "SQLite database integrity",
        False,
        str(error)
    )


# ==========================================
# TEST CONTENT DETECTION
# ==========================================

print("\n4. CONTENT DETECTION TESTING")
print("-" * 65)

try:

    from detection.content_analyzer import (
        analyze_content
    )

    original = """
    <html>
        <head>
            <title>University Portal</title>
        </head>
        <body>
            <h1>Welcome to the University</h1>
            <p>Admissions and academic information.</p>
        </body>
    </html>
    """

    modified = """
    <html>
        <head>
            <title>Website Defaced</title>
        </head>
        <body>
            <h1>Hacked By Test Simulation</h1>
            <p>This is a simulated defacement.</p>
        </body>
    </html>
    """

    unchanged = analyze_content(
        original,
        original
    )

    check(
        "Unchanged website detection",
        unchanged["risk_level"] == "Low"
        and unchanged["similarity"] == 100
        and not unchanged["hash_changed"]
    )

    changed = analyze_content(
        original,
        modified
    )

    check(
        "Simulated defacement detection",
        changed["risk_level"] == "High"
        and changed["hash_changed"]
    )

except Exception as error:

    check(
        "Content detection engine",
        False,
        str(error)
    )


# ==========================================
# TEST MODEL PERFORMANCE RESULTS
# ==========================================

print("\n5. MODEL PERFORMANCE TESTING")
print("-" * 65)

for model in ["content", "urlbert"]:

    folder = (
        BASE_DIR
        / "evaluation_results"
        / model
    )

    metrics_path = folder / "metrics.json"

    check(
        f"{model}: metrics file",
        metrics_path.exists()
        and metrics_path.stat().st_size > 0
    )

    if not metrics_path.exists():

        skip(
            f"{model}: remaining evaluation tests",
            "Evaluation results unavailable"
        )

        continue

    try:

        with open(
            metrics_path,
            "r",
            encoding="utf-8"
        ) as file:

            metrics = json.load(file)

        accuracy = float(metrics["accuracy"])

        check(
            f"{model}: valid accuracy",
            0 <= accuracy <= 1
        )

        attempted = metrics.get(
            "attempted_samples"
        )

        successful = metrics.get(
            "successful_predictions"
        )

        failures = metrics.get(
            "failed_predictions"
        )

        check(
            f"{model}: sample accounting",
            attempted is not None
            and successful is not None
            and failures is not None
            and successful > 0
            and attempted == successful + failures
        )

        print(
            f"       Accuracy: {accuracy * 100:.2f}%"
        )

        graphs = sorted(folder.glob("*.png"))

        check(
            f"{model}: performance graphs",
            bool(graphs)
            and all(
                graph.stat().st_size > 0
                for graph in graphs
            )
        )

        response = client.get(
            f"/api/performance/{model}"
        )

        data = response.get_json(silent=True)

        check(
            f"{model}: performance API",
            response.status_code == 200
            and isinstance(data, dict)
            and data.get("status") == "success"
        )

        if graphs:

            response = client.get(
                f"/api/performance/{model}/graph/"
                + graphs[0].name
            )

            check(
                f"{model}: graph delivery",
                response.status_code == 200
                and response.mimetype == "image/png"
            )

        response = client.get(
            f"/api/performance/{model}/download"
        )

        check(
            f"{model}: metrics download",
            response.status_code == 200
            and len(response.data) > 0
        )

    except Exception as error:

        check(
            f"{model}: evaluation validation",
            False,
            str(error)
        )


# ==========================================
# TEST STATIC FILES
# ==========================================

print("\n6. FRONTEND FILE TESTING")
print("-" * 65)

static_files = [

    "style.css",
    "script.js",
    "upgrade.css",
    "upgrade.js",
    "monitoring.css",
    "monitoring.js",
    "scheduler.css",
    "scheduler.js",
    "analytics.css",
    "analytics.js",
    "baselines.css",
    "baselines.js",
    "performance.css",
    "performance.js"

]

for filename in static_files:

    path = BASE_DIR / "static" / filename

    check(
        filename,
        path.exists()
        and path.stat().st_size > 0
    )


# ==========================================
# TEST INVALID MODEL REQUEST
# ==========================================

print("\n7. INVALID REQUEST TESTING")
print("-" * 65)

try:

    response = client.get(
        "/api/performance/invalid_model"
    )

    check(
        "Invalid model rejected",
        response.status_code == 404
    )

except Exception as error:

    check(
        "Invalid model rejected",
        False,
        str(error)
    )


# ==========================================
# MANUAL VERIFICATION
# ==========================================

print("\n8. MANUAL VERIFICATION REQUIRED")
print("-" * 65)

manual_tests = [

    "Live URL scanning",

    "Live website crawling",

    "Automatic monitoring start and stop",

    "Real email delivery",

    "PDF report generation and download",

    "Baseline update and restoration",

    "Browser animations and theme switching",

    "Interactive analytics charts"

]

for name in manual_tests:

    skip(name, "Requires separate verification")


# ==========================================
# FINAL TEST SUMMARY
# ==========================================

print("\n" + "=" * 65)
print("FINAL SYSTEM TEST SUMMARY")
print("=" * 65)

total = passed + failed

print(f"Executed tests : {total}")
print(f"Passed tests   : {passed}")
print(f"Failed tests   : {failed}")
print(f"Skipped tests  : {skipped}")

if total > 0:

    percentage = passed / total * 100

    print(
        f"Test pass rate : {percentage:.2f}%"
    )

if failed == 0:

    print("\nALL EXECUTED SYSTEM TESTS PASSED")

    print(
        "Complete manual verification before final submission."
    )

else:

    print("\nSOME SYSTEM TESTS FAILED")

    print(
        "Review the failed tests before final submission."
    )

print("=" * 65)

sys.exit(1 if failed else 0)
