import hashlib
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def extract(html):
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg"]):
        node.decompose()
    return soup.title.get_text(strip=True) if soup.title else "", " ".join(soup.get_text(" ", strip=True).split())

def detect_defacement(original, current):
    t1, a = extract(original)
    t2, b = extract(current)
    changed = hashlib.sha256(a.encode()).digest() != hashlib.sha256(b.encode()).digest()
    similarity = 1.0 if a == b else 0.0
    if a != b and a and b:
        try:
            v = TfidfVectorizer().fit_transform([a,b])
            similarity = float(cosine_similarity(v[0:1],v[1:2])[0,0])
        except ValueError:
            pass
    keywords = [k for k in ("hacked by","website defaced","website has been compromised","defaced by") if k in b.lower() and k not in a.lower()]
    if not a or not b:
        status = "Insufficient content"
    elif not changed and t1 == t2:
        status = "No text change detected"
    elif keywords and (similarity < .5 or t1 != t2):
        status = "Suspected defacement"
    elif keywords or similarity < .5 or t1 != t2:
        status = "Suspicious modification"
    else:
        status = "Content modified - review required"
    return dict(status=status, similarity=round(similarity*100,2), hash_changed=changed, title_changed=t1!=t2, suspicious_keywords=keywords, original_text=a, current_text=b)
