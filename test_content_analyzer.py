
from pathlib import Path

from detection.content_analyzer import analyze_content


BASE_DIR = Path(__file__).resolve().parent

TEST_DIR = BASE_DIR / "test_pages"


def read_page(filename):

    return (TEST_DIR / filename).read_text(
        encoding="utf-8"
    )


def display_result(name, result):

    print("\n========================================")

    print("SCENARIO:", name)

    print("========================================")

    print("Detection Status:", result["status"])

    print("Risk Level:", result["risk_level"])

    print("Text Similarity:", result["similarity"], "%")

    print(
        "Similarity Distance:",
        result["change_percentage"],
        "%"
    )

    print("Hash Changed:", result["hash_changed"])

    print("Title Changed:", result["title_changed"])

    print("Original Title:", result["original_title"])

    print("Current Title:", result["current_title"])

    print(
        "Original Word Count:",
        result["original_word_count"]
    )

    print(
        "Current Word Count:",
        result["current_word_count"]
    )

    print("\nSuspicious Phrases:")

    if result["suspicious_keywords"]:

        for keyword in result["suspicious_keywords"]:

            print(" -", keyword)

    else:

        print(" None")

    print("\nAdded Content:")

    if result["added_content"]:

        for content in result["added_content"]:

            print(" +", content)

    else:

        print(" None")

    print("\nRemoved Content:")

    if result["removed_content"]:

        for content in result["removed_content"]:

            print(" -", content)

    else:

        print(" None")

    print("\nAnalysis:", result["message"])


def run_tests():

    print("\n========================================")

    print(" WEB GUARD AI INTELLIGENT DETECTION")

    print("========================================")

    legitimate = read_page("legitimate.html")

    updated = read_page("updated.html")

    defaced = read_page("defaced.html")


    # TEST 1: UNCHANGED WEBSITE

    unchanged_result = analyze_content(
        legitimate,
        legitimate
    )

    display_result(
        "Unchanged Website",
        unchanged_result
    )

    assert unchanged_result["similarity"] == 100.0

    assert unchanged_result["hash_changed"] is False

    assert unchanged_result["status"] == (
        "No Changes Detected"
    )


    # TEST 2: NORMAL WEBSITE UPDATE

    updated_result = analyze_content(
        legitimate,
        updated
    )

    display_result(
        "Normal Website Update",
        updated_result
    )

    assert updated_result["hash_changed"] is True

    assert updated_result["title_changed"] is False

    assert not updated_result["suspicious_keywords"]

    assert updated_result["similarity"] < 100


    # TEST 3: SIMULATED DEFACEMENT

    defaced_result = analyze_content(
        legitimate,
        defaced
    )

    display_result(
        "Simulated Defacement",
        defaced_result
    )

    assert defaced_result["hash_changed"] is True

    assert defaced_result["title_changed"] is True

    assert defaced_result["risk_level"] == "High"

    assert defaced_result["status"] == (
        "Potential Defacement"
    )

    assert "hacked by" in (
        defaced_result["suspicious_keywords"]
    )

    assert (
        defaced_result["similarity"]
        < updated_result["similarity"]
    )


    # TEST 4: EXISTING SUSPICIOUS PHRASE

    article = """
    <title>Cybersecurity News</title>
    <p>A website hacked by criminals was restored.</p>
    """

    article_result = analyze_content(
        article,
        article
    )

    assert not article_result["suspicious_keywords"]

    print("\nExisting phrase protection: PASSED")


    # TEST 5: MISSING READABLE CONTENT

    empty_result = analyze_content(
        legitimate,
        "<html><body></body></html>"
    )

    assert empty_result["similarity"] is None

    assert empty_result["risk_level"] == "Unknown"

    print("Missing content handling: PASSED")


    # FINAL SUMMARY

    print("\n========================================")

    print("         DETECTION TEST SUMMARY")

    print("========================================")

    print(
        "Unchanged Website:",
        unchanged_result["status"]
    )

    print(
        "Normal Update:",
        updated_result["status"]
    )

    print(
        "Simulated Defacement:",
        defaced_result["status"]
    )

    print("\n========================================")

    print("      ALL DETECTION TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    run_tests()
