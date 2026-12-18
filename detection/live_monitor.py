
from html import escape

from crawler.web_crawler import crawl_website

from detection import baseline_manager as bm

from detection.website_monitor import (
    register_website,
    monitor_content,
    get_monitoring_history,
    get_security_alerts,
    get_monitoring_statistics
)


# ==========================================
# PREPARE CONSISTENT WEBPAGE CONTENT
# ==========================================

def prepare_content(page_data):

    title = str(page_data.get("title") or "")

    description = str(
        page_data.get("description") or ""
    )

    text = str(page_data.get("text") or "")

    if not text.strip():
        raise ValueError(
            "No readable webpage content available."
        )

    content = (
        "<html>"
        "<head>"
        f"<title>{escape(title)}</title>"
        "</head>"
        "<body>"
        f"<p>{escape(description)}</p>"
        f"<p>{escape(text)}</p>"
        "</body>"
        "</html>"
    )

    return content


# ==========================================
# FETCH LIVE WEBSITE
# ==========================================

def fetch_website(url):

    try:

        url = bm.normalize_url(url)

        page_data = crawl_website(url)

        if page_data.get("status") != "success":

            return {
                "status": "error",
                "url": url,
                "message": page_data.get(
                    "message",
                    "Website crawling failed."
                )
            }

        content = prepare_content(page_data)

        final_url = bm.normalize_url(
            page_data.get("url") or url
        )

        return {

            "status": "success",

            "url": url,

            "final_url": final_url,

            "title": page_data.get("title", ""),

            "description": page_data.get(
                "description", ""
            ),

            "text": page_data.get("text", ""),

            "content": content,

            "links_count": page_data.get(
                "links_count"
            ),

            "forms_count": page_data.get(
                "forms_count"
            ),

            "scripts_count": page_data.get(
                "scripts_count"
            )

        }

    except Exception as error:

        return {
            "status": "error",
            "message": str(error)
        }


# ==========================================
# REGISTER APPROVED WEBSITE SNAPSHOT
# ==========================================

def register_live_website(
    snapshot,
    approved=False
):

    if approved is not True:

        return {
            "status": "error",
            "message": (
                "Manual baseline approval is required."
            )
        }

    if snapshot.get("status") != "success":

        return {
            "status": "error",
            "message": "Invalid website snapshot."
        }

    if snapshot["url"] != snapshot["final_url"]:

        return {
            "status": "error",
            "message": (
                "Website redirected. Review and register "
                "the final destination URL directly."
            )
        }

    return register_website(

        url=snapshot["url"],

        title=snapshot["title"],

        content=snapshot["content"],

        approved=True

    )


# ==========================================
# CHECK LIVE WEBSITE AGAINST BASELINE
# ==========================================

def check_live_website(url):

    url = bm.normalize_url(url)

    baseline = bm.get_baseline(url)

    if baseline is None:

        return {
            "status": "No Baseline",
            "risk_level": "Unknown",
            "url": url,
            "message": (
                "Register a trusted baseline first."
            )
        }

    print("[1] Trusted baseline found.")

    print("[2] Fetching current webpage...")

    snapshot = fetch_website(url)

    if snapshot["status"] != "success":

        return {
            "status": "Crawl Failed",
            "risk_level": "Unknown",
            "url": url,
            "message": snapshot["message"]
        }

    if snapshot["final_url"] != url:

        return {
            "status": "Redirect Detected",
            "risk_level": "Unknown",
            "url": url,
            "message": (
                "The website redirected to another URL. "
                "Manual review is required."
            )
        }

    print("[3] Comparing webpage content...")

    result = monitor_content(

        url,

        snapshot["content"]

    )

    result["crawl_status"] = "success"

    result["website_title"] = snapshot["title"]

    result["links_count"] = snapshot["links_count"]

    result["forms_count"] = snapshot["forms_count"]

    result["scripts_count"] = snapshot["scripts_count"]

    print("[4] Monitoring result generated.")

    return result


# ==========================================
# CHECK ALL REGISTERED WEBSITES
# ==========================================

def check_all_websites():

    baselines = bm.get_all_baselines()

    results = []

    for baseline in baselines:

        print("\nChecking:", baseline["url"])

        try:

            result = check_live_website(
                baseline["url"]
            )

        except Exception as error:

            result = {
                "url": baseline["url"],
                "status": "Check Failed",
                "risk_level": "Unknown",
                "message": str(error)
            }

        results.append(result)

    return results


# ==========================================
# DISPLAY MONITORING REPORT
# ==========================================

