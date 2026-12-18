
import json

from datetime import datetime

from detection import baseline_manager as bm

from detection.content_analyzer import analyze_content


# ==========================================
# INITIALIZE MONITORING DATABASE
# ==========================================

def initialize_monitoring_table():

    bm.initialize_baseline_table()

    connection = bm.get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS website_monitoring (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                url TEXT NOT NULL,

                detection_status TEXT NOT NULL,

                risk_level TEXT NOT NULL,

                similarity REAL,

                hash_changed INTEGER,

                title_changed INTEGER,

                suspicious_keywords TEXT NOT NULL,

                result_json TEXT NOT NULL,

                checked_at TEXT NOT NULL

            )
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# REGISTER TRUSTED WEBSITE CONTENT
# ==========================================

def register_website(
    url,
    title,
    content,
    approved=False
):

    if approved is not True:

        return {
            "status": "error",
            "message": (
                "Trusted content must be manually approved."
            )
        }

    return bm.save_baseline(
        url,
        title,
        content
    )


# ==========================================
# SAVE MONITORING RESULT
# ==========================================

def save_monitoring_result(url, result):

    initialize_monitoring_table()

    url = bm.normalize_url(url)

    timestamp = datetime.now().isoformat(
        timespec="seconds"
    )

    connection = bm.get_connection()

    try:

        cursor = connection.execute("""
            INSERT INTO website_monitoring (

                url,
                detection_status,
                risk_level,
                similarity,
                hash_changed,
                title_changed,
                suspicious_keywords,
                result_json,
                checked_at

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            url,

            result["status"],

            result["risk_level"],

            result.get("similarity"),

            result.get("hash_changed"),

            result.get("title_changed"),

            json.dumps(
                result.get("suspicious_keywords", [])
            ),

            json.dumps(result),

            timestamp

        ))

        connection.commit()

        return cursor.lastrowid

    finally:

        connection.close()


# ==========================================
# CHECK WEBSITE CONTENT AGAINST BASELINE
# ==========================================

def monitor_content(url, current_html):

    url = bm.normalize_url(url)

    baseline = bm.get_baseline(url)

    if baseline is None:

        return {

            "status": "No Baseline",

            "risk_level": "Unknown",

            "message": (
                "Register a trusted baseline first."
            )

        }

    if (
        not isinstance(current_html, str)
        or not current_html.strip()
    ):

        return {

            "status": "Content Unavailable",

            "risk_level": "Unknown",

            "message": (
                "Current webpage content is unavailable."
            )

        }

    result = analyze_content(

        baseline["content"],

        current_html

    )

    result["url"] = url

    result["baseline_id"] = baseline["id"]

    result["alert_required"] = (

        result["risk_level"] == "High"

    )

    result["checked_at"] = datetime.now().isoformat(
        timespec="seconds"
    )

    monitoring_id = save_monitoring_result(
        url,
        result
    )

    result["monitoring_id"] = monitoring_id

    return result


# ==========================================
# GET MONITORING HISTORY
# ==========================================

def get_monitoring_history(url=None):

    initialize_monitoring_table()

    connection = bm.get_connection()

    try:

        if url:

            url = bm.normalize_url(url)

            rows = connection.execute("""
                SELECT *
                FROM website_monitoring
                WHERE url = ?
                ORDER BY id DESC
            """, (url,)).fetchall()

        else:

            rows = connection.execute("""
                SELECT *
                FROM website_monitoring
                ORDER BY id DESC
            """).fetchall()

        records = []

        for row in rows:

            record = dict(row)

            record["suspicious_keywords"] = json.loads(
                record["suspicious_keywords"]
            )

            record["result"] = json.loads(
                record.pop("result_json")
            )

            records.append(record)

        return records

    finally:

        connection.close()


# ==========================================
# GET HIGH-RISK MONITORING ALERTS
# ==========================================

def get_security_alerts():

    records = get_monitoring_history()

    return [

        record

        for record in records

        if record["risk_level"] == "High"

    ]


# ==========================================
# MONITORING STATISTICS
# ==========================================

def get_monitoring_statistics():

    records = get_monitoring_history()

    baselines = bm.get_all_baselines()

    return {

        "registered_websites": len(baselines),

        "total_checks": len(records),

        "unchanged_websites": sum(

            record["detection_status"]
            == "No Changes Detected"

            for record in records

        ),

        "potential_defacements": sum(

            record["detection_status"]
            == "Potential Defacement"

            for record in records

        ),

        "high_risk_alerts": sum(

            record["risk_level"] == "High"

            for record in records

        ),

        "medium_risk_checks": sum(

            record["risk_level"] == "Medium"

            for record in records

        ),

        "low_risk_checks": sum(

            record["risk_level"] == "Low"

            for record in records

        )

    }


# ==========================================
# DIRECT MODULE TEST
# ==========================================

if __name__ == "__main__":

    initialize_monitoring_table()

    print(
        "Website monitoring database initialized!"
    )

    print("\nMonitoring Statistics:")

    for key, value in (
        get_monitoring_statistics().items()
    ):

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )
