
import sqlite3

from datetime import datetime

from detection import baseline_manager as bm


# ==========================================
# TIMESTAMP
# ==========================================

def timestamp():

    return datetime.now().isoformat(
        timespec="microseconds"
    )


# ==========================================
# INITIALIZE VERSION HISTORY TABLE
# ==========================================

def initialize_version_table():

    bm.initialize_baseline_table()

    connection = bm.get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS baseline_versions (

                version_id INTEGER PRIMARY KEY AUTOINCREMENT,

                baseline_id INTEGER NOT NULL,

                url TEXT NOT NULL,

                title TEXT NOT NULL,

                content TEXT NOT NULL,

                content_hash TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                archived_at TEXT NOT NULL,

                change_reason TEXT NOT NULL

            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_baseline_versions_url
            ON baseline_versions(url)
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# ARCHIVE EXISTING BASELINE
# ==========================================

def archive_baseline(connection, baseline, reason):

    cursor = connection.execute("""
        INSERT INTO baseline_versions (

            baseline_id,
            url,
            title,
            content,
            content_hash,
            created_at,
            updated_at,
            archived_at,
            change_reason

        )

        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

    """, (

        baseline["id"],
        baseline["url"],
        baseline["title"],
        baseline["content"],
        baseline["content_hash"],
        baseline["created_at"],
        baseline["updated_at"],
        timestamp(),
        reason

    ))

    return cursor.lastrowid


# ==========================================
# UPDATE BASELINE WITH VERSION HISTORY
# ==========================================

def update_trusted_baseline(
    url,
    title,
    content,
    approved=False,
    expected_hash=None
):

    if approved is not True:

        return {
            "status": "error",
            "message": "Explicit baseline approval is required."
        }

    url = bm.normalize_url(url)

    if not isinstance(title, str):

        raise ValueError("Invalid website title.")

    if not isinstance(content, str) or not content.strip():

        raise ValueError("Website content cannot be empty.")

    initialize_version_table()

    new_hash = bm.generate_hash(content)

    connection = bm.get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        baseline = connection.execute("""
            SELECT *
            FROM website_baselines
            WHERE url = ?
        """, (url,)).fetchone()

        if baseline is None:

            return {
                "status": "error",
                "message": "Baseline not found."
            }

        if (
            expected_hash is None
            or baseline["content_hash"] != expected_hash
        ):

            return {
                "status": "error",
                "message": (
                    "Baseline changed or was not reviewed. "
                    "Please retrieve it again."
                )
            }

        if (
            baseline["content_hash"] == new_hash
            and baseline["title"] == title
        ):

            return {
                "status": "unchanged",
                "message": "Baseline content is unchanged."
            }

        version_id = archive_baseline(
            connection,
            baseline,
            "Approved baseline update"
        )

        connection.execute("""
            UPDATE website_baselines

            SET title = ?,
                content = ?,
                content_hash = ?,
                updated_at = ?

            WHERE id = ?

        """, (

            title,
            content,
            new_hash,
            timestamp(),
            baseline["id"]

        ))

        connection.commit()

        return {

            "status": "success",

            "message": (
                "Trusted baseline updated. "
                "Previous version archived."
            ),

            "url": url,

            "archived_version_id": version_id,

            "content_hash": new_hash

        }

    except sqlite3.Error:

        connection.rollback()

        raise

    finally:

        connection.close()


# ==========================================
# DELETE BASELINE SAFELY
# ==========================================

def delete_trusted_baseline(
    url,
    approved=False,
    expected_hash=None
):

    if approved is not True:

        return {
            "status": "error",
            "message": "Deletion approval is required."
        }

    initialize_version_table()

    url = bm.normalize_url(url)

    connection = bm.get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        baseline = connection.execute("""
            SELECT *
            FROM website_baselines
            WHERE url = ?
        """, (url,)).fetchone()

        if baseline is None:

            return {
                "status": "error",
                "message": "Baseline not found."
            }

        if (
            expected_hash is None
            or baseline["content_hash"] != expected_hash
        ):

            return {
                "status": "error",
                "message": "Baseline changed. Review it again."
            }

        version_id = archive_baseline(
            connection,
            baseline,
            "Approved baseline deletion"
        )

        connection.execute("""
            DELETE FROM website_baselines
            WHERE id = ?
        """, (baseline["id"],))

        connection.commit()

        return {

            "status": "success",

            "message": (
                "Baseline removed from active monitoring. "
                "Archived version retained."
            ),

            "url": url,

            "archived_version_id": version_id

        }

    except sqlite3.Error:

        connection.rollback()

        raise

    finally:

        connection.close()


# ==========================================
# GET VERSION HISTORY
# ==========================================

def get_version_history(url=None):

    initialize_version_table()

    connection = bm.get_connection()

    try:

        if url is None:

            records = connection.execute("""
                SELECT *
                FROM baseline_versions
                ORDER BY version_id DESC
            """).fetchall()

        else:

            url = bm.normalize_url(url)

            records = connection.execute("""
                SELECT *
                FROM baseline_versions
                WHERE url = ?
                ORDER BY version_id DESC
            """, (url,)).fetchall()

        return [dict(record) for record in records]

    finally:

        connection.close()


# ==========================================
# RETRIEVE SPECIFIC VERSION
# ==========================================

def get_version(version_id):

    initialize_version_table()

    connection = bm.get_connection()

    try:

        record = connection.execute("""
            SELECT *
            FROM baseline_versions
            WHERE version_id = ?
        """, (version_id,)).fetchone()

        return dict(record) if record else None

    finally:

        connection.close()


# ==========================================
# RESTORE PREVIOUS BASELINE VERSION
# ==========================================

def restore_baseline_version(
    version_id,
    approved=False,
    expected_hash=None,
    expect_missing=False
):

    if approved is not True:

        return {
            "status": "error",
            "message": "Restoration approval is required."
        }

    initialize_version_table()

    connection = bm.get_connection()

    try:

        connection.execute("BEGIN IMMEDIATE")

        version = connection.execute("""
            SELECT *
            FROM baseline_versions
            WHERE version_id = ?
        """, (version_id,)).fetchone()

        if version is None:

            return {
                "status": "error",
                "message": "Archived version not found."
            }

        # Verify archived content integrity.

        verified_hash = bm.generate_hash(
            version["content"]
        )

        if verified_hash != version["content_hash"]:

            return {
                "status": "error",
                "message": "Archived content hash mismatch."
            }

        current = connection.execute("""
            SELECT *
            FROM website_baselines
            WHERE url = ?
        """, (version["url"],)).fetchone()

        if current:

            if (
                expect_missing
                or expected_hash is None
                or current["content_hash"] != expected_hash
            ):

                return {
                    "status": "error",
                    "message": "Current baseline changed. Review again."
                }

            if (
                current["content_hash"] == verified_hash
                and current["title"] == version["title"]
            ):

                return {
                    "status": "unchanged",
                    "message": "This version is already active."
                }

            archive_baseline(
                connection,
                current,
                f"Before restoring version {version_id}"
            )

            connection.execute("""
                UPDATE website_baselines

                SET title = ?,
                    content = ?,
                    content_hash = ?,
                    updated_at = ?

                WHERE id = ?

            """, (

                version["title"],
                version["content"],
                verified_hash,
                timestamp(),
                current["id"]

            ))

            baseline_id = current["id"]

        else:

            if expect_missing is not True:

                return {
                    "status": "error",
                    "message": "Confirm restoration of a deleted baseline."
                }

            cursor = connection.execute("""
                INSERT INTO website_baselines (

                    url,
                    title,
                    content,
                    content_hash,
                    created_at,
                    updated_at

                )

                VALUES (?, ?, ?, ?, ?, ?)

            """, (

                version["url"],
                version["title"],
                version["content"],
                verified_hash,
                timestamp(),
                timestamp()

            ))

            baseline_id = cursor.lastrowid

        connection.commit()

        return {

            "status": "success",

            "message": "Baseline version restored successfully.",

            "baseline_id": baseline_id,

            "version_id": version_id,

            "url": version["url"]

        }

    except sqlite3.Error:

        connection.rollback()

        raise

    finally:

        connection.close()


# ==========================================
# BASELINE MANAGEMENT STATISTICS
# ==========================================

def get_baseline_statistics():

    initialize_version_table()

    connection = bm.get_connection()

    try:

        active = connection.execute("""
            SELECT COUNT(*)
            FROM website_baselines
        """).fetchone()[0]

        versions = connection.execute("""
            SELECT COUNT(*)
            FROM baseline_versions
        """).fetchone()[0]

        archived_websites = connection.execute("""
            SELECT COUNT(DISTINCT url)
            FROM baseline_versions
        """).fetchone()[0]

        deleted = connection.execute("""
            SELECT COUNT(DISTINCT v.url)

            FROM baseline_versions v

            WHERE NOT EXISTS (

                SELECT 1
                FROM website_baselines b
                WHERE b.url = v.url

            )
        """).fetchone()[0]

        return {

            "active_baselines": active,

            "archived_versions": versions,

            "archived_websites": archived_websites,

            "deleted_websites": deleted

        }

    finally:

        connection.close()


# ==========================================
# DIRECT MODULE TEST
# ==========================================

if __name__ == "__main__":

    initialize_version_table()

    print("Baseline versioning engine initialized.")

    print(get_baseline_statistics())
