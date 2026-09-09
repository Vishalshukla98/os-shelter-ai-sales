"""Run from the project root: python VERIFY_SETUP.py
Checks package imports and local configuration presence without exposing secrets.
"""
from pathlib import Path
import importlib
ROOT=Path(__file__).resolve().parent
modules=["backend.main","backend.config","backend.models","backend.discovery.search_engine","backend.ai.qualifier","backend.integrations.google_sheets"]
for name in modules:
    importlib.import_module(name)
    print("OK  "+name)
from backend.config import settings,ROOT as PROJECT_ROOT
print("OK  .env:", (PROJECT_ROOT/".env").exists())
cred=Path(settings.google_service_account_file)
if not cred.is_absolute(): cred=PROJECT_ROOT/cred
print("OK  Google credentials file:", cred.exists())
print("OK  Google Sheet ID configured:", bool(settings.google_sheet_id))
print("OK  Gemini configured:", bool(settings.gemini_api_key))
provider=settings.search_provider.lower()
print("OK  Search provider configured:", bool({"serper":settings.serper_api_key,"brave":settings.brave_api_key,"searxng":settings.searxng_url}.get(provider,"")))
print("\nSetup import check passed. Use: uvicorn backend.main:app --reload --port 8000")
