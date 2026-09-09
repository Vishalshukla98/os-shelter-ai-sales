import asyncio
from ..models import Candidate,Lead
from ..ai.qualifier import qualify
from .deduplicator import lead_key
from ..discovery.evidence import evidence_window
from ..config import settings
async def process(candidates):
    sem=asyncio.Semaphore(max(1,settings.gemini_concurrency))
    async def one(c):
        async with sem:
            c.evidence_text=evidence_window(c)
            q=await qualify(c)
            return Lead(lead_id=lead_key(c.url,c.title),qualification=q,**c.model_dump())
    return await asyncio.gather(*(one(c) for c in candidates))