def display_monitoring_report(result):

    print("\n========================================")
    print("        WEBSITE INTEGRITY REPORT")
    print("========================================")

    print("Website:", result.get("url", "Unknown"))

    print("Status:", result.get("status"))

    print("Risk Level:", result.get("risk_level"))

    similarity = result.get("similarity")

    print(
        "Text Similarity:",
        f"{similarity}%"
        if similarity is not None
        else "Unavailable"
    )

    print(
        "Hash Changed:",
        result.get("hash_changed", "Unavailable")
    )

    print(
        "Title Changed:",
        result.get("title_changed", "Unavailable")
    )

    print(
        "Alert Required:",
        result.get("alert_required", "Unavailable")
    )

    print(
        "Checked At:",
        result.get("checked_at", "Unavailable")
    )

    print("\nSuspicious Phrases:")

    keywords = result.get(
        "suspicious_keywords", []
    )

    if keywords:

        for keyword in keywords:

            print(" -", keyword)

    else:

        print(" None reported")

    print("\nAdded Content:")

    for content in result.get(
        "added_content", []
    ):

        print(" +", content)

    print("\nRemoved Content:")

    for content in result.get(
        "removed_content", []
    ):

        print(" -", content)

    print("\nAnalysis:")

    print(result.get("message", ""))

    print("\n========================================")


# ==========================================
# INTERACTIVE COMMAND LINE INTERFACE
# ==========================================

def main():

    while True:

        print("\n========================================")
        print("       WEB GUARD AI LIVE MONITOR")
        print("========================================")

        print("1. Register trusted website")

        print("2. Check website integrity")

        print("3. View registered websites")

        print("4. View monitoring history")

        print("5. View security alerts")

        print("6. View monitoring statistics")

        print("7. Check all registered websites")

        print("8. Exit")

        choice = input(
            "\nEnter your choice: "
        ).strip()

        try:

            # REGISTER WEBSITE

            if choice == "1":

                url = input(
                    "Enter authorized website URL: "
                ).strip()

                snapshot = fetch_website(url)

                if snapshot["status"] != "success":

                    print(snapshot["message"])

                    continue

                print("\nWebsite Title:", snapshot["title"])

                print("Requested URL:", snapshot["url"])

                print("Final URL:", snapshot["final_url"])

                print("\nExtracted Website Content:")

                print(snapshot["text"])

                approval = input(
                    "\nHave you verified that this is "
                    "authorized, legitimate content? "
                    "(yes/no): "
                ).strip().lower()

                result = register_live_website(

                    snapshot,

                    approved=(approval == "yes")

                )

                print("\n", result["message"])


            # CHECK WEBSITE

            elif choice == "2":

                url = input(
                    "Enter registered website URL: "
                ).strip()

                result = check_live_website(url)

                display_monitoring_report(result)


            # REGISTERED WEBSITES

            elif choice == "3":

                records = bm.get_all_baselines()

                print("\nREGISTERED WEBSITES")

                if not records:

                    print("No registered websites.")

                for record in records:

                    print("\nID:", record["id"])

                    print("URL:", record["url"])

                    print("Title:", record["title"])

                    print(
                        "Registered At:",
                        record["created_at"]
                    )

                    print("------------------------")


            # MONITORING HISTORY

            elif choice == "4":

                records = get_monitoring_history()

                print("\nMONITORING HISTORY")

                if not records:

                    print("No monitoring records.")

                for record in records:

                    print("\nID:", record["id"])

                    print("URL:", record["url"])

                    print(
                        "Status:",
                        record["detection_status"]
                    )

                    print(
                        "Risk:",
                        record["risk_level"]
                    )

                    print(
                        "Similarity:",
                        record["similarity"]
                    )

                    print(
                        "Checked At:",
                        record["checked_at"]
                    )

                    print("------------------------")


            # SECURITY ALERTS

            elif choice == "5":

                alerts = get_security_alerts()

                print("\nSECURITY ALERT CENTER")

                if not alerts:

                    print("No high-risk alerts.")

                for alert in alerts:

                    print("\nALERT:", alert["detection_status"])

                    print("Website:", alert["url"])

                    print("Risk:", alert["risk_level"])

                    print("Detected At:", alert["checked_at"])

                    print("------------------------")


            # STATISTICS

            elif choice == "6":

                statistics = get_monitoring_statistics()

                print("\nMONITORING STATISTICS")

                for key, value in statistics.items():

                    print(

                        key.replace("_", " ").title(),

                        ":",

                        value

                    )


            # CHECK ALL WEBSITES

            elif choice == "7":

                approval = input(
                    "Check all registered authorized "
                    "websites? (yes/no): "
                ).strip().lower()

                if approval == "yes":

                    results = check_all_websites()

                    for result in results:

                        display_monitoring_report(result)

                else:

                    print("Monitoring cancelled.")


            # EXIT

            elif choice == "8":

                print("\nWEB GUARD AI monitor stopped.")

                break


            else:

                print("Invalid choice. Try again.")

        except Exception as error:

            print("\n[ERROR]", error)


if __name__ == "__main__":

    main()
