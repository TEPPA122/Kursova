from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PlanUpdateCreate(BaseModel):
    text: str
    image_url: Optional[str] = None


class PlanUpdateResponse(PlanUpdateCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_id: int
    created_at: datetime


class WeeklyPlanCreate(BaseModel):
    start_date: datetime
    zone_a: str
    target_b: str
    risk_pct: float
    plan_b_text: Optional[str] = None
    invalidation_point: Optional[str] = None
    conclusion_text: Optional[str] = None
    conclusion_images: Optional[dict] = None


class WeeklyPlanUpdate(BaseModel):
    start_date: Optional[datetime] = None
    zone_a: Optional[str] = None
    target_b: Optional[str] = None
    risk_pct: Optional[float] = None
    plan_b_text: Optional[str] = None
    invalidation_point: Optional[str] = None
    conclusion_text: Optional[str] = None
    conclusion_images: Optional[dict] = None


class WeeklyPlanResponse(WeeklyPlanCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updates: list[PlanUpdateResponse] = Field(default_factory=list)
