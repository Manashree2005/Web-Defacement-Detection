
from pathlib import Path

from reports.integrity_report import (
    generate_integrity_report
)


sample_record = {

    "id": 1,

    "url": "https://university.example",

    "detection_status": "Potential Defacement",

    "risk_level": "High",

    "similarity": 0.0,

    "checked_at": "Simulated test",

    "result": {

        "status": "Potential Defacement",

        "risk_level": "High",

        "similarity": 0.0,

        "hash_changed": True,

        "title_changed": True,

        "original_title": "University Portal",

        "current_title": "Simulated Defaced Website",

        "original_word_count": 21,

        "current_word_count": 18,

        "suspicious_keywords": [

            "hacked by",

            "website hacked"

        ],

        "added_content": [

            "HACKED BY TEST GROUP",

            "Website Defacement Simulation",

            "Educational cybersecurity demonstration only."

        ],

        "removed_content": [

            "Welcome to University Portal",

            "Student Services",

            "Admissions and Examination Results",

            "Library Services and Placement Opportunities"

        ],

        "message": (

            "New suspicious phrases and significant "

            "webpage changes were detected."

        )

    }

}


def run_tests():

    print("\n========================================")
    print(" WEB GUARD AI PDF REPORT TEST")
    print("========================================")

    buffer = generate_integrity_report(
        sample_record
    )

    content = buffer.getvalue()

    assert content.startswith(b"%PDF")

    assert len(content) > 1000

    print("\nPDF generation: PASSED")

    output_folder = Path("generated_reports")

    output_folder.mkdir(exist_ok=True)

    output_file = (
        output_folder
        / "sample_integrity_report.pdf"
    )

    output_file.write_bytes(content)

    print("PDF file creation: PASSED")

    # Test missing information.

    incomplete = generate_integrity_report({

        "id": 2,

        "url": "https://university.example",

        "detection_status": "Crawl Failed",

        "risk_level": "Unknown",

        "similarity": None

    })

    assert incomplete.getvalue().startswith(b"%PDF")

    print("Missing data handling: PASSED")

    # Test long content.

    long_record = {

        **sample_record,

        "result": {

            **sample_record["result"],

            "added_content": [

                "Website content comparison. " * 1000

            ]

        }

    }

    long_report = generate_integrity_report(
        long_record
    )

    assert long_report.getvalue().startswith(b"%PDF")

    print("Long content handling: PASSED")

    print("\nReport saved at:")

    print(output_file.resolve())

    print("\n========================================")

    print("       ALL PDF REPORT TESTS PASSED")

    print("========================================")


if __name__ == "__main__":

    run_tests()
