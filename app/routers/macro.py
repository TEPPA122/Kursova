import asyncio
import re
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query

from app.core.database import settings
from app.services.fred import FredAPIError, fetch_series


router = APIRouter(prefix="/macro", tags=["Macroeconomic Data"])
SERIES_ID_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")


@router.get("/data")
async def macro_data(
    series: Annotated[
        str,
        Query(
            description="Comma-separated FRED series IDs.",
            examples=["FEDFUNDS,CPIAUCSL"],
        ),
    ] = "FEDFUNDS,CPIAUCSL",
    limit: Annotated[int, Query(ge=1, le=1000)] = 120,
    latest_only: bool = False,
) -> dict[str, Any]:
    if not settings.fred_api_key:
        raise HTTPException(
            status_code=503,
            detail="FRED_API_KEY is not configured.",
        )

    series_ids = [series_id.strip().upper() for series_id in series.split(",")]
    if (
        not series_ids
        or any(
            not series_id or not SERIES_ID_PATTERN.fullmatch(series_id)
            for series_id in series_ids
        )
    ):
        raise HTTPException(
            status_code=422,
            detail="Series IDs must contain only letters, numbers, and underscores.",
        )

    try:
        results = await asyncio.gather(
            *(
                fetch_series(
                    series_id,
                    settings.fred_api_key,
                    limit,
                    latest_only,
                )
                for series_id in series_ids
            )
        )
    except FredAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"series": dict(zip(series_ids, results, strict=True))}
