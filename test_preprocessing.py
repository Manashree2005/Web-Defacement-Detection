
from crawler.web_crawler import crawl_website
from preprocessing.text_processing import prepare_webpage_content

url = "https://example.com"

print("Crawling website...")

page_data = crawl_website(url)

if page_data["status"] == "success":

    print("Preparing webpage content...")

    processed_text = prepare_webpage_content(page_data)

    print("\nPreprocessed Content:")
    print("----------------------")
    print(processed_text)

    print("\nTotal Characters:", len(processed_text))

else:
    print("Error:", page_data["message"])
