
import re
import hashlib

from difflib import SequenceMatcher
from bs4 import BeautifulSoup

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from detection.baseline_manager import get_baseline


# ==========================================
# SUSPICIOUS DEFACEMENT PHRASES
# ==========================================

SUSPICIOUS_PHRASES = [
    "hacked by",
    "defaced by",
    "website defaced",
    "website hacked",
    "you have been hacked",
    "site compromised",
    "website compromised",
    "owned by",
    "security breached",
    "system compromised",
    "your website has been hacked"
]


# ==========================================
# EXTRACT WEBPAGE CONTENT
# ==========================================

def extract_content(html_content):

    if not isinstance(html_content, str):
        raise ValueError("Content must be a string.")

    soup = BeautifulSoup(
        html_content,
        "html.parser"
    )

    title = ""

    if soup.title:

        title = soup.title.get_text(
            separator=" ",
            strip=True
        )

    for tag in soup([
        "script",
        "style",
        "noscript",
        "svg",
        "template"
    ]):

        tag.decompose()

    body = soup.body if soup.body else soup

    text = body.get_text(
        separator=" ",
        strip=True
    )

    text = re.sub(r"\s+", " ", text).strip()

    return {
        "title": title,
        "text": text
    }


# ==========================================
# GENERATE SHA-256 HASH
# ==========================================

def generate_hash(content):

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


# ==========================================
# CALCULATE TF-IDF COSINE SIMILARITY
# ==========================================

def calculate_similarity(original, current):

    original = original.strip().lower()

    current = current.strip().lower()

    if not original or not current:
        return None

    if original == current:
        return 100.0

    try:

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=10000
        )

        vectors = vectorizer.fit_transform([
            original,
            current
        ])

        score = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0]

        return round(
            max(0.0, min(1.0, float(score))) * 100,
            2
        )

    except ValueError:

        return round(
            SequenceMatcher(
                None,
                original,
                current
            ).ratio() * 100,
            2
        )


# ==========================================
# DETECT NEW SUSPICIOUS PHRASES
# ==========================================

def detect_suspicious_phrases(original, current):

    original = original.lower()

    current = current.lower()

    detected = []

    for phrase in SUSPICIOUS_PHRASES:

        if phrase in current and phrase not in original:

            detected.append(phrase)

    return detected


# ==========================================
# EXTRACT ADDED AND REMOVED CONTENT
# ==========================================

def calculate_content_difference(original, current):

    original_words = original.split()[:10000]

    current_words = current.split()[:10000]

    matcher = SequenceMatcher(
        None,
        original_words,
        current_words
    )

    added = []

    removed = []

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        if operation in ("insert", "replace"):

            added.append(
                " ".join(current_words[j1:j2])
            )

        if operation in ("delete", "replace"):

            removed.append(
                " ".join(original_words[i1:i2])
            )

    return {
        "added_content": added,
        "removed_content": removed,
        "diff_truncated": (
            len(original.split()) > 10000
            or len(current.split()) > 10000
        )
    }


# ==========================================
# CLASSIFY CONTENT CHANGES
# ==========================================

def classify_changes(
    similarity,
    hash_changed,
    title_changed,
    suspicious_keywords
):

    if similarity is None:

        return {
            "status": "Content Unavailable",
            "risk_level": "Unknown",
            "message": (
                "Insufficient webpage text for comparison."
            )
        }

    if not hash_changed:

        return {
            "status": "No Changes Detected",
            "risk_level": "Low",
            "message": (
                "Current content matches the trusted baseline."
            )
        }

    if suspicious_keywords and (
        similarity < 70 or title_changed
    ):

        return {
            "status": "Potential Defacement",
            "risk_level": "High",
            "message": (
                "New suspicious phrases and significant "
                "webpage changes were detected."
            )
        }

    if similarity < 40:

        return {
            "status": "Major Content Modification",
            "risk_level": "High",
            "message": (
                "The webpage differs substantially "
                "from the trusted baseline."
            )
        }

    if suspicious_keywords or title_changed:

        return {
            "status": "Suspicious Modification",
            "risk_level": "Medium",
            "message": (
                "Unexpected title or textual changes "
                "require manual review."
            )
        }

    if similarity >= 70:

        return {
            "status": "Minor Content Modification",
            "risk_level": "Low",
            "message": (
                "Most original content remains unchanged. "
                "Review whether the update was authorized."
            )
        }

    return {
        "status": "Content Modification Detected",
        "risk_level": "Medium",
        "message": (
            "Moderate content changes require review."
        )
    }


# ==========================================
# MAIN CONTENT ANALYSIS ENGINE
# ==========================================

def analyze_content(original_html, current_html):

    if not isinstance(original_html, str):
        raise ValueError("Invalid original content.")

    if not isinstance(current_html, str):
        raise ValueError("Invalid current content.")

    if not original_html.strip():
        raise ValueError("Original content is empty.")

    if not current_html.strip():
        raise ValueError("Current content is empty.")

    if max(len(original_html), len(current_html)) > 2000000:
        raise ValueError("Webpage content exceeds analysis limit.")

    original = extract_content(original_html)

    current = extract_content(current_html)

    original_hash = generate_hash(original_html)

    current_hash = generate_hash(current_html)

    hash_changed = original_hash != current_hash

    title_changed = (
        original["title"].casefold()
        != current["title"].casefold()
    )

    similarity = calculate_similarity(
        original["text"],
        current["text"]
    )

    suspicious_keywords = detect_suspicious_phrases(
        original["title"] + " " + original["text"],
        current["title"] + " " + current["text"]
    )

    differences = calculate_content_difference(
        original["text"],
        current["text"]
    )

    classification = classify_changes(
        similarity,
        hash_changed,
        title_changed,
        suspicious_keywords
    )

    return {

        "status": classification["status"],

        "risk_level": classification["risk_level"],

        "message": classification["message"],

        "similarity": similarity,

        "change_percentage": (
            round(100 - similarity, 2)
            if similarity is not None
            else None
        ),

        "hash_changed": hash_changed,

        "title_changed": title_changed,

        "original_title": original["title"],

        "current_title": current["title"],

        "original_hash": original_hash,

        "current_hash": current_hash,

        "suspicious_keywords": suspicious_keywords,

        "added_content": differences["added_content"],

        "removed_content": differences["removed_content"],

        "diff_truncated": differences["diff_truncated"],

        "original_word_count": len(
            original["text"].split()
        ),

        "current_word_count": len(
            current["text"].split()
        ),

        "verification_required": True
    }


# ==========================================
# ANALYZE AGAINST SAVED BASELINE
# ==========================================

def analyze_against_baseline(url, current_html):

    baseline = get_baseline(url)

    if baseline is None:

        return {
            "status": "No Baseline",
            "risk_level": "Unknown",
            "message": (
                "Register a trusted baseline before "
                "performing integrity analysis."
            ),
            "verification_required": True
        }

    result = analyze_content(
        baseline["content"],
        current_html
    )

    result["url"] = baseline["url"]

    result["baseline_id"] = baseline["id"]

    result["baseline_created_at"] = baseline["created_at"]

    return result
