from ..models import Lead
def rank(leads):return sorted(leads,key=lambda x:x.qualification.score,reverse=True)
def top_daily(leads,limit=5,minimum=80,already=0):
    slots=max(0,limit-already);return [x for x in rank(leads) if x.qualification.verdict=='qualified' and x.qualification.score>=minimum][:slots]
