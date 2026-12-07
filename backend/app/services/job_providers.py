import logging
import time
from collections import OrderedDict

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

SUPPORTED_COUNTRIES = {
    "at", "au", "be", "br", "ca", "de", "es", "fr", "gb", "in",
    "it", "nl", "nz", "pl", "ru", "sg", "us", "za",
}
CACHE_TTL_SECONDS = 300
MAX_CACHE_ENTRIES = 256
_search_cache: OrderedDict[tuple[str, str, str, int, int], tuple[float, dict]] = OrderedDict()


def search_adzuna(
    query: str,
    location: str,
    country: str,
    page: int,
    limit: int,
) -> dict:
    if not settings.adzuna_app_id or not settings.adzuna_app_key:
        return {
            "configured": False,
            "ok": False,
            "total": 0,
            "jobs": [],
            "message": "External listings are not configured. Add Adzuna API credentials to the backend environment.",
        }

    cache_key = (query.strip().lower(), location.strip().lower(), country, page, limit)
    cached = _search_cache.get(cache_key)
    now = time.monotonic()
    if cached and now - cached[0] < CACHE_TTL_SECONDS:
        _search_cache.move_to_end(cache_key)
        return cached[1]
    if cached:
        _search_cache.pop(cache_key, None)

    params = {
        "app_id": settings.adzuna_app_id,
        "app_key": settings.adzuna_app_key,
        "results_per_page": limit,
        "content-type": "application/json",
    }
    if query.strip():
        params["what"] = query.strip()
    if location.strip():
        params["where"] = location.strip()

    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    try:
        response = httpx.get(url, params=params, timeout=15)
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results", [])
        if not isinstance(results, list):
            raise ValueError("Unexpected job provider response")
        result = {
            "configured": True,
            "ok": True,
            "total": int(payload.get("count", len(results))),
            "jobs": results,
            "message": None,
        }
        _search_cache[cache_key] = (now, result)
        while len(_search_cache) > MAX_CACHE_ENTRIES:
            _search_cache.popitem(last=False)
        return result
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        logger.warning(
            "Adzuna job search failed for country %s (%s)",
            country,
            type(exc).__name__,
        )
        return {
            "configured": True,
            "ok": False,
            "total": 0,
            "jobs": [],
            "message": "Adzuna search is temporarily unavailable. Showing CareerIQ listings only.",
        }
