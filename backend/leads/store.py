import json
from datetime import date
from ..config import ROOT,settings
from ..models import Lead

def _path():
    p=ROOT/settings.lead_store_file;p.parent.mkdir(parents=True,exist_ok=True);return p
def _load():
    try:return json.loads(_path().read_text(encoding='utf-8'))
    except (FileNotFoundError,json.JSONDecodeError):return {}
def load_today():return _load().get(date.today().isoformat(),[])
def save_today(leads):
    d=_load();d[date.today().isoformat()]=[x.model_dump(mode='json') if hasattr(x,'model_dump') else x for x in leads]
    _path().write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf-8')
def upsert_lead(lead):
    current=[Lead.model_validate(x) for x in load_today()];by={x.lead_id:x for x in current};by[lead.lead_id]=lead;save_today(list(by.values()));return lead
