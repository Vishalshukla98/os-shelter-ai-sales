from apscheduler.schedulers.asyncio import AsyncIOScheduler
from ..config import settings
from ..discovery.query_generator import generate_queries
from ..discovery.search_engine import discover
from ..leads.processor import process
from ..leads.ranking import top_daily
from ..leads.store import load_today,save_today
scheduler=AsyncIOScheduler()
async def run_discovery():
    existing=[__import__('backend.models',fromlist=['Lead']).Lead.model_validate(x) for x in load_today()]
    if len(existing)>=settings.daily_lead_limit:return []
    candidates=await discover(generate_queries(),limit=50,exclude_seen=True,inspect_sources=True)
    if not candidates:return []
    leads=await process([c for c in candidates if c.filter_status!='reject'])
    selected=top_daily(leads,settings.daily_lead_limit,settings.min_qualify_score,already=len(existing))
    if selected:
        save_today(existing+selected)
        if settings.google_sheet_id:
            from ..integrations.google_sheets import append_leads
            append_leads(selected)
    return selected
def start():
    if not settings.scheduler_enabled:return
    scheduler.add_job(run_discovery,'interval',minutes=max(60,settings.discovery_interval_minutes),id='os-discovery',replace_existing=True,coalesce=True,max_instances=1)
    if not scheduler.running:scheduler.start()
def stop():
    if scheduler.running:scheduler.shutdown(wait=False)
