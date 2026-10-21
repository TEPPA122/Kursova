from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class EquityPoint(BaseModel):
    date: datetime
    balance: float


class PairPerformance(BaseModel):
    pair: str
    pnl: float


class DashboardAnalytics(BaseModel):
    total_account_balance: float
    total_trades: int
    win_rate_pct: float
    profit_factor: Optional[float]
    total_pnl: float
    net_profit: float
    equity_curve: list[EquityPoint]
    pairs_performance: list[PairPerformance]
