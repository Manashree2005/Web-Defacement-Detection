from crawler.web_crawler import crawl_website
from preprocessing.text_processing import prepare_webpage_content
from model.predict import predict_url

from datetime import datetime


def scan_website(url, emit=print):

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    emit("\n[1] Analyzing URL using URLBERT...")

    prediction = predict_url(url)

    category = prediction["prediction"]
    confidence = prediction["confidence"]

    # Assign preliminary URL risk level
    if category == "Benign":
        risk_level = "Low"
    else:
        risk_level = "High"

    emit("[2] Checking whether webpage crawling is appropriate...")

    # Avoid automatically visiting URLs flagged as malicious
    if category != "Benign":
        page_data = {
            "status": "skipped",
            "message": "Crawling skipped due to URL risk prediction."
        }
    else:
        page_data = crawl_website(url)

    processed_text = ""

    if page_data["status"] == "success":

        emit("[3] Preprocessing webpage content...")

        processed_text = prepare_webpage_content(page_data)

    else:

        emit("[3] Webpage content unavailable.")

    emit("[4] Generating security report...")

    result = {
        "url": url,
        "prediction": category,
        "confidence": round(confidence * 100, 2),
        "risk_level": risk_level,
        "all_scores": prediction["all_scores"],
        "crawl_status": page_data["status"],
        "crawl_message": page_data.get("message", ""),
        "title": page_data.get("title", ""),
        "description": page_data.get("description", ""),
        "links_count": page_data.get("links_count"),
        "forms_count": page_data.get("forms_count"),
        "scripts_count": page_data.get("scripts_count"),
        "content": processed_text,
        "defacement_status": "Not verified",
        "scan_time": datetime.now().isoformat(
            timespec="seconds"
        )
    }

    return result


if __name__ == "__main__":

    print("\n========================================")
    print("       WEB GUARD AI SECURITY SCANNER")
    print("========================================")

    url = input("\nEnter website URL: ")

    result = scan_website(url)

    print("\n========== SECURITY REPORT ==========")

    print("Website URL:", result["url"])
    print("Website Title:", result["title"])
    print("Prediction:", result["prediction"])
    print("Model Score:", result["confidence"], "%")
    print("URL Risk Level:", result["risk_level"])
    print("Crawl Status:", result["crawl_status"])
    print("Crawl Message:", result["crawl_message"])
    print("Defacement Status:", result["defacement_status"])
    print("Scan Time:", result["scan_time"])

    print("\n========== WEBSITE DETAILS ==========")

    print("Links:", result["links_count"])
    print("Forms:", result["forms_count"])
    print("Scripts:", result["scripts_count"])

    print("\n========== CLASSIFICATION SCORES ==========")

    for label, score in result["all_scores"].items():

        print(f"{label}: {score * 100:.2f}%")

    print("\n========== EXTRACTED CONTENT ==========")

    print(result["content"][:500] or "Unavailable")

    print("\n========================================")
    print("           SCANNING COMPLETED")
    print("========================================")
    