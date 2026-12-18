
import sqlite3
import json
from pathlib import Path
from contextlib import closing


# Database file location
DB_PATH = Path(__file__).resolve().parent / "webguard.db"


# Establish database connection
def get_connection():

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# Create database and table
def init_db():

    with closing(get_connection()) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS scans (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                url TEXT NOT NULL,

                title TEXT,

                prediction TEXT NOT NULL,

                confidence REAL NOT NULL,

                risk_level TEXT,

                crawl_status TEXT,

                crawl_message TEXT,

                description TEXT,

                links_count INTEGER,

                forms_count INTEGER,

                scripts_count INTEGER,

                content TEXT,

                all_scores TEXT,

                defacement_status TEXT,

                scan_time TEXT NOT NULL

            )
        """)

        conn.commit()

    print("Database initialized successfully!")


# Store website scan result
def save_scan(result):

    with closing(get_connection()) as conn:

        cursor = conn.execute("""
            INSERT INTO scans (

                url,
                title,
                prediction,
                confidence,
                risk_level,
                crawl_status,
                crawl_message,
                description,
                links_count,
                forms_count,
                scripts_count,
                content,
                all_scores,
                defacement_status,
                scan_time

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            result["url"],
            result.get("title", ""),
            result["prediction"],
            result["confidence"],
            result["risk_level"],
            result["crawl_status"],
            result.get("crawl_message", ""),
            result.get("description", ""),
            result.get("links_count"),
            result.get("forms_count"),
            result.get("scripts_count"),
            result.get("content", ""),
            json.dumps(result.get("all_scores", {})),
            result.get("defacement_status", "Not verified"),
            result["scan_time"]

        ))

        conn.commit()

        scan_id = cursor.lastrowid

    return scan_id


# Retrieve all previous scans
def get_scan_history():

    with closing(get_connection()) as conn:

        rows = conn.execute("""
            SELECT * FROM scans
            ORDER BY id DESC
        """).fetchall()

        history = []

        for row in rows:

            record = dict(row)

            record["all_scores"] = json.loads(
                record["all_scores"] or "{}"
            )

            history.append(record)

    return history


# Retrieve individual scan
def get_scan_by_id(scan_id):

    with closing(get_connection()) as conn:

        row = conn.execute("""
            SELECT * FROM scans
            WHERE id = ?
        """, (scan_id,)).fetchone()

        if row is None:
            return None

        result = dict(row)

        result["all_scores"] = json.loads(
            result["all_scores"] or "{}"
        )

    return result


# Generate dashboard statistics
def get_statistics():

    with closing(get_connection()) as conn:

        row = conn.execute("""
            SELECT

                COUNT(*) AS total_scans,

                COUNT(CASE
                    WHEN prediction = 'Benign'
                    THEN 1
                END) AS benign,

                COUNT(CASE
                    WHEN prediction = 'Defacement'
                    THEN 1
                END) AS defacement,

                COUNT(CASE
                    WHEN prediction = 'Malware'
                    THEN 1
                END) AS malware,

                COUNT(CASE
                    WHEN prediction = 'Phishing'
                    THEN 1
                END) AS phishing,

                COUNT(CASE
                    WHEN risk_level = 'High'
                    THEN 1
                END) AS high_risk

            FROM scans

        """).fetchone()

        return dict(row)


# Delete individual scan
def delete_scan(scan_id):

    with closing(get_connection()) as conn:

        cursor = conn.execute("""
            DELETE FROM scans
            WHERE id = ?
        """, (scan_id,))

        conn.commit()

        return cursor.rowcount > 0


if __name__ == "__main__":

    init_db()

    print("Database location:", DB_PATH)
