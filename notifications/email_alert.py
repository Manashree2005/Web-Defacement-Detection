
import os
import ssl
import smtplib
import time

from datetime import datetime
from email.message import EmailMessage
from html import escape
from pathlib import Path
from threading import Lock

from dotenv import load_dotenv


# ==========================================
# LOAD CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class EmailAlertManager:

    def __init__(self):

        self.enabled = (
            os.getenv("EMAIL_ENABLED", "false").lower()
            == "true"
        )

        self.host = os.getenv(
            "SMTP_HOST", "smtp.gmail.com"
        )

        self.port = os.getenv("SMTP_PORT", "465")

        self.sender = os.getenv("SMTP_EMAIL", "")

        self.password = os.getenv("SMTP_PASSWORD", "")

        self.receiver = os.getenv("ALERT_RECEIVER", "")

        self.cooldown = os.getenv(
            "ALERT_COOLDOWN_MINUTES", "30"
        )

        self._lock = Lock()

        self._last_alerts = {}

        self._pending = set()


    # ==========================================
    # VALIDATE CONFIGURATION
    # ==========================================

    def validate_config(self):

        if not self.enabled:

            return False, "Email alerts are disabled."

        if not all([
            self.sender,
            self.password,
            self.receiver
        ]):

            return False, "Email configuration is incomplete."

        try:

            port = int(self.port)

            cooldown = int(self.cooldown)

            if not 1 <= port <= 65535:
                raise ValueError()

            if cooldown < 0:
                raise ValueError()

        except ValueError:

            return False, "Invalid email configuration."

        return True, "Email configuration is valid."


    # ==========================================
    # SEND EMAIL
    # ==========================================

    def send_email(self, subject, plain_text, html_body):

        valid, message = self.validate_config()

        if not valid:

            return {
                "status": "skipped",
                "message": message
            }

        try:

            email = EmailMessage()

            email["Subject"] = subject

            email["From"] = self.sender

            email["To"] = self.receiver

            email.set_content(plain_text)

            email.add_alternative(
                html_body,
                subtype="html"
            )

            context = ssl.create_default_context()

            with smtplib.SMTP_SSL(

                self.host,

                int(self.port),

                context=context,

                timeout=15

            ) as server:

                server.login(
                    self.sender,
                    self.password
                )

                refused = server.send_message(email)

                if refused:

                    return {
                        "status": "error",
                        "message": "Recipient rejected."
                    }

            return {
                "status": "success",
                "message": "Email accepted by SMTP server."
            }

        except smtplib.SMTPAuthenticationError:

            return {
                "status": "error",
                "message": "Email authentication failed."
            }

        except (smtplib.SMTPException, OSError):

            return {
                "status": "error",
                "message": "Email delivery connection failed."
            }

        except Exception:

            return {
                "status": "error",
                "message": "Unexpected email delivery error."
            }


    # ==========================================
    # GENERATE SECURITY ALERT
    # ==========================================

    def send_security_alert(self, url, result):

        if result.get("risk_level") != "High":

            return {
                "status": "skipped",
                "message": "Not a high-risk result."
            }

        if result.get("monitoring_id") is None:

            return {
                "status": "skipped",
                "message": "Monitoring result not recorded."
            }

        valid, message = self.validate_config()

        if not valid:

            return {
                "status": "skipped",
                "message": message
            }

        now = time.monotonic()

        cooldown_seconds = int(self.cooldown) * 60

        with self._lock:

            previous = self._last_alerts.get(url)

            if url in self._pending:

                return {
                    "status": "skipped",
                    "message": "Alert already being sent."
                }

            if (
                previous is not None
                and now - previous < cooldown_seconds
            ):

                return {
                    "status": "skipped",
                    "message": "Alert cooldown active."
                }

            self._pending.add(url)

        try:

            status = result.get(
                "status", "Potential Defacement"
            )

            similarity = result.get("similarity")

            similarity_text = (
                f"{similarity}%"
                if similarity is not None
                else "Unavailable"
            )

            phrases = result.get(
                "suspicious_keywords",
                result.get("suspicious_phrases", [])
            )

            if isinstance(phrases, (list, tuple)):

                keywords = ", ".join(
                    str(item) for item in phrases
                ) or "None"

            else:

                keywords = str(phrases or "None")

            timestamp = datetime.now().astimezone().isoformat(
                timespec="seconds"
            )

            def flag(value):

                if value is True:
                    return "Yes"

                if value is False:
                    return "No"

                return "Unavailable"

            details = {

                "Website": url,

                "Detection Status": status,

                "Risk Level": "HIGH",

                "Content Similarity": similarity_text,

                "Hash Changed": flag(
                    result.get("hash_changed")
                ),

                "Title Changed": flag(
                    result.get("title_changed")
                ),

                "Suspicious Phrases": keywords,

                "Detection Time": timestamp

            }

            plain_text = (
                "WEB GUARD AI SECURITY ALERT\n\n"
                + "\n".join(
                    f"{key}: {value}"
                    for key, value in details.items()
                )
                + "\n\nVerify whether the changes "
                  "were authorized."
            )

            rows = ""

            for key, value in details.items():

                rows += f"""
                <tr>
                    <td style="
                        padding:12px;
                        color:#94a3b8;
                        border-bottom:1px solid #26354a;
                    ">
                        {escape(str(key))}
                    </td>

                    <td style="
                        padding:12px;
                        color:#e2e8f0;
                        border-bottom:1px solid #26354a;
                        overflow-wrap:anywhere;
                    ">
                        {escape(str(value))}
                    </td>
                </tr>
                """

            html_body = f"""
            <!DOCTYPE html>
            <html>
            <body style="
                margin:0;
                padding:25px;
                background:#080e19;
                color:#e2e8f0;
                font-family:Arial,sans-serif;
            ">

                <div style="
                    max-width:650px;
                    margin:auto;
                    padding:25px;
                    background:#111c2d;
                    border:1px solid #26354a;
                    border-radius:15px;
                ">

                    <h1 style="color:#22d3ee;">
                        WEB GUARD AI
                    </h1>

                    <p style="color:#94a3b8;">
                        INTELLIGENT CYBERSECURITY SYSTEM
                    </p>

                    <hr style="
                        border:0;
                        border-top:1px solid #26354a;
                    ">

                    <h2 style="color:#fb7185;">
                        SECURITY ALERT
                    </h2>

                    <p>
                        A high-risk website content
                        modification has been detected.
                    </p>

                    <table style="
                        width:100%;
                        border-collapse:collapse;
                        background:#080e19;
                    ">

                        {rows}

                    </table>

                    <h3 style="color:#fbbf24;">
                        Recommended Action
                    </h3>

                    <p>
                        Review the website integrity report.
                        Verify whether the changes were
                        authorized before declaring a
                        confirmed security incident.
                    </p>

                    <hr style="
                        border:0;
                        border-top:1px solid #26354a;
                    ">

                    <p style="
                        font-size:12px;
                        color:#94a3b8;
                    ">
                        Automated notification generated
                        by WEB GUARD AI.
                    </p>

                </div>

            </body>
            </html>
            """

            response = self.send_email(

                "WEB GUARD AI - High Risk Security Alert",

                plain_text,

                html_body

            )

            if response["status"] == "success":

                with self._lock:

                    self._last_alerts[url] = (
                        time.monotonic()
                    )

            return response

        finally:

            with self._lock:

                self._pending.discard(url)


    # ==========================================
    # SEND TEST EMAIL
    # ==========================================

    def send_test_email(self):

        plain_text = (
            "WEB GUARD AI Email Configuration Test\n\n"
            "Your email notification system is working."
        )

        html_body = """
        <html>
        <body style="
            background:#080e19;
            color:#e2e8f0;
            padding:30px;
            font-family:Arial,sans-serif;
        ">

            <h1 style="color:#22d3ee;">
                WEB GUARD AI
            </h1>

            <h2 style="color:#4ade80;">
                Email Configuration Test
            </h2>

            <p>
                Your email notification system has
                successfully generated this test message.
            </p>

            <p>
                This is a test, not a security incident.
            </p>

        </body>
        </html>
        """

        return self.send_email(

            "WEB GUARD AI - Test Email",

            plain_text,

            html_body

        )


# Shared email alert manager

email_manager = EmailAlertManager()
