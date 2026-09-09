from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    app_name: str = "OS Shelter AI Sales"
    host: str = "0.0.0.0"
    port: int = 8000

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.6-flash"

    search_provider: str = "serper"
    serper_api_key: str = ""
    brave_api_key: str = ""
    searxng_url: str = ""

    google_sheet_id: str = ""
    google_sheet_name: str = "Leads"
    google_service_account_file: str = "credentials/service-account.json"

    daily_lead_limit: int = 5
    min_qualify_score: int = 80
    discovery_interval_minutes: int = 360
    max_search_queries_per_run: int = 5
    daily_search_query_limit: int = 20
    search_results_per_query: int = 5
    search_usage_file: str = ".runtime/search_usage.json"
    lead_store_file: str = ".runtime/leads.json"
    seen_store_file: str = ".runtime/seen.json"
    request_timeout_seconds: int = 45
    gemini_concurrency: int = 3
    scheduler_enabled: bool = True

    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
