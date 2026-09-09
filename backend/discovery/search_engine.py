import json
from datetime import date, datetime, timezone
from pathlib import Path
from threading import Lock
from .sources import search
from .evidence import prefilter
from .source_inspector import inspect_candidate
from ..config import settings, ROOT

_lock=Lock()
def _path(relative):
    p=ROOT/relative; p.parent.mkdir(parents=True,exist_ok=True); return p
def _usage_path(): return _path(settings.search_usage_file)
def _seen_path(): return _path(settings.seen_store_file)
def _load_json(p,default):
    try:return json.loads(p.read_text(encoding='utf-8'))
    except (FileNotFoundError,json.JSONDecodeError):return default
def _save_json(p,data): p.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def _load_usage():
    d=_load_json(_usage_path(),{}); today=date.today().isoformat()
    if d.get('date')!=today:d={'date':today,'queries':0,'successful':0,'failed':0,'offset':0}
    return d
def usage():return _load_usage()
def remaining_searches():return max(0,settings.daily_search_query_limit-_load_usage()['queries'])
def _claim_query(total_queries):
    with _lock:
        d=_load_usage(); rem=settings.daily_search_query_limit-d['queries']
        if rem<=0 or d['queries']>=total_queries:return None
        d['queries']+=1; d['offset']=(d.get('offset',0)+1)%max(1,total_queries); _save_json(_usage_path(),d); return d
def _record_result(success):
    with _lock:
        d=_load_usage(); k='successful' if success else 'failed'; d[k]=d.get(k,0)+1; _save_json(_usage_path(),d)
def _key(c):return c.url.lower().split('#',1)[0].rstrip('/')
def _load_seen():return _load_json(_seen_path(),{})
def _mark_seen(cs):
    seen=_load_seen(); now=datetime.now(timezone.utc).isoformat()
    for c in cs:
        k=_key(c)
        if k:seen[k]=now
    if len(seen)>50000:seen=dict(sorted(seen.items(),key=lambda x:x[1],reverse=True)[:30000])
    _save_json(_seen_path(),seen)
def filter_new(cs):
    seen=_load_seen(); out=[]; local=set()
    for c in cs:
        k=_key(c)
        if not k or k in seen or k in local:continue
        local.add(k); out.append(c)
    return out

async def discover(queries,limit=40,exclude_seen=True,inspect_sources=True):
    queries=list(dict.fromkeys(q.strip() for q in queries if q and q.strip()))
    if not queries:return []
    provider=settings.search_provider.lower().strip()
    configured={'serper':bool(settings.serper_api_key),'brave':bool(settings.brave_api_key),'searxng':bool(settings.searxng_url)}.get(provider,False)
    if not configured:raise RuntimeError(f'{provider.upper()} search provider is not configured')
    d=_load_usage(); start=d.get('offset',0)%len(queries); ordered=queries[start:]+queries[:start]
    budget=max(0,settings.daily_search_query_limit-d['queries'])
    calls=min(settings.max_search_queries_per_run,budget,len(ordered))
    found=[]; local=set()
    for q in ordered[:calls]:
        if _claim_query(len(queries)) is None:break
        try:
            results=await search(q,settings.search_results_per_query); _record_result(True)
            for c in results:
                c=prefilter(c); k=_key(c)
                if not k or k in local or (exclude_seen and k in _load_seen()):continue
                if c.filter_status=='reject':continue
                local.add(k); found.append(c)
                if len(found)>=limit:break
            if len(found)>=limit:break
        except Exception: _record_result(False)
    if inspect_sources and found:
        import asyncio
        sem=asyncio.Semaphore(4)
        async def one(c):
            async with sem:
                c=await inspect_candidate(c)
                # Re-run the filter against the actual page text. Search snippets alone are not enough.
                return prefilter(c)
        found=await asyncio.gather(*(one(c) for c in found))
        # Only evidence-bearing possible buyers leave Discovery. This prevents
        # generic articles/product pages from appearing as candidate results.
        found=[c for c in found if c.filter_status=='possible_buyer' and c.fetch_status=='success']
    _mark_seen(found)
    return list(found)
