
from scanner import scan_website

from database.db_manager import (
    init_db,
    save_scan,
    get_scan_history,
    get_statistics
)


# Initialize database
init_db()

print("\n========================================")
print("       WEB GUARD AI DATABASE TEST")
print("========================================")


# Perform website scan
url = input("\nEnter website URL: ")

result = scan_website(url)


# Save scan result
scan_id = save_scan(result)

print("\nScan saved successfully!")

print("Scan ID:", scan_id)


# Display scan history
print("\n========== SCAN HISTORY ==========")

history = get_scan_history()

for scan in history:

    print("\nScan ID:", scan["id"])
    print("URL:", scan["url"])
    print("Prediction:", scan["prediction"])
    print("Model Score:", scan["confidence"], "%")
    print("Risk Level:", scan["risk_level"])
    print("Crawl Status:", scan["crawl_status"])
    print("Scan Time:", scan["scan_time"])

    print("----------------------------------")


# Display statistics
print("\n========== SECURITY STATISTICS ==========")

stats = get_statistics()

print("Total Scans:", stats["total_scans"])
print("Benign Predictions:", stats["benign"])
print("Defacement Predictions:", stats["defacement"])
print("Malware Predictions:", stats["malware"])
print("Phishing Predictions:", stats["phishing"])
print("High Risk Predictions:", stats["high_risk"])


print("\n========================================")
print("       DATABASE TEST COMPLETED")
print("========================================")
