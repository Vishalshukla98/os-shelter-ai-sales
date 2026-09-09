import asyncio,json,re,httpx
from .prompts import qualification_prompt
from .scorer import score
from ..models import Candidate,Qualification
from ..config import settings

async def qualify(candidate:Candidate)->Qualification:
    if not settings.gemini_api_key:return heuristic_qualify(candidate)
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent'
    payload={'contents':[{'parts':[{'text':qualification_prompt(candidate.model_dump(mode='json'))}]}],
             'generationConfig':{'temperature':0,'responseMimeType':'application/json','maxOutputTokens':700}}
    last=None
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
                r=await client.post(url,params={'key':settings.gemini_api_key},json=payload); r.raise_for_status(); data=r.json()
            text=data['candidates'][0]['content']['parts'][0]['text'].strip()
            text=re.sub(r'^```(?:json)?\s*|\s*```$','',text,flags=re.I)
            q=Qualification.model_validate(json.loads(text)); q.score=score(q)
            q.verdict='qualified' if q.score>=settings.min_qualify_score else ('review' if q.score>=55 else 'reject')
            # Hard safety gate: a high aggregate score cannot override missing buyer evidence.
            # This prevents seller/product/informational pages from becoming qualified leads.
            evidence=(q.evidence or '').strip()
            if q.verdict=='qualified':
                if not evidence:
                    q.verdict='review'; q.reason='No explicit evidence excerpt supplied.'
                elif q.evidence_strength < 60 or q.product_relevance < 70:
                    q.verdict='review'; q.reason='Insufficient evidence strength or product relevance for a qualified lead.'
                elif not (q.buying_intent >= 60 or (q.problem_intent >= 80 and q.buying_intent >= 40)):
                    q.verdict='review'; q.reason='No strong enough buyer intent in the supplied evidence.'
            return q
        except Exception as e:
            last=e
            if attempt==0:await asyncio.sleep(1)
    return Qualification(verdict='review',score=0,reason=f'Gemini qualification failed: {last}',evidence=candidate.evidence_text or candidate.snippet)

def heuristic_qualify(c:Candidate)->Qualification:
    text=f'{c.title} {c.snippet} {c.evidence_text}'.lower()
    if any(x in text for x in ('manufacturer','supplier','add to cart','buy now','product page')) and not any(x in text for x in ('i need','required','looking for','where can i buy')):
        return Qualification(verdict='reject',reason='Likely seller/product page.',evidence=c.snippet)
    buying=min(100,25*sum(x in text for x in ('i need','required','looking for','want to buy','where can i buy','where to buy','procure','purchase')))
    problem=min(100,25*sum(x in text for x in ('tearing','breaking','leaking','too weak','wet waste','stronger')))
    relevance=90 if ('garbage bag' in text or 'dustbin bag' in text) else 20
    evidence=80 if c.evidence_text else 45
    q=Qualification(buying_intent=buying,evidence_strength=evidence,problem_intent=problem,product_relevance=relevance,
                    recency=50,location_relevance=60,buyer_fit=60,contactability=20,
                    buyer_type='unknown',need=c.title,evidence=(c.evidence_text or c.snippet),reason='Heuristic fallback.')
    q.score=score(q);q.verdict='qualified' if q.score>=settings.min_qualify_score else ('review' if q.score>=55 else 'reject')
    if q.verdict=='qualified' and not (q.buying_intent >= 60 or (q.problem_intent >= 80 and q.buying_intent >= 40)):
        q.verdict='review'; q.reason='Heuristic result lacks strong buyer intent.'
    return q

async def test_gemini_connection():
    if not settings.gemini_api_key:raise RuntimeError('GEMINI_API_KEY is not configured')
    url=f'https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent'
    payload={'contents':[{'parts':[{'text':'Reply exactly: OS Shelter AI Sales connection OK'}]}],'generationConfig':{'temperature':0,'maxOutputTokens':20}}
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        r=await client.post(url,params={'key':settings.gemini_api_key},json=payload);r.raise_for_status();data=r.json()
    return {'ok':True,'model':settings.gemini_model,'response':data['candidates'][0]['content']['parts'][0]['text'].strip()}
