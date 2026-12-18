
from pathlib import Path
from tempfile import TemporaryDirectory

from detection import baseline_manager as bm


BASE_DIR = Path(__file__).resolve().parent

TEST_DIR = BASE_DIR / "test_pages"


def read_page(filename):

    return (TEST_DIR / filename).read_text(
        encoding="utf-8"
    )


def run_test():

    print("\n========================================")
    print("      WEB GUARD AI BASELINE TEST")
    print("========================================")

    legitimate = read_page("legitimate.html")

    updated = read_page("updated.html")

    defaced = read_page("defaced.html")

    url = "https://university.example"


    # TEST 1: INITIALIZE DATABASE

    bm.initialize_baseline_table()

    print("\n[1] Baseline table initialized.")


    # TEST 2: SAVE BASELINE

    result = bm.save_baseline(
        url=url,
        title="University Portal",
        content=legitimate
    )

    print("\n[2] Saving trusted baseline...")

    print("Status:", result["status"])

    print("Message:", result["message"])

    assert result["status"] == "success"


    # TEST 3: RETRIEVE BASELINE

    baseline = bm.get_baseline(url)

    assert baseline is not None

    print("\n[3] Retrieving baseline...")

    print("URL:", baseline["url"])

    print("Title:", baseline["title"])

    print("Hash:", baseline["content_hash"])

    print("Created At:", baseline["created_at"])


    # TEST 4: COMPARE UNCHANGED PAGE

    result = bm.compare_content_hash(
        url,
        legitimate
    )

    print("\n========== TEST CASE 1 ==========")

    print("Scenario: Unchanged Website")

    print("Content Changed:", result["changed"])

    print("Result:", result["message"])

    assert result["changed"] is False


    # TEST 5: COMPARE NORMAL UPDATE

    result = bm.compare_content_hash(
        url,
        updated
    )

    print("\n========== TEST CASE 2 ==========")

    print("Scenario: Normal Website Update")

    print("Content Changed:", result["changed"])

    print("Result:", result["message"])

    assert result["changed"] is True


    # TEST 6: COMPARE SIMULATED DEFACEMENT

    result = bm.compare_content_hash(
        url,
        defaced
    )

    print("\n========== TEST CASE 3 ==========")

    print("Scenario: Simulated Defacement")

    print("Content Changed:", result["changed"])

    print("Result:", result["message"])

    assert result["changed"] is True


    # TEST 7: DUPLICATE BASELINE PROTECTION

    duplicate = bm.save_baseline(
        url,
        "Modified Title",
        defaced
    )

    print("\n========== TEST CASE 4 ==========")

    print("Scenario: Duplicate Baseline")

    print("Result:", duplicate["message"])

    assert duplicate["status"] == "exists"

    assert bm.get_baseline(url)["content"] == legitimate


    # TEST 8: MISSING BASELINE

    missing = bm.compare_content_hash(
        "https://unknown.example",
        legitimate
    )

    print("\n========== TEST CASE 5 ==========")

    print("Scenario: Missing Baseline")

    print("Result:", missing["message"])

    assert missing["status"] == "no_baseline"


    # FINAL STATISTICS

    records = bm.get_all_baselines()

    print("\n========== BASELINE STATISTICS ==========")

    print("Total Registered Baselines:", len(records))

    print("\n========================================")

    print("       ALL BASELINE TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    original_db_path = bm.DB_PATH

    try:

        with TemporaryDirectory() as temp_dir:

            bm.DB_PATH = (
                Path(temp_dir) / "test_baselines.db"
            )

            run_test()

    finally:

        bm.DB_PATH = original_db_path
