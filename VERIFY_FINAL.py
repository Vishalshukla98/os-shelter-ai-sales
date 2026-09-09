"""Static verification for the final OS Shelter AI Sales build.
Run from the project root with: python VERIFY_FINAL.py
This script does not expose secrets.
"""
from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parent
required = [
    'backend/main.py','backend/config.py','backend/models.py',
    'backend/discovery/query_generator.py','backend/discovery/evidence.py',
    'backend/discovery/search_engine.py','backend/discovery/source_inspector.py',
    'backend/ai/qualifier.py','backend/ai/prompts.py','backend/ai/scorer.py',
    'backend/leads/processor.py','backend/leads/ranking.py',
    'backend/integrations/google_sheets.py','frontend/index.html','frontend/dashboard.js',
]
for rel in required:
    p=ROOT/rel
    if not p.exists():
        raise SystemExit(f'FAIL missing: {rel}')
    if p.suffix == '.py':
        ast.parse(p.read_text(encoding='utf-8'))
    print('OK ', rel)

q=(ROOT/'backend/discovery/query_generator.py').read_text(encoding='utf-8')
e=(ROOT/'backend/discovery/evidence.py').read_text(encoding='utf-8')
js=(ROOT/'frontend/dashboard.js').read_text(encoding='utf-8')

checks = {
    'direct buyer queries': '"I need garbage bags"' in q and '"we need garbage bags"' in q,
    'B2B buyer-request queries': 'site:indiamart.com "buying requirement"' in q and 'site:tradeindia.com "buying requirement"' in q,
    'community buyer queries': 'site:reddit.com "I need garbage bags"' in q,
    'generic-content rejection': 'Generic informational/SEO content' in e,
    'retail/product rejection': 'Retail or product destination' in e,
    'stale-request rejection': 'Stale or inactive request signal' in e,
    'source-inspection gate': "c.filter_status=='possible_buyer' and c.fetch_status=='success'" in (ROOT/'backend/discovery/search_engine.py').read_text(encoding='utf-8'),
    'test button action': 'data-action="test-search"' in js and "b.dataset.action==='test-search'" in js,
    'discover button action': 'data-action="discover"' in js and "b.dataset.action==='discover'" in js,
    'qualify button action': 'data-action="qualify"' in js and "b.dataset.action==='qualify'" in js,
}
for name, ok in checks.items():
    print(('OK  ' if ok else 'FAIL ')+name)
    if not ok: raise SystemExit(1)
print('\nFINAL STATIC VERIFICATION PASSED')
