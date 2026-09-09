import hashlib

def lead_key(url: str, title: str = "") -> str:
    raw = url.lower().split('#', 1)[0].rstrip('/') + '|' + title.lower().strip()
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
