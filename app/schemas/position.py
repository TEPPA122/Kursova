from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AccountCreate(BaseModel):
    name: str
    initial_balance: float


class AccountResponse(AccountCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    current_balance: float


class TradingPairCreate(BaseModel):
    symbol: str


class TradingPairResponse(TradingPairCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class PositionCreate(BaseModel):
    plan_id: Optional[int] = None
    account_id: Optional[int] = None
    parent_trade_id: Optional[int] = None
    pair: str
    rr: float
    risk_pct: float
    status: str
    notes: Optional[str] = None
    chart_url: Optional[str] = None
    pnl_amount: float = 0.0


class PositionUpdate(PositionCreate):
    pass


class PositionResponse(PositionCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
