
from pathlib import Path

from tempfile import TemporaryDirectory

from unittest.mock import patch

from detection import baseline_manager as bm

from detection.live_monitor import (

    fetch_website,

    register_live_website,

    check_live_website,

    display_monitoring_report

)

from detection.website_monitor import (

    get_monitoring_history,

    get_security_alerts,

    get_monitoring_statistics

)


URL = "https://university.example"


# ==========================================
# SIMULATED CRAWLER RESPONSES
# ==========================================

LEGITIMATE = {

    "status": "success",

    "url": URL,

    "title": "University Portal",

    "description": "Official university website",

    "text": (
        "Welcome to University Portal. "
        "Providing quality education and academic "
        "excellence. Student services include "
        "admissions, examination results, library "
        "services and placement opportunities."
    ),

    "links_count": 5,

    "forms_count": 1,

    "scripts_count": 2

}


UPDATED = {

    **LEGITIMATE,

    "text": LEGITIMATE["text"] + (
        " New announcement: Admissions are open "
        "for the upcoming academic year."
    )

}


DEFACED = {

    **LEGITIMATE,

    "title": "Hacked Website",

    "description": "",

    "text": (
        "HACKED BY TEST GROUP. "
        "Website defaced. "
        "This is an educational simulation."
    )

}


FAILED = {

    "status": "error",

    "message": "Simulated network failure."

}


REDIRECTED = {

    **LEGITIMATE,

    "url": "https://other.example/"

}


# ==========================================
# RUN INTEGRATION TESTS
# ==========================================

def run_tests():

    print("\n========================================")
    print("    WEB GUARD AI LIVE MONITOR TEST")
    print("========================================")


    # TEST 1: FETCH AND REGISTER BASELINE

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=LEGITIMATE
    ):

        snapshot = fetch_website(URL)

        assert snapshot["status"] == "success"

        print("\nWebsite extraction: PASSED")

        unapproved = register_live_website(
            snapshot,
            approved=False
        )

        assert unapproved["status"] == "error"

        print("Manual approval protection: PASSED")

        registration = register_live_website(
            snapshot,
            approved=True
        )

        assert registration["status"] == "success"

        print("Baseline registration: PASSED")


    # TEST 2: UNCHANGED WEBSITE

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=LEGITIMATE
    ):

        print("\nTEST CASE 1: Unchanged Website")

        result = check_live_website(URL)

        display_monitoring_report(result)

        assert result["similarity"] == 100.0

        assert result["hash_changed"] is False


    # TEST 3: NORMAL WEBSITE UPDATE

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=UPDATED
    ):

        print("\nTEST CASE 2: Normal Website Update")

        result = check_live_website(URL)

        display_monitoring_report(result)

        assert result["hash_changed"] is True

        assert result["title_changed"] is False

        assert not result["suspicious_keywords"]


    # TEST 4: SIMULATED DEFACEMENT

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=DEFACED
    ):

        print("\nTEST CASE 3: Simulated Defacement")

        result = check_live_website(URL)

        display_monitoring_report(result)

        assert result["status"] == (
            "Potential Defacement"
        )

        assert result["risk_level"] == "High"

        assert result["alert_required"] is True


    # TEST 5: CRAWLER FAILURE

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=FAILED
    ):

        result = check_live_website(URL)

        assert result["status"] == "Crawl Failed"

        assert result["risk_level"] == "Unknown"

        print("\nNetwork failure handling: PASSED")


    # TEST 6: REDIRECT DETECTION

    with patch(
        "detection.live_monitor.crawl_website",
        return_value=REDIRECTED
    ):

        result = check_live_website(URL)

        assert result["status"] == "Redirect Detected"

        print("Redirect handling: PASSED")


    # TEST 7: DATABASE RECORDS

    history = get_monitoring_history()

    alerts = get_security_alerts()

    statistics = get_monitoring_statistics()

    assert len(history) == 3

    assert len(alerts) == 1

    print("Monitoring history: PASSED")

    print("Security alert generation: PASSED")

    print("\n========== STATISTICS ==========")

    for key, value in statistics.items():

        print(

            key.replace("_", " ").title(),

            ":",

            value

        )

    print("\n========================================")

    print("    ALL LIVE MONITOR TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    original_db_path = bm.DB_PATH

    try:

        with TemporaryDirectory() as temp_dir:

            bm.DB_PATH = (

                Path(temp_dir) / "live_monitor_test.db"

            )

            run_tests()

    finally:

        bm.DB_PATH = original_db_path
