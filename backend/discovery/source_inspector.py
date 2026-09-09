import re
from html.parser import HTMLParser
from urllib.parse import urlparse
import httpx
from ..config import settings

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.skip=0; self.meta={}
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag in ('script','style','noscript','svg'): self.skip+=1
        if tag=='meta':
            k=attrs.get('name') or attrs.get('property')
            v=attrs.get('content')
            if k and v: self.meta[k.lower()]=v
    def handle_endtag(self, tag):
        if tag in ('script','style','noscript','svg') and self.skip: self.skip-=1
    def handle_data(self,data):
        if not self.skip:
            s=re.sub(r'\s+',' ',data).strip()
            if s: self.parts.append(s)

def _clean(text):
    return re.sub(r'\s+',' ',text).strip()

def _date(meta,text):
    for k in ('article:published_time','datepublished','date','og:updated_time','article:modified_time'):
        if meta.get(k): return meta[k][:80]
    m=re.search(r'\b(20\d{2}[-/]\d{1,2}[-/]\d{1,2})\b', text)
    return m.group(1) if m else ''

async def inspect_candidate(c):
    try:
        host=urlparse(c.url).netloc.lower()
        if not host: raise ValueError('Invalid URL')
        headers={'User-Agent':'OS-Shelter-AI-Sales/1.0 (+public-evidence-research)'}
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, follow_redirects=True, headers=headers) as client:
            r=await client.get(c.url)
        r.raise_for_status()
        ct=r.headers.get('content-type','').lower()
        if 'text/html' not in ct: 
            c.fetch_status='non_html'; return c
        parser=TextParser(); parser.feed(r.text)
        text=_clean(' '.join(parser.parts))
        c.page_text=text[:12000]
        c.evidence_text=text[:6000]
        c.published_date=_date(parser.meta,text)
        c.fetch_status='success'
        return c
    except Exception as e:
        c.fetch_status='failed'
        c.evidence_text=c.snippet
        c.filter_reason=f'source inspection unavailable: {type(e).__name__}'
        return c
