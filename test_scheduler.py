
import time

from unittest.mock import patch

from detection.scheduler import MonitoringScheduler


def wait_until(condition, timeout=10):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        if condition():
            return True

        time.sleep(0.05)

    return False


BASELINES = [

    {
        "id": 1,
        "url": "https://university.example"
    },

    {
        "id": 2,
        "url": "https://college.example"
    },

    {
        "id": 3,
        "url": "https://offline.example"
    }

]


def simulated_check(url):

    if url == "https://university.example":

        return {

            "monitoring_id": 1,

            "status": "No Changes Detected",

            "risk_level": "Low",

            "similarity": 100.0

        }

    if url == "https://college.example":

        return {

            "monitoring_id": 2,

            "status": "Potential Defacement",

            "risk_level": "High",

            "similarity": 12.5

        }

    return {

        "status": "Crawl Failed",

        "risk_level": "Unknown",

        "message": "Simulated network failure."

    }


def run_tests():

    engine = MonitoringScheduler()

    print("\n========================================")
    print(" WEB GUARD AI AUTOMATIC MONITORING TEST")
    print("========================================")


    # TEST 1: INITIAL STATE

    assert engine.get_status()["running"] is False

    print("\nInitial scheduler state: PASSED")


    # TEST 2: INVALID INTERVAL

    result = engine.start(interval=0)

    assert result["status"] == "error"

    print("Invalid interval protection: PASSED")


    with patch(

        "detection.scheduler.bm.get_all_baselines",

        return_value=BASELINES

    ), patch(

        "detection.scheduler.check_live_website",

        side_effect=simulated_check

    ):

        try:

            # TEST 3: START MONITORING

            result = engine.start(interval=1)

            assert result["status"] == "success"

            print("Scheduler startup: PASSED")


            # TEST 4: DUPLICATE START

            duplicate = engine.start(interval=1)

            assert duplicate["status"] == "error"

            print("Duplicate start protection: PASSED")


            # WAIT FOR FIRST MONITORING CYCLE

            completed = wait_until(

                lambda: (
                    engine.get_status()["total_cycles"]
                    >= 1
                )

            )

            assert completed, "Monitoring cycle timed out."


            # TEST 5: MONITORING RESULTS

            status = engine.get_status()

            assert status["total_checks"] == 2

            assert status["total_alerts"] == 1

            assert status["failed_checks"] == 1

            print("\nAutomatic website checks: PASSED")

            print("Security alert detection: PASSED")

            print("Network failure handling: PASSED")


            # TEST 6: NEXT CHECK TIMESTAMP

            assert wait_until(

                lambda: (
                    engine.get_status()["next_check"]
                    is not None
                )

            )

            print("Next check scheduling: PASSED")


            # TEST 7: ACTIVITY LOGS

            logs = engine.get_status()["logs"]

            assert any(

                log["level"] == "ALERT"

                for log in logs

            )

            print("Activity logging: PASSED")


        finally:

            if engine.get_status()["running"]:
                engine.stop()

            stopped = wait_until(

                lambda: (
                    engine.get_status()["state"]
                    == "Stopped"
                )

            )

            assert stopped


    print("Scheduler shutdown: PASSED")

    status = engine.get_status()

    print("\n========== SCHEDULER STATISTICS ==========")

    print("Monitoring State:", status["state"])

    print("Total Cycles:", status["total_cycles"])

    print("Successful Checks:", status["total_checks"])

    print("Security Alerts:", status["total_alerts"])

    print("Failed Checks:", status["failed_checks"])

    print("Last Check:", status["last_check"])

    print("Next Check:", status["next_check"])

    print("\n========================================")

    print("      ALL SCHEDULER TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    run_tests()
