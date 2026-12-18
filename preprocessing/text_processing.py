
import re
import html


def clean_text(text):
    """Clean webpage text before BERT processing."""

    if not isinstance(text, str):
        return ""

    # Decode HTML entities
    text = html.unescape(text)

    # Remove URLs
    text = re.sub(
        r"https?://\S+|www\.\S+",
        " ",
        text
    )

    # Remove excessive whitespace
    text = re.sub(r"\s+", " ", text)

    # Remove unwanted control characters
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)

    return text.strip()


def prepare_webpage_content(page_data):
    """Prepare extracted webpage information."""

    if page_data.get("status") != "success":
        raise ValueError("Invalid webpage data.")

    title = clean_text(page_data.get("title", ""))
    description = clean_text(page_data.get("description", ""))
    content = clean_text(page_data.get("text", ""))

    combined_text = (
        f"Website Title: {title}. "
        f"Website Description: {description}. "
        f"Website Content: {content}"
    )

    return combined_text[:20000]
