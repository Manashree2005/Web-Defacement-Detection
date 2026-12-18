
from pathlib import Path

from tempfile import TemporaryDirectory

from detection import baseline_manager as bm

from detection.website_monitor import (

    initialize_monitoring_table,

    register_website,

    monitor_content,

    get_monitoring_history,

    get_security_alerts,

    get_monitoring_statistics

)


BASE_DIR = Path(__file__).resolve().parent

TEST_DIR = BASE_DIR / "test_pages"


def read_page(filename):

    return (TEST_DIR / filename).read_text(
        encoding="utf-8"
    )


def display_result(name, result):

    print("\n========================================")

    print("SCENARIO:", name)

    print("========================================")

    print("Website:", result.get("url"))

    print("Status:", result["status"])

    print("Risk Level:", result["risk_level"])

    print(
        "Similarity:",
        result.get("similarity"),
        "%"
    )

    print(
        "Alert Required:",
        result.get("alert_required")
    )

    print(
        "Monitoring ID:",
        result.get("monitoring_id")
    )

    print(
        "Checked At:",
        result.get("checked_at")
    )

    print(
        "Message:",
        result.get("message")
    )


def run_tests():

    print("\n========================================")

    print("     WEB GUARD AI MONITORING TEST")

    print("========================================")

    initialize_monitoring_table()

    legitimate = read_page("legitimate.html")

    updated = read_page("updated.html")

    defaced = read_page("defaced.html")

    url = "https://university.example"


    # TEST 1: REQUIRE MANUAL APPROVAL

    unapproved = register_website(

        url,

        "University Portal",

        legitimate

    )

    assert unapproved["status"] == "error"

    print("\nManual approval protection: PASSED")


    # TEST 2: REGISTER TRUSTED BASELINE

    registration = register_website(

        url,

        "University Portal",

        legitimate,

        approved=True

    )

    print("\nWebsite Registration:")

    print(registration["message"])

    assert registration["status"] == "success"


    # TEST 3: MONITOR UNCHANGED WEBSITE

    unchanged = monitor_content(

        url,

        legitimate

    )

    display_result(
        "Unchanged Website",
        unchanged
    )

    assert unchanged["similarity"] == 100.0

    assert unchanged["alert_required"] is False


    # TEST 4: MONITOR NORMAL UPDATE

    normal_update = monitor_content(

        url,

        updated

    )

    display_result(
        "Normal Website Update",
        normal_update
    )

    assert normal_update["hash_changed"] is True

    assert normal_update["risk_level"] == "Low"

    assert normal_update["alert_required"] is False


    # TEST 5: MONITOR SIMULATED DEFACEMENT

    suspicious = monitor_content(

        url,

        defaced

    )

    display_result(
        "Simulated Defacement",
        suspicious
    )

    assert suspicious["risk_level"] == "High"

    assert suspicious["alert_required"] is True

    assert suspicious["status"] == (
        "Potential Defacement"
    )


    # TEST 6: MISSING BASELINE

    missing = monitor_content(

        "https://unknown.example",

        legitimate

    )

    assert missing["status"] == "No Baseline"

    print("\nMissing baseline handling: PASSED")


    # TEST 7: MONITORING HISTORY

    history = get_monitoring_history()

    assert len(history) == 3

    print("\n========== MONITORING HISTORY ==========")

    for record in history:

        print("\nMonitoring ID:", record["id"])

        print("Website:", record["url"])

        print("Status:", record["detection_status"])

        print("Risk:", record["risk_level"])

        print("Similarity:", record["similarity"])

        print("----------------------------------------")


    # TEST 8: SECURITY ALERTS

    alerts = get_security_alerts()

    assert len(alerts) == 1

    print("\n========== SECURITY ALERTS ==========")

    for alert in alerts:

        print("\nALERT: Suspicious website modification")

        print("Website:", alert["url"])

        print("Risk:", alert["risk_level"])

        print("Status:", alert["detection_status"])

        print("Detected At:", alert["checked_at"])


    # TEST 9: MONITORING STATISTICS

    statistics = get_monitoring_statistics()

    print("\n========== MONITORING STATISTICS ==========")

    for key, value in statistics.items():

        print(

            key.replace("_", " ").title(),

            ":",

            value

        )

    assert statistics["registered_websites"] == 1

    assert statistics["total_checks"] == 3

    assert statistics["high_risk_alerts"] == 1

    assert statistics["potential_defacements"] == 1

    print("\n========================================")

    print("      ALL MONITORING TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    original_db_path = bm.DB_PATH

    try:

        with TemporaryDirectory() as temp_dir:

            bm.DB_PATH = (

                Path(temp_dir) / "monitor_test.db"

            )

            run_tests()

    finally:

        bm.DB_PATH = original_db_path
