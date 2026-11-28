"""
Configurable geocoding service for India-focused location search and reverse geocoding.

Uses OpenStreetMap Nominatim by default with proper User-Agent headers, India country
filtering (`countrycodes=in`), and short-lived caching via CacheService to respect
public rate limits.
"""

from typing import Any, Optional

import httpx

from app.core.config import get_settings
from app.core.logging import logger
from app.services.cache_service import cache

# Approximate bounding box covering mainland India + Andaman & Nicobar + Lakshadweep
INDIA_BOUNDS = {
    "min_lat": 6.0,
    "max_lat": 37.6,
    "min_lon": 68.0,
    "max_lon": 97.5,
}


def is_within_india(latitude: float, longitude: float) -> bool:
    return (
        INDIA_BOUNDS["min_lat"] <= latitude <= INDIA_BOUNDS["max_lat"]
        and INDIA_BOUNDS["min_lon"] <= longitude <= INDIA_BOUNDS["max_lon"]
    )


def reverse_geocode_fallback(latitude: float, longitude: float) -> dict[str, Any]:
    """Return a clean coordinate-based fallback when external reverse geocoding is unavailable."""
    lat_r = round(latitude, 5)
    lon_r = round(longitude, 5)
    in_india = is_within_india(latitude, longitude)
    return {
        "display_name": f"{lat_r:.4f}, {lon_r:.4f}",
        "latitude": latitude,
        "longitude": longitude,
        "city": None,
        "state": None,
        "district": None,
        "country_code": "in" if in_india else "",
        "in_india": in_india,
        "is_fallback": True,
    }


async def search_india_locations(query: str, limit: int = 6) -> list[dict[str, Any]]:
    """Search places in India using the configured geocoding provider."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        return []

    settings = get_settings()
    if settings.GEOCODING_PROVIDER.lower().strip() != "nominatim":
        return []

    cache_key = f"geo:search:{cleaned.lower()}:{limit}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    url = f"{settings.NOMINATIM_BASE_URL.rstrip('/')}/search"
    params = {
        "q": cleaned,
        "format": "jsonv2",
        "addressdetails": 1,
        "countrycodes": "in",
        "limit": min(max(limit, 1), 10),
        "accept-language": "en",
    }
    headers = {"User-Agent": settings.GEOCODING_USER_AGENT}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            rows = resp.json()
    except Exception as exc:
        logger.warning("Geocoding search failed for query=%r: %s", cleaned, exc)
        raise

    results: list[dict[str, Any]] = []
    for row in rows:
        try:
            lat = float(row["lat"])
            lon = float(row["lon"])
        except (KeyError, ValueError, TypeError):
            continue
        addr = row.get("address") or {}
        results.append(
            {
                "display_name": str(row.get("display_name", "")),
                "latitude": lat,
                "longitude": lon,
                "city": addr.get("city") or addr.get("town") or addr.get("village") or addr.get("county"),
                "state": addr.get("state"),
                "district": addr.get("state_district") or addr.get("county"),
                "postcode": addr.get("postcode"),
                "type": row.get("type"),
            }
        )

    cache.set(cache_key, results, ttl_seconds=600)
    return results


async def reverse_geocode_india(latitude: float, longitude: float) -> Optional[dict[str, Any]]:
    """Reverse-geocode coordinates into a readable address."""
    settings = get_settings()
    if settings.GEOCODING_PROVIDER.lower().strip() != "nominatim":
        return reverse_geocode_fallback(latitude, longitude)

    lat_r = round(latitude, 5)
    lon_r = round(longitude, 5)
    cache_key = f"geo:rev:{lat_r}:{lon_r}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    url = f"{settings.NOMINATIM_BASE_URL.rstrip('/')}/reverse"
    params = {
        "lat": lat_r,
        "lon": lon_r,
        "format": "jsonv2",
        "addressdetails": 1,
        "accept-language": "en",
    }
    headers = {"User-Agent": settings.GEOCODING_USER_AGENT}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            row = resp.json()
    except Exception as exc:
        logger.warning("Reverse geocoding failed for (%s, %s), using coordinate fallback: %s", lat_r, lon_r, exc)
        return reverse_geocode_fallback(latitude, longitude)

    if not row or "error" in row:
        return reverse_geocode_fallback(latitude, longitude)

    addr = row.get("address") or {}
    result = {
        "display_name": str(row.get("display_name", "")),
        "latitude": latitude,
        "longitude": longitude,
        "city": addr.get("city") or addr.get("town") or addr.get("village") or addr.get("county"),
        "state": addr.get("state"),
        "district": addr.get("state_district") or addr.get("county"),
        "country_code": str(addr.get("country_code", "")).lower(),
        "in_india": str(addr.get("country_code", "")).lower() == "in" or is_within_india(latitude, longitude),
    }
    cache.set(cache_key, result, ttl_seconds=600)
    return result

