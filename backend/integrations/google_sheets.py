from pathlib import Path
from ..config import settings,ROOT
HEADERS=["Lead ID","Discovered At","Buyer","Buyer Type","Location","Source","URL","Published Date","Evidence","Buying Signal","Need","Score","Status","Owner","First Contact","Last Contact","Response","Next Follow-up","Outcome","Rejection Reason"]

def _service():
    if not settings.google_sheet_id:raise RuntimeError('GOOGLE_SHEET_ID is not configured')
    cred=Path(settings.google_service_account_file)
    if not cred.is_absolute():cred=ROOT/cred
    if not cred.exists():raise RuntimeError(f'Google service-account file not found: {cred}')
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    return build('sheets','v4',credentials=Credentials.from_service_account_file(cred,scopes=['https://www.googleapis.com/auth/spreadsheets']))

def ensure_sheet():
    service=_service();meta=service.spreadsheets().get(spreadsheetId=settings.google_sheet_id).execute()
    titles=[s.get('properties',{}).get('title') for s in meta.get('sheets',[])]
    if settings.google_sheet_name not in titles:
        service.spreadsheets().batchUpdate(spreadsheetId=settings.google_sheet_id,body={'requests':[{'addSheet':{'properties':{'title':settings.google_sheet_name}}}]}).execute()
    existing=service.spreadsheets().values().get(spreadsheetId=settings.google_sheet_id,range=f'{settings.google_sheet_name}!A1:T1').execute().get('values',[])
    if not existing or existing[0][:len(HEADERS)]!=HEADERS:
        service.spreadsheets().values().update(spreadsheetId=settings.google_sheet_id,range=f'{settings.google_sheet_name}!A1:T1',valueInputOption='RAW',body={'values':[HEADERS]}).execute()
    return {'ok':True,'sheet':settings.google_sheet_name}

def append_leads(leads):
    service=_service();ensure_sheet();rows=[]
    for l in leads:
        q=l.qualification
        rows.append([l.lead_id,l.discovered_at.isoformat(),q.contact_name or l.author,q.buyer_type,l.location,l.source,l.url,l.published_date,q.evidence,q.buying_intent,q.need,q.score,l.status,l.sales_owner,l.first_contact,l.last_contact,l.response,l.next_follow_up,l.outcome,l.rejection_reason])
    if rows:service.spreadsheets().values().append(spreadsheetId=settings.google_sheet_id,range=f'{settings.google_sheet_name}!A:T',valueInputOption='USER_ENTERED',insertDataOption='INSERT_ROWS',body={'values':rows}).execute()
    return {'ok':True,'count':len(rows)}
def test_connection():return ensure_sheet()


def update_lead_row(lead):
    service=_service(); ensure_sheet()
    values=service.spreadsheets().values().get(spreadsheetId=settings.google_sheet_id,range=f'{settings.google_sheet_name}!A:T').execute().get('values',[])
    target=None
    for i,row in enumerate(values[1:],start=2):
        if row and row[0]==lead.lead_id: target=i; break
    if not target: return {'ok':False,'message':'Lead row not found'}
    q=lead.qualification
    row=[lead.lead_id,lead.discovered_at.isoformat(),q.contact_name or lead.author,q.buyer_type,lead.location,lead.source,lead.url,lead.published_date,q.evidence,q.buying_intent,q.need,q.score,lead.status,lead.sales_owner,lead.first_contact,lead.last_contact,lead.response,lead.next_follow_up,lead.outcome,lead.rejection_reason]
    service.spreadsheets().values().update(spreadsheetId=settings.google_sheet_id,range=f'{settings.google_sheet_name}!A{target}:T{target}',valueInputOption='USER_ENTERED',body={'values':[row]}).execute()
    return {'ok':True,'row':target}
