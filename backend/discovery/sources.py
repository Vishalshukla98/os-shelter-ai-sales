import httpx
from ..config import settings
from ..models import Candidate

async def _request_json(method, url, **kwargs):
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, follow_redirects=True) as client:
        response = await client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()

async def serper_search(query: str, limit=None):
    if not settings.serper_api_key:
        raise RuntimeError("SERPER_API_KEY is not configured")
    data = await _request_json(
        "POST",
        "https://google.serper.dev/search",
        headers={"X-API-KEY": settings.serper_api_key, "Content-Type": "application/json"},
        json={"q": query, "num": limit or settings.search_results_per_query},
    )
    return [Candidate(title=x.get("title", ""), snippet=x.get("snippet", ""), url=x.get("link", ""), source="serper", query=query) for x in data.get("organic", []) if x.get("link")]

async def brave_search(query: str, limit=None):
    if not settings.brave_api_key:
        raise RuntimeError("BRAVE_API_KEY is not configured")
    data = await _request_json(
        "GET",
        "https://api.search.brave.com/res/v1/web/search",
        headers={"X-Subscription-Token": settings.brave_api_key, "Accept": "application/json"},
        params={"q": query, "count": limit or settings.search_results_per_query},
    )
    return [Candidate(title=x.get("title", ""), snippet=x.get("description", ""), url=x.get("url", ""), source="brave", query=query) for x in data.get("web", {}).get("results", []) if x.get("url")]

async def searxng_search(query: str, limit=None):
    if not settings.searxng_url:
        raise RuntimeError("SEARXNG_URL is not configured")
    base = settings.searxng_url.rstrip("/") + "/search"
    data = await _request_json("GET", base, params={"q": query, "format": "json", "categories": "general"})
    results = data.get("results", [])[:limit or settings.search_results_per_query]
    return [Candidate(title=x.get("title", ""), snippet=x.get("content", ""), url=x.get("url", ""), source="searxng", query=query) for x in results if x.get("url")]

async def search(query: str, limit=None):
    provider = settings.search_provider.lower().strip()
    if provider == "serper":
        return await serper_search(query, limit)
    if provider == "brave":
        return await brave_search(query, limit)
    if provider == "searxng":
        return await searxng_search(query, limit)
    raise RuntimeError(f"Unsupported SEARCH_PROVIDER: {settings.search_provider}")
