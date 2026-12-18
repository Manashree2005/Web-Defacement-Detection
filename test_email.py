
import sys

from unittest.mock import patch

from notifications.email_alert import EmailAlertManager


def run_tests():

    manager = EmailAlertManager()

    manager.enabled = True

    manager.sender = "sender@example.com"

    manager.receiver = "receiver@example.com"

    manager.password = "mock-password"

    manager.cooldown = "30"

    manager.port = "465"

    print("\n========================================")
    print(" WEB GUARD AI EMAIL ALERT SYSTEM")
    print("========================================")

    url = "https://university.example"

    safe_result = {

        "monitoring_id": 1,

        "status": "No Changes Detected",

        "risk_level": "Low",

        "similarity": 100.0

    }

    dangerous_result = {

        "monitoring_id": 2,

        "status": "Potential Defacement",

        "risk_level": "High",

        "similarity": 0.0,

        "hash_changed": True,

        "title_changed": True,

        "suspicious_keywords": [

            "hacked by",

            "website hacked"

        ]

    }

    with patch.object(

        manager,

        "send_email",

        return_value={

            "status": "success",

            "message": "Simulated email delivery."

        }

    ) as mock_send:

        # TEST 1

        result = manager.send_security_alert(

            url,

            safe_result

        )

        assert result["status"] == "skipped"

        assert mock_send.call_count == 0

        print("\nLow-risk alert prevention: PASSED")


        # TEST 2

        result = manager.send_security_alert(

            url,

            dangerous_result

        )

        assert result["status"] == "success"

        assert mock_send.call_count == 1

        print("High-risk alert generation: PASSED")


        # TEST 3

        result = manager.send_security_alert(

            url,

            dangerous_result

        )

        assert result["status"] == "skipped"

        assert mock_send.call_count == 1

        print("Duplicate alert cooldown: PASSED")


        # TEST 4

        result = manager.send_security_alert(

            "https://college.example",

            dangerous_result

        )

        assert result["status"] == "success"

        assert mock_send.call_count == 2

        print("Independent website alerts: PASSED")


        # TEST 5

        manager.enabled = False

        result = manager.send_security_alert(

            "https://disabled.example",

            dangerous_result

        )

        assert result["status"] == "skipped"

        print("Disabled email protection: PASSED")


        # TEST 6

        manager.enabled = True

        unrecorded = dict(dangerous_result)

        unrecorded.pop("monitoring_id")

        result = manager.send_security_alert(

            url,

            unrecorded

        )

        assert result["status"] == "skipped"

        print("Unrecorded alert prevention: PASSED")


        # TEST 7

        mock_send.return_value = {

            "status": "error",

            "message": "Simulated connection failure."

        }

        result = manager.send_security_alert(

            "https://failure.example",

            dangerous_result

        )

        assert result["status"] == "error"

        mock_send.return_value = {

            "status": "success",

            "message": "Simulated retry successful."

        }

        result = manager.send_security_alert(

            "https://failure.example",

            dangerous_result

        )

        assert result["status"] == "success"

        print("Failed delivery retry: PASSED")


    print("\n========================================")

    print("       ALL EMAIL LOGIC TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    if "--send" in sys.argv:

        manager = EmailAlertManager()

        print("\nSending actual test email...")

        result = manager.send_test_email()

        print("Status:", result["status"])

        print("Message:", result["message"])

    else:

        run_tests()
