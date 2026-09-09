import re
from datetime import datetime, timezone
from ..models import Candidate
from urllib.parse import urlparse

SELLER_TERMS=(
    'manufacturer','manufactures','manufacturer of','supplier','wholesaler','wholesale','distributor','exporter',
    'product catalogue','product catalog','add to cart','add to basket','buy now','price list','shop online',
    'our products','product page','product listing','request a quote','get a quote','bulk order from us',
    'contact our sales team','order online','select quantity','in stock','mrp','₹','rs.','shipping to'
)
GENERIC_TERMS=(
    'what are garbage bags','types of garbage bags','garbage bags are','waste management tips','how to dispose',
    'usefulness of garbage bags','benefits of garbage bags','importance of garbage bags','garbage bags and their usefulness',
    'garbage bags and usefulness','guide to garbage bags','everything you need to know','complete guide to garbage bags',
    'advantages of garbage bags','uses of garbage bags','why use garbage bags','what is a garbage bag',
    'garbage bags for a cleaner environment','environmental benefits of garbage bags'
)
BUYER_PHRASES=(
    'i need','we need','need garbage bags','need dustbin bags','garbage bags required','dustbin bags required',
    'looking for garbage bags','looking for dustbin bags','garbage bags needed','want to buy garbage bags',
    'looking to buy garbage bags','where can i buy garbage bags','where to buy dustbin bags','seeking garbage bags',
    'procurement of garbage bags','garbage bags procurement','buying requirement','purchase requirement',
    'requirement for garbage bags','required garbage bags','bags keep tearing','bags keep breaking','bags are leaking',
    'bags too weak','need stronger bags','need heavy duty garbage bags'
)
CONTEXT_WORDS=('buyer','buying','purchase','procure','procurement','requirement','looking for','need','required','seeking')
STALE_PATTERNS=(
    'over 1 year ago','over one year ago','more than 1 year ago','more than one year ago',
    '2 years ago','3 years ago','4 years ago','5 years ago','2020','2021','2022','2023','2024'
)


def _date_score(s):
    if not s:return None
    m=re.search(r'(20\d{2})[-/]([01]?\d)[-/]([0-3]?\d)',s)
    if not m:return None
    try:return datetime(int(m.group(1)),int(m.group(2)),int(m.group(3)),tzinfo=timezone.utc)
    except ValueError:return None


def _has_buyer_phrase(text):
    return any(p in text for p in BUYER_PHRASES)


def prefilter(c: Candidate)->Candidate:
    # If a page was fetched, page text is the primary evidence. Search snippets
    # are still useful for discovery but cannot by themselves make a lead.
    text=f'{c.title} {c.snippet} {c.evidence_text or ""} {c.page_text[:10000] if c.page_text else ""}'.lower()
    url=c.url.lower()
    parsed=urlparse(url)
    host=parsed.netloc.lower()
    path=parsed.path.lower()
    published=_date_score(c.published_date)

    # Hard reject common retail/product destinations. Public buyer-request
    # pages on B2B marketplaces are allowed and are handled by the evidence gate.
    retail_hosts=('amazon.', 'flipkart.', 'jiomart.', 'myntra.', 'meesho.', 'snapdeal.')
    product_paths=('/product/', '/products/', '/p/', '/shop/', '/cart', '/checkout', '/collections/', '/category/')
    if any(x in host for x in retail_hosts) or any(x in path for x in product_paths):
        c.filter_status='reject'; c.filter_reason='Retail or product destination, not an independent buyer signal.'; return c

    if published and (datetime.now(timezone.utc)-published).days>365:
        c.filter_status='reject'; c.filter_reason='Stale source: published more than 12 months ago.'; return c
    if any(p in text for p in STALE_PATTERNS):
        c.filter_status='reject'; c.filter_reason='Stale or inactive request signal.'; return c

    generic_hits=sum(1 for x in GENERIC_TERMS if x in text)
    buyer_signal=_has_buyer_phrase(text)
    seller_hits=sum(1 for x in SELLER_TERMS if x in text or x in url)

    # Generic educational/SEO content is never a candidate just because it
    # repeats a buying phrase in an article or heading.
    if generic_hits and not buyer_signal:
        c.filter_status='reject'; c.filter_reason='Generic informational/SEO content without a genuine buying signal.'; return c

    # Ecommerce/product/seller pages are rejected unless the page contains a
    # clear independent buyer request. Seller marketing language alone is not proof.
    strong_buyer=any(x in text for x in ('i need','we need','buying requirement','purchase requirement','requirement for garbage bags','looking for garbage bags','seeking garbage bags'))
    if seller_hits>=1 and not strong_buyer:
        c.filter_status='reject'; c.filter_reason='Seller, manufacturer, supplier, ecommerce, or product page.'; return c

    if not buyer_signal:
        c.filter_status='reject'; c.filter_reason='No explicit buyer/need signal in the available evidence.'; return c

    # A phrase such as "need garbage bags" on a seller page is still not enough.
    if seller_hits>=2 and not strong_buyer:
        c.filter_status='reject'; c.filter_reason='Buying language appears to be seller/marketing language, not independent buyer evidence.'; return c

    c.filter_status='possible_buyer'
    c.filter_reason='Explicit buyer/need signal detected; AI must verify the source evidence.'
    return c


def evidence_window(c: Candidate)->str:
    text=c.evidence_text or c.page_text or c.snippet
    sentences=re.split(r'(?<=[.!?])\s+',text)
    hits=[s for s in sentences if _has_buyer_phrase(s.lower())]
    chosen=hits[:10] or sentences[:5]
    return ' '.join(chosen)[:5000]
