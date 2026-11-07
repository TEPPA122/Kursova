from typing import Any

import httpx


FRED_API_URL = "https://api.stlouisfed.org/fred/series/observations"


class FredAPIError(Exception):
    pass


async def fetch_series(
    series_id: str,
    api_key: str,
    limit: int,
    latest_only: bool,
) -> dict[str, Any]:
    params = {
        "api_key": api_key,
        "file_type": "json",
        "series_id": series_id,
        "sort_order": "desc" if latest_only else "desc",
        "limit": limit,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(FRED_API_URL, params=params)
            response.raise_for_status()
    except httpx.RequestError as exc:
        raise FredAPIError("The FRED service could not be reached.") from exc
    except httpx.HTTPStatusError as exc:
        raise FredAPIError(
            f"FRED returned HTTP {exc.response.status_code}."
        ) from exc

    payload = response.json()
    observations = [
        {"date": item["date"], "value": float(item["value"])}
        for item in payload.get("observations", [])
        if item.get("value") not in (None, ".")
    ]
    
    observations.reverse()

    return {
        "id": payload.get("id", series_id),
        "title": payload.get("name", series_id),
        "units": payload.get("units", ""),
        "frequency": payload.get("frequency", ""),
        "observations": observations,
    }
