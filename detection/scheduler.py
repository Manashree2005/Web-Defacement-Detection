
from threading import Thread, Event, Lock
from datetime import datetime, timedelta
from collections import deque

from detection import baseline_manager as bm
from detection.live_monitor import check_live_website
from notifications.email_alert import email_manager


class MonitoringScheduler:

    def __init__(self):

        self._lock = Lock()
        self._stop_event = Event()
        self._thread = None

        self.interval = 5

        self.last_check = None
        self.next_check = None

        self.total_cycles = 0
        self.total_checks = 0
        self.total_alerts = 0
        self.failed_checks = 0

        self.logs = deque(maxlen=100)


    # ==========================================
    # ACTIVITY LOGGING
    # ==========================================

    def add_log(self, message, level="INFO"):

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        record = {
            "timestamp": timestamp,
            "level": level,
            "message": message
        }

        with self._lock:
            self.logs.appendleft(record)

        print(
            f"[{timestamp}] [{level}] {message}"
        )


    # ==========================================
    # START AUTOMATIC MONITORING
    # ==========================================

    def start(self, interval=5):

        if (
            type(interval) is not int
            or not 1 <= interval <= 1440
        ):

            return {
                "status": "error",
                "message": (
                    "Interval must be between "
                    "1 and 1440 minutes."
                )
            }

        with self._lock:

            if (
                self._thread is not None
                and self._thread.is_alive()
            ):

                return {
                    "status": "error",
                    "message": (
                        "Monitoring is already running "
                        "or stopping."
                    )
                }

            self.interval = interval

            self._stop_event.clear()

            self.next_check = (
                datetime.now().isoformat(
                    timespec="seconds"
                )
            )

            self._thread = Thread(
                target=self._monitoring_loop,
                daemon=True,
                name="WebGuardMonitor"
            )

            self._thread.start()

        self.add_log(
            f"Automatic monitoring started. "
            f"Interval: {interval} minute(s)."
        )

        return {
            "status": "success",
            "message": "Automatic monitoring started."
        }


    # ==========================================
    # STOP AUTOMATIC MONITORING
    # ==========================================

    def stop(self):

        with self._lock:

            if (
                self._thread is None
                or not self._thread.is_alive()
            ):

                return {
                    "status": "error",
                    "message": "Monitoring is not running."
                }

            self._stop_event.set()

            self.next_check = None

        self.add_log(
            "Stop requested. Finishing any active check.",
            "WARNING"
        )

        return {
            "status": "success",
            "message": "Monitoring stop requested."
        }


    # ==========================================
    # CHECK REGISTERED WEBSITES
    # ==========================================

    def _run_cycle(self):

        baselines = bm.get_all_baselines()

        self.add_log(
            f"Found {len(baselines)} registered website(s)."
        )

        for baseline in baselines:

            if self._stop_event.is_set():
                break

            url = baseline["url"]

            self.add_log(f"Checking website: {url}")

            try:

                result = check_live_website(url)

                status = result.get(
                    "status", "Unknown"
                )

                risk = result.get(
                    "risk_level", "Unknown"
                )

                similarity = result.get("similarity")

                similarity_text = (
                    f"{similarity}%"
                    if similarity is not None
                    else "Unavailable"
                )

                recorded = (
                    result.get("monitoring_id")
                    is not None
                )

                with self._lock:

                    if recorded:
                        self.total_checks += 1
                    else:
                        self.failed_checks += 1

                    if recorded and risk == "High":
                        self.total_alerts += 1

                # ----------------------------------
                # FAILED OR UNRECORDED CHECK
                # ----------------------------------

                if not recorded:

                    self.add_log(
                        f"{url}: {status}",
                        "WARNING"
                    )

                # ----------------------------------
                # HIGH-RISK SECURITY ALERT
                # ----------------------------------

                elif risk == "High":

                    self.add_log(
                        f"SECURITY ALERT: {url} | "
                        f"{status} | "
                        f"Similarity: {similarity_text}",
                        "ALERT"
                    )

                    # Send email notification.

                    try:

                        email_result = (
                            email_manager.send_security_alert(
                                url,
                                result
                            )
                        )

                        if email_result["status"] == "success":

                            self.add_log(
                                "Security alert email accepted by SMTP.",
                                "SUCCESS"
                            )

                        elif email_result["status"] == "skipped":

                            self.add_log(
                                email_result["message"],
                                "INFO"
                            )

                        else:

                            self.add_log(
                                email_result["message"],
                                "WARNING"
                            )

                    except Exception:

                        self.add_log(
                            "Email notification failed. "
                            "Website monitoring will continue.",
                            "WARNING"
                        )

                # ----------------------------------
                # OTHER RECORDED RESULTS
                # ----------------------------------

                else:

                    self.add_log(
                        f"{url} | {status} | "
                        f"Risk: {risk} | "
                        f"Similarity: {similarity_text}",
                        "SUCCESS"
                    )

            except Exception as error:

                with self._lock:
                    self.failed_checks += 1

                self.add_log(
                    f"Check failed for {url}: {error}",
                    "ERROR"
                )

        with self._lock:

            self.total_cycles += 1

            self.last_check = (
                datetime.now().isoformat(
                    timespec="seconds"
                )
            )


    # ==========================================
    # BACKGROUND MONITORING LOOP
    # ==========================================

    def _monitoring_loop(self):

        try:

            while not self._stop_event.is_set():

                with self._lock:
                    self.next_check = None

                self.add_log(
                    "Starting scheduled monitoring cycle."
                )

                try:

                    self._run_cycle()

                except Exception as error:

                    self.add_log(
                        f"Monitoring cycle failed: {error}",
                        "ERROR"
                    )

                if self._stop_event.is_set():
                    break

                with self._lock:

                    interval_seconds = (
                        self.interval * 60
                    )

                    self.next_check = (
                        datetime.now()
                        + timedelta(
                            seconds=interval_seconds
                        )
                    ).isoformat(timespec="seconds")

                self.add_log(
                    f"Next cycle in {self.interval} minute(s)."
                )

                if self._stop_event.wait(
                    interval_seconds
                ):
                    break

        finally:

            with self._lock:
                self.next_check = None

            self.add_log(
                "Automatic monitoring stopped."
            )


    # ==========================================
    # GET SCHEDULER STATUS
    # ==========================================

    def get_status(self):

        with self._lock:

            alive = (
                self._thread is not None
                and self._thread.is_alive()
            )

            if alive and self._stop_event.is_set():
                state = "Stopping"

            elif alive:
                state = "Running"

            else:
                state = "Stopped"

            return {

                "running": (
                    alive
                    and not self._stop_event.is_set()
                ),

                "state": state,

                "interval": self.interval,

                "last_check": self.last_check,

                "next_check": self.next_check,

                "total_cycles": self.total_cycles,

                "total_checks": self.total_checks,

                "total_alerts": self.total_alerts,

                "failed_checks": self.failed_checks,

                "logs": list(self.logs)

            }


# ==========================================
# SHARED SCHEDULER INSTANCE
# ==========================================

scheduler = MonitoringScheduler()
