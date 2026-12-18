
from pathlib import Path
from tempfile import TemporaryDirectory

from detection import baseline_manager as bm
from detection import baseline_versions as bv


URL = "https://university.example/"

ORIGINAL = """
<html>
<head>
    <title>University Portal</title>
</head>
<body>
    <h1>Welcome to University</h1>
    <p>Admissions are open.</p>
</body>
</html>
"""

UPDATED = """
<html>
<head>
    <title>University Portal</title>
</head>
<body>
    <h1>Welcome to University</h1>
    <p>Admissions are open.</p>
    <p>New examination schedule announced.</p>
</body>
</html>
"""


def run_tests():

    original_db_path = bm.DB_PATH

    try:

        with TemporaryDirectory() as directory:

            bm.DB_PATH = (
                Path(directory) / "test_versions.db"
            )

            bv.initialize_version_table()

            print("=" * 60)
            print("WEB GUARD AI - BASELINE VERSION TEST")
            print("=" * 60)

            # ==================================
            # TEST 1: REGISTER BASELINE
            # ==================================

            result = bm.save_baseline(
                URL,
                "University Portal",
                ORIGINAL
            )

            assert result["status"] == "success"

            baseline = bm.get_baseline(URL)

            original_hash = baseline["content_hash"]

            print("[PASS] Original baseline registered.")


            # ==================================
            # TEST 2: REJECT UNAPPROVED UPDATE
            # ==================================

            result = bv.update_trusted_baseline(
                URL,
                "University Portal",
                UPDATED,
                approved=False,
                expected_hash=original_hash
            )

            assert result["status"] == "error"

            assert (
                bm.get_baseline(URL)["content"]
                == ORIGINAL
            )

            print("[PASS] Unapproved update rejected.")


            # ==================================
            # TEST 3: APPROVED UPDATE
            # ==================================

            result = bv.update_trusted_baseline(
                URL,
                "University Portal",
                UPDATED,
                approved=True,
                expected_hash=original_hash
            )

            assert result["status"] == "success"

            assert (
                bm.get_baseline(URL)["content"]
                == UPDATED
            )

            print("[PASS] Approved baseline updated.")


            # ==================================
            # TEST 4: VERSION HISTORY
            # ==================================

            versions = bv.get_version_history(URL)

            assert len(versions) == 1

            assert versions[0]["content"] == ORIGINAL

            original_version_id = versions[0]["version_id"]

            print("[PASS] Original version archived.")


            # ==================================
            # TEST 5: STALE APPROVAL
            # ==================================

            result = bv.update_trusted_baseline(
                URL,
                "University Portal",
                ORIGINAL,
                approved=True,
                expected_hash=original_hash
            )

            assert result["status"] == "error"

            print("[PASS] Stale approval rejected.")


            # ==================================
            # TEST 6: RESTORE ORIGINAL VERSION
            # ==================================

            current_hash = bm.get_baseline(
                URL
            )["content_hash"]

            result = bv.restore_baseline_version(
                original_version_id,
                approved=True,
                expected_hash=current_hash
            )

            assert result["status"] == "success"

            assert (
                bm.get_baseline(URL)["content"]
                == ORIGINAL
            )

            assert len(
                bv.get_version_history(URL)
            ) == 2

            print("[PASS] Previous version restored.")


            # ==================================
            # TEST 7: REJECT UNAPPROVED DELETION
            # ==================================

            result = bv.delete_trusted_baseline(
                URL,
                approved=False
            )

            assert result["status"] == "error"

            assert bm.get_baseline(URL) is not None

            print("[PASS] Unapproved deletion rejected.")


            # ==================================
            # TEST 8: SAFE DELETION
            # ==================================

            result = bv.delete_trusted_baseline(
                URL,
                approved=True,
                expected_hash=original_hash
            )

            assert result["status"] == "success"

            assert bm.get_baseline(URL) is None

            deleted_version_id = result[
                "archived_version_id"
            ]

            print("[PASS] Baseline deleted and archived.")


            # ==================================
            # TEST 9: RESTORE DELETED BASELINE
            # ==================================

            result = bv.restore_baseline_version(
                deleted_version_id,
                approved=True,
                expect_missing=True
            )

            assert result["status"] == "success"

            assert (
                bm.get_baseline(URL)["content"]
                == ORIGINAL
            )

            print("[PASS] Deleted baseline recovered.")


            # ==================================
            # TEST 10: STATISTICS
            # ==================================

            statistics = bv.get_baseline_statistics()

            assert statistics["active_baselines"] == 1

            assert statistics["archived_versions"] == 3

            assert statistics["deleted_websites"] == 0

            print("[PASS] Baseline statistics verified.")

            print("\nFINAL STATISTICS")

            for key, value in statistics.items():

                print(f"{key}: {value}")

            print("\n" + "=" * 60)

            print("ALL BASELINE VERSION TESTS PASSED")

            print("=" * 60)

    finally:

        bm.DB_PATH = original_db_path


if __name__ == "__main__":

    run_tests()
