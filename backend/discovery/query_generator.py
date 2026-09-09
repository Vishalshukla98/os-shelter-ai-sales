# Search families are deliberately biased toward public expressions of a need,
# not pages that sell garbage bags.
DIRECT = [
    '"I need garbage bags" India',
    '"we need garbage bags" India',
    '"need garbage bags" India',
    '"garbage bags required" India',
    '"looking for garbage bags" India',
    '"garbage bags needed" India',
    '"need dustbin bags" India',
    '"dustbin bags required" India',
]
PROBLEM = [
    '"garbage bags keep tearing" India',
    '"garbage bags keep breaking" India',
    '"garbage bags leaking" India',
    '"garbage bags too weak" India',
    '"need stronger garbage bags" India',
    '"garbage bags for wet waste" India',
    '"need heavy duty garbage bags" India',
]
PURCHASE = [
    '"where can I buy garbage bags" India',
    '"where to buy dustbin bags" India',
    '"looking to buy garbage bags" India',
    '"seeking garbage bags" India',
    '"garbage bags procurement" India',
    '"garbage bag procurement" India',
]
# Public B2B request pages are useful, but we explicitly target buyer/request
# language rather than generic product/category pages.
B2B = [
    'site:indiamart.com "buying requirement" "garbage bags"',
    'site:indiamart.com "requirement" "garbage bags" buyer',
    'site:tradeindia.com "buying requirement" "garbage bags"',
    'site:tradeindia.com "requirement" "garbage bags" buyer',
    'site:tradewheel.com/buyers "garbage bags"',
    'site:go4worldbusiness.com/buyers "garbage bags"',
]
COMMUNITY = [
    'site:reddit.com "I need garbage bags"',
    'site:reddit.com "looking for garbage bags"',
    'site:reddit.com "need dustbin bags"',
]
BUSINESS = [
    '"garbage bags required" restaurant India',
    '"garbage bags required" hotel India',
    '"garbage bags required" office India',
    '"garbage bags required" hospital India',
    '"garbage bags required" society India',
    '"garbage bags required" housekeeping India',
    '"garbage bags required" facility management India',
    '"need garbage bags" restaurant India',
]
CITIES = ['Delhi','Mumbai','Bengaluru','Hyderabad','Chennai','Pune','Kolkata','Lucknow','Jaipur','Ahmedabad','Noida','Gurugram']

# Negative terms reduce obvious seller results. They are intentionally NOT
# applied to B2B/community request-site queries because some buyer-request
# pages contain seller vocabulary in navigation or category text.
NEGATIVE = '-manufacturer -supplier -wholesaler -exporter -distributor -catalogue -"add to cart" -"buy now"'

BASE = DIRECT + PROBLEM + PURCHASE + B2B + COMMUNITY + BUSINESS

def generate_queries(location='India', custom=None):
    location=(location or 'India').strip()
    custom=[x.strip() for x in (custom or []) if x and x.strip()]
    pool=[]
    for q in custom:
        pool.append(f'{q} {location}')
    for q in BASE:
        # Queries that already contain a site restriction or business/community
        # target are kept intact; broad web queries get seller negatives.
        if q.startswith('site:'):
            pool.append(q)
        elif 'restaurant' in q or 'hotel' in q or 'office' in q or 'hospital' in q or 'society' in q or 'housekeeping' in q or 'facility management' in q:
            pool.append(q)
        elif q.endswith(' India'):
            pool.append(q.replace(' India', f' {NEGATIVE} India'))
        else:
            pool.append(f'{q} {location} {NEGATIVE}')
    for city in CITIES:
        pool.append(f'"need garbage bags" "{city}" {NEGATIVE}')
        pool.append(f'"garbage bags required" "{city}" {NEGATIVE}')
        pool.append(f'"looking for garbage bags" "{city}" {NEGATIVE}')
    return list(dict.fromkeys(pool))
