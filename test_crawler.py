
from crawler.web_crawler import crawl_website

# Use a public website that you are authorized to scan.
url = "https://example.com"

print("\nStarting Web Crawler...\n")

result = crawl_website(url)

if result["status"] == "success":

    print("Website Crawled Successfully!")
    print("--------------------------------")
    print("URL:", result["url"])
    print("Title:", result["title"])
    print("Description:", result["description"])
    print("Links:", result["links_count"])
    print("Forms:", result["forms_count"])
    print("Scripts:", result["scripts_count"])

    print("\nExtracted Content:")
    print(result["text"][:1000])

else:
    print("Crawling Failed!")
    print(result["message"])
