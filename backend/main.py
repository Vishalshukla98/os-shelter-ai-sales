from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from .config import settings,ROOT
from .models import DiscoverRequest,QualifyRequest,LeadStatusUpdate,Lead
from .discovery.query_generator import generate_queries
from .discovery.search_engine import discover,remaining_searches,usage
from .leads.processor import process
from .leads.ranking import top_daily
from .leads.store import load_today,save_today
from .ai.qualifier import test_gemini_connection
from .scheduler.daily_runner import start,stop,run_discovery

app=FastAPI(title=settings.app_name,version='3.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_methods=['*'],allow_headers=['*'])
@app.on_event('startup')
async def startup():start()
@app.on_event('shutdown')
def shutdown():stop()

@app.get('/api/health')
def health():
    provider=settings.search_provider.lower();search_ok={'serper':bool(settings.serper_api_key),'brave':bool(settings.brave_api_key),'searxng':bool(settings.searxng_url)}.get(provider,False)
    sheets=bool(settings.google_sheet_id and (ROOT/settings.google_service_account_file).exists())
    return {'status':'online','gemini_configured':bool(settings.gemini_api_key),'search_configured':search_ok,'search_provider':provider,'search_queries_remaining_today':remaining_searches(),'search_usage':usage(),'daily_search_query_limit':settings.daily_search_query_limit,'sheets_configured':sheets,'daily_limit':settings.daily_lead_limit,'minimum_score':settings.min_qualify_score,'scheduler_enabled':settings.scheduler_enabled}

@app.get('/api/discovery/queries')
def discovery_queries(location='India'):
    q=generate_queries(location);return {'queries':q,'count':len(q)}

@app.post('/api/discovery/test')
async def discovery_test():
    # Test with a direct buyer-intent query, not the first rotating query in the full pool.
    q='"need garbage bags" India -manufacturer -supplier -wholesaler -exporter -distributor -product'
    before=remaining_searches()
    c=await discover([q],limit=settings.search_results_per_query,exclude_seen=False,inspect_sources=True)
    return {'queries_used':before-remaining_searches(),'candidates':c,'remaining':remaining_searches()}

@app.post('/api/discover')
async def discover_api(req:DiscoverRequest):
    q=generate_queries(req.location,req.queries);c=await discover(q,req.limit,exclude_seen=True,inspect_sources=req.inspect_sources)
    return {'queries':q,'count':len(c),'candidates':c,'remaining':remaining_searches()}

@app.post('/api/qualify')
async def qualify_api(req:QualifyRequest):
    existing=[Lead.model_validate(x) for x in load_today()];slots=max(0,settings.daily_lead_limit-len(existing))
    if not slots:return {'total':0,'qualified':0,'leads':[],'message':'Daily qualified-lead limit reached.'}
    # Never send obvious pre-filter rejects to Gemini.
    candidates=[c for c in req.candidates if c.filter_status!='reject']
    leads=await process(candidates)
    selected=top_daily(leads,settings.daily_lead_limit,settings.min_qualify_score,already=len(existing))
    if selected:
        save_today(existing+selected)
        if settings.google_sheet_id:
            try:
                from .integrations.google_sheets import append_leads
                append_leads(selected)
            except Exception as e:
                raise HTTPException(status_code=502,detail=f'Lead saved locally but Google Sheets sync failed: {e}')
    return {'total':len(leads),'qualified':len(selected),'leads':selected}

@app.post('/api/run-now')
async def run_now():
    try:return {'count':len(await run_discovery()),'leads':load_today(),'remaining':remaining_searches()}
    except Exception as e:raise HTTPException(status_code=502,detail=str(e))

@app.get('/api/leads/today')
def leads_today():return {'leads':load_today()}

@app.patch('/api/leads/{lead_id}')
def update_lead(lead_id:str,req:LeadStatusUpdate):
    leads=[Lead.model_validate(x) for x in load_today()]
    for l in leads:
        if l.lead_id==lead_id:
            l.status=req.status
            if req.note:l.response=req.note
            if req.next_follow_up:l.next_follow_up=req.next_follow_up
            save_today(leads)
            if settings.google_sheet_id:
                try:
                    from .integrations.google_sheets import update_lead_row
                    update_lead_row(l)
                except Exception as e:raise HTTPException(status_code=502,detail=f'Local status saved; Sheets update failed: {e}')
            return {'ok':True,'lead':l}
    raise HTTPException(status_code=404,detail='Lead not found')

@app.get('/api/config')
def config():
    return {'app_name':settings.app_name,'daily_lead_limit':settings.daily_lead_limit,'min_qualify_score':settings.min_qualify_score,'interval_minutes':settings.discovery_interval_minutes,'max_search_queries_per_run':settings.max_search_queries_per_run,'daily_search_query_limit':settings.daily_search_query_limit,'search_results_per_query':settings.search_results_per_query,'gemini_model':settings.gemini_model,'search_provider':settings.search_provider}

@app.post('/api/gemini/test')
async def gemini_test():
    try:return await test_gemini_connection()
    except Exception as e:raise HTTPException(status_code=502,detail=str(e))
@app.post('/api/sheets/test')
def sheets_test():
    try:
        from .integrations.google_sheets import test_connection
        return test_connection()
    except Exception as e:raise HTTPException(status_code=502,detail=str(e))

@app.get('/')
def home():return FileResponse(ROOT/'frontend'/'index.html')
@app.get('/dashboard.js')
def js():return FileResponse(ROOT/'frontend'/'dashboard.js',headers={'Cache-Control':'no-store'})
@app.get('/style.css')
def css():return FileResponse(ROOT/'frontend'/'style.css',headers={'Cache-Control':'no-store'})
