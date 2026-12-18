
import sqlite3
import hashlib

from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "webguard.db"


def get_connection():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# INITIALIZE BASELINE TABLE
# ==========================================

def initialize_baseline_table():

    connection = get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS website_baselines (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                url TEXT UNIQUE NOT NULL,

                title TEXT NOT NULL,

                content TEXT NOT NULL,

                content_hash TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL

            )
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# NORMALIZE WEBSITE URL
# ==========================================

def normalize_url(url):

    if not isinstance(url, str):
        raise ValueError("Invalid website URL.")

    url = url.strip()

    if not url:
        raise ValueError("Website URL cannot be empty.")

    if "://" not in url:
        url = "https://" + url

    parts = urlsplit(url)

    if parts.scheme.lower() not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS are supported.")

    if not parts.hostname:
        raise ValueError("Invalid website hostname.")

    if parts.username or parts.password:
        raise ValueError("URL credentials are not allowed.")

    return urlunsplit((

        parts.scheme.lower(),

        parts.netloc.lower(),

        parts.path or "/",

        parts.query,

        ""

    ))


# ==========================================
# GENERATE CONTENT HASH
# ==========================================

def generate_hash(content):

    if not isinstance(content, str):
        raise ValueError("Content must be a string.")

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


# ==========================================
# SAVE TRUSTED BASELINE
# ==========================================

def save_baseline(url, title, content):

    initialize_baseline_table()

    url = normalize_url(url)

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Website content cannot be empty.")

    if not isinstance(title, str):
        raise ValueError("Website title must be a string.")

    content_hash = generate_hash(content)

    timestamp = datetime.now().isoformat(
        timespec="seconds"
    )

    connection = get_connection()

    try:

        existing = connection.execute(
            """
            SELECT id
            FROM website_baselines
            WHERE url = ?
            """,
            (url,)
        ).fetchone()

        if existing:

            return {
                "status": "exists",
                "message": "Baseline already exists.",
                "id": existing["id"]
            }

        cursor = connection.execute(
            """
            INSERT INTO website_baselines (
                url,
                title,
                content,
                content_hash,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                url,
                title,
                content,
                content_hash,
                timestamp,
                timestamp
            )
        )

        connection.commit()

        return {
            "status": "success",
            "message": "Trusted baseline saved successfully.",
            "id": cursor.lastrowid,
            "url": url,
            "content_hash": content_hash
        }

    finally:

        connection.close()


# ==========================================
# RETRIEVE BASELINE
# ==========================================

def get_baseline(url):

    initialize_baseline_table()

    url = normalize_url(url)

    connection = get_connection()

    try:

        baseline = connection.execute(
            """
            SELECT *
            FROM website_baselines
            WHERE url = ?
            """,
            (url,)
        ).fetchone()

        return dict(baseline) if baseline else None

    finally:

        connection.close()


# ==========================================
# GET ALL REGISTERED BASELINES
# ==========================================

def get_all_baselines():

    initialize_baseline_table()

    connection = get_connection()

    try:

        records = connection.execute("""
            SELECT *
            FROM website_baselines
            ORDER BY created_at DESC, id DESC
        """).fetchall()

        return [dict(record) for record in records]

    finally:

        connection.close()


# ==========================================
# UPDATE TRUSTED BASELINE
# ==========================================

def update_baseline(url, title, content):

    initialize_baseline_table()

    url = normalize_url(url)

    if not isinstance(content, str) or not content.strip():
        raise ValueError("Website content cannot be empty.")

    if not isinstance(title, str):
        raise ValueError("Website title must be a string.")

    content_hash = generate_hash(content)

    timestamp = datetime.now().isoformat(
        timespec="seconds"
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            UPDATE website_baselines

            SET title = ?,
                content = ?,
                content_hash = ?,
                updated_at = ?

            WHERE url = ?
            """,
            (
                title,
                content,
                content_hash,
                timestamp,
                url
            )
        )

        connection.commit()

        if cursor.rowcount == 0:

            return {
                "status": "error",
                "message": "Baseline not found."
            }

        return {
            "status": "success",
            "message": "Trusted baseline updated.",
            "content_hash": content_hash
        }

    finally:

        connection.close()


# ==========================================
# DELETE BASELINE
# ==========================================

def delete_baseline(url):

    initialize_baseline_table()

    url = normalize_url(url)

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            DELETE FROM website_baselines
            WHERE url = ?
            """,
            (url,)
        )

        connection.commit()

        if cursor.rowcount == 0:

            return {
                "status": "error",
                "message": "Baseline not found."
            }

        return {
            "status": "success",
            "message": "Baseline deleted successfully."
        }

    finally:

        connection.close()


# ==========================================
# COMPARE CURRENT CONTENT HASH
# ==========================================

def compare_content_hash(url, current_content):

    baseline = get_baseline(url)

    if baseline is None:

        return {
            "status": "no_baseline",
            "message": "No trusted baseline registered."
        }

    if not isinstance(current_content, str) or not current_content.strip():

        return {
            "status": "unavailable",
            "message": "Current webpage content unavailable."
        }

    current_hash = generate_hash(current_content)

    changed = (
        baseline["content_hash"] != current_hash
    )

    return {
        "status": "success",

        "changed": changed,

        "baseline_hash": baseline["content_hash"],

        "current_hash": current_hash,

        "message": (
            "Website content has changed."
            if changed
            else "No content changes detected."
        )
    }


# ==========================================
# DIRECT MODULE TEST
# ==========================================

if __name__ == "__main__":

    initialize_baseline_table()

    print("Baseline database initialized successfully!")

    print("Database location:", DB_PATH)

    print(
        "Registered baselines:",
        len(get_all_baselines())
    )
